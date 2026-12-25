#!/usr/bin/env python3
"""Check the recipe examples in examples/recipes/ against the SHACL shapes.

Offline and deterministic: loading and context pinning come from validate.py (copies in
`scripts/contexts/`), and the class hierarchy is `scripts/data/subclass-axioms.ttl`.

For every entry of `examples/recipes/manifest.json` the script checks that

  * the file exists and every `*.jsonld` file is listed;
  * the shapes the example is meant for actually apply to it (a shape wrapped in
    `sh:or([sh:not identity] body)` is silently skipped when its relation is
    missing, so a pass would mean nothing);
  * the outcome matches `expect`:
      - `conforms`: no violation at all;
      - `known_violations`: every violation matches a listed entry (shape id and
        constraint component) and every listed entry still occurs. When a listed
        violation disappears, for instance because a Pletka issue was fixed, the
        check fails so that the entry gets removed;
      - `pending`: not validated; the `replacement` file must conform;
  * the `anchor` is a heading in a file under `references/`, and that file links the example.

It also builds `examples/build/pipeline.yml` with `build_provenance.py` and checks that
the JSON-LD conforms, that the shapes for the project, software, digital objects,
services and prediction steps apply to it, and that JSON-LD, Turtle and TriG come out
byte-identical under different hash seeds.

Finally it checks the documentation: every relative link in SKILL.md, README.md and
`references/` points to an existing file and heading, each file in `references/steps/`
and `references/statuses/` stays within `FILE_BUDGET` characters (about 2k tokens), and the
rows that the step files share (the common core) say the same thing in every file.

    python scripts/check_examples.py            # all examples
    python scripts/check_examples.py project    # only manifest entries whose file name contains "project"
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from validate import AXIOMS, DEFAULT_SHAPES_DIR, load_json_ld, load_shapes  # noqa: E402
from pyshacl import validate  # noqa: E402  (validate.py exits with an install hint if missing)
from rdflib import RDF, RDFS, Graph, Namespace, URIRef  # noqa: E402

SKILL_ROOT = SCRIPTS.parent
EXAMPLES_DIR = SKILL_ROOT / "examples" / "recipes"
MANIFEST = EXAMPLES_DIR / "manifest.json"
BUILD_EXAMPLE = SKILL_ROOT / "examples" / "build" / "pipeline.yml"
BUILD_SHAPES = ["PROM.15", "PROM.7", "PROM.17", "PROM.1", "PROM.4"]
REFERENCES = SKILL_ROOT / "references"
DOCS_TO_LINK_CHECK = [SKILL_ROOT / "SKILL.md", SKILL_ROOT.parent / "README.md"]
FILE_BUDGET = 9000
CORE_ROWS = {
    "Name", "Description", "Type", "Task (optional)", "Timestamp begin / end", "Part of project",
    "Dependency (the subsequent step)", "Input / output / log file", "Code (software)", "Service or API", "Annotator",
}
LOOSE_ROWS = {"Description", "Type"}  # the Required or value cell differs per step; the mapping cells must not
SH = Namespace("http://www.w3.org/ns/shacl#")

STATUSES = {"validated", "skeleton", "pending"}
EXPECTATIONS = {"conforms", "known_violations", "pending"}


def load_example(path: Path) -> Graph:
    return load_json_ld(path, strict=True)


def shape_id(iri: URIRef) -> str:
    return str(iri).split("/shapes/")[-1]


def subclasses(ontology: Graph, cls: URIRef) -> set[URIRef]:
    return {cls, *ontology.transitive_subjects(RDFS.subClassOf, cls)}


def applied_nodes(shapes: Graph, ontology: Graph, data: Graph, wanted: str) -> list[URIRef]:
    """Focus nodes the shape really checks: typed as the target class and, for a
    wrapped shape, carrying the switch relation of its `-identity` shape."""
    shape = next((s for s in shapes.subjects(SH.targetClass, None) if shape_id(s) == wanted), None)
    if shape is None:
        raise ValueError(f"no shape with a target class is named {wanted}")
    classes = subclasses(ontology, shapes.value(shape, SH.targetClass))
    nodes = {n for c in classes for n in data.subjects(RDF.type, c)}
    switch = []
    wrapper = shapes.value(shape, SH["or"])
    if wrapper is not None:
        first = next(iter(shapes.items(wrapper)))
        identity = shapes.value(first, SH["not"])
        for prop in shapes.objects(identity, SH.property):
            switch.append((shapes.value(prop, SH.path), shapes.value(prop, SH.hasValue)))
    return sorted(n for n in nodes if all((n, path, value) in data for path, value in switch))


def violations(report: Graph) -> set[tuple[str, str]]:
    found = set()
    for result in report.subjects(RDF.type, SH.ValidationResult):
        shape = report.value(result, SH.sourceShape)
        component = str(report.value(result, SH.sourceConstraintComponent)).split("#")[-1].removesuffix("ConstraintComponent")
        found.add((shape_id(shape) if isinstance(shape, URIRef) else "(nested)", component))
    return found


def run_validation(data: Graph, shapes: Graph, ontology: Graph) -> set[tuple[str, str]]:
    _, report, _ = validate(
        data,
        shacl_graph=shapes,
        ont_graph=ontology,
        inference="rdfs",
        abort_on_first=False,
        allow_infos=True,
        allow_warnings=True,
    )
    return violations(report)


def check_entry(entry: dict, shapes: Graph, ontology: Graph) -> list[str]:
    problems: list[str] = []
    name = entry["file"]
    path = EXAMPLES_DIR / name
    if not path.exists():
        return ["file is missing"]
    expect = entry["expect"]
    if expect == "pending":
        replacement = EXAMPLES_DIR / entry["replacement"]
        if not replacement.exists():
            return [f"replacement {entry['replacement']} is missing"]
        path, expect = replacement, "conforms"
    data = load_example(path)

    for wanted in entry.get("shapes", []):
        if not applied_nodes(shapes, ontology, data, wanted):
            problems.append(f"shape {wanted} does not apply (no target node, or its switch relation is missing): a pass would be vacuous")

    actual = run_validation(data, shapes, ontology)
    if expect == "conforms":
        for shape, component in sorted(actual):
            problems.append(f"unexpected violation {shape} / {component}")
    else:
        listed = {(v["shape"], v["component"]) for v in entry["known_violations"]}
        for shape, component in sorted(actual - listed):
            problems.append(f"unexpected violation {shape} / {component}")
        for shape, component in sorted(listed - actual):
            problems.append(f"known violation {shape} / {component} no longer occurs: remove it from the manifest")
    return problems


def check_builder(shapes: Graph, ontology: Graph) -> list[str]:
    """Build the example YAML: conforming, shapes applied, and byte-identical across runs."""
    if not BUILD_EXAMPLE.exists():
        return ["examples/build/pipeline.yml is missing"]
    problems: list[str] = []
    script = SCRIPTS / "build_provenance.py"
    outputs: dict[str, list[str]] = {}
    with tempfile.TemporaryDirectory() as tmp:
        for fmt in ("jsonld", "turtle", "trig"):
            for seed in ("1", "2"):
                target = Path(tmp) / f"{fmt}-{seed}"
                run = subprocess.run(
                    [sys.executable, str(script), str(BUILD_EXAMPLE), "-o", str(target), "--format", fmt],
                    capture_output=True, text=True, env={**os.environ, "PYTHONHASHSEED": seed, "PYTHONDONTWRITEBYTECODE": "1"},
                )
                if run.returncode != 0:
                    return [f"build_provenance.py --format {fmt} failed: {run.stderr.strip()}"]
                outputs.setdefault(fmt, []).append(target.read_text(encoding="utf-8"))
            if outputs[fmt][0] != outputs[fmt][1]:
                problems.append(f"{fmt} output differs between two runs (not deterministic)")
        jsonld = Path(tmp) / "pipeline.jsonld"
        jsonld.write_text(outputs["jsonld"][0], encoding="utf-8")
        data = load_example(jsonld)
    for wanted in BUILD_SHAPES:
        if not applied_nodes(shapes, ontology, data, wanted):
            problems.append(f"shape {wanted} does not apply to the built example: a pass would be vacuous")
    for shape, component in sorted(run_validation(data, shapes, ontology)):
        problems.append(f"unexpected violation {shape} / {component}")
    return problems


def github_slug(heading: str) -> str:
    text = heading.replace("`", "").strip().lower()
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", text))


def github_headings(path: Path) -> set[str]:
    headings, fenced = set(), False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and (match := re.match(r"^#{1,6}\s+(.*?)\s*$", line)):
            headings.add(github_slug(match.group(1)))
    return headings


def check_documentation() -> list[str]:
    """Links resolve, files stay small, and the shared step rows agree."""
    problems: list[str] = []
    files = [*DOCS_TO_LINK_CHECK, *sorted(REFERENCES.rglob("*.md"))]
    headings: dict[Path, set[str]] = {}
    for path in files:
        fenced = False
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("```"):
                fenced = not fenced
                continue
            if fenced:
                continue
            for target in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"`[^`]*`", "", line)):
                if re.match(r"^[a-z]+:", target):
                    continue
                name, _, fragment = target.partition("#")
                resolved = (path.parent / name).resolve() if name else path
                where = f"{path.relative_to(SKILL_ROOT.parent)}:{number}"
                if not resolved.exists():
                    problems.append(f"{where}: link to {target} does not exist")
                elif fragment and resolved.suffix == ".md":
                    if resolved not in headings:
                        headings[resolved] = github_headings(resolved)
                    if fragment not in headings[resolved]:
                        problems.append(f"{where}: {target} is not a heading in {resolved.name}")
    for folder in ("steps", "statuses"):
        for path in sorted((REFERENCES / folder).glob("*.md")):
            size = len(path.read_text(encoding="utf-8"))
            if size > FILE_BUDGET:
                problems.append(f"references/{folder}/{path.name} has {size} characters; keep each file under {FILE_BUDGET} (about 2k tokens)")
    shared: dict[str, dict[tuple, list[str]]] = {}
    for path in sorted((REFERENCES / "steps").glob("*.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if line.startswith("|") and len(cells) == 4 and cells[0] in CORE_ROWS:
                key = tuple(cells[1:2] if cells[0] in LOOSE_ROWS else cells[1:3])
                shared.setdefault(cells[0], {}).setdefault(key, []).append(path.name)
    for label, variants in shared.items():
        if len(variants) > 1:
            listing = "; ".join(f"{', '.join(files)}: {' / '.join(key)}" for key, files in variants.items())
            problems.append(f"the step row '{label}' differs between step files ({listing})")
    return problems


def check_manifest_structure(manifest: dict) -> list[str]:
    problems = []
    listed = set()
    for entry in manifest["examples"]:
        listed.add(entry["file"])
        if entry["status"] not in STATUSES:
            problems.append(f"{entry['file']}: unknown status {entry['status']}")
        if entry["expect"] not in EXPECTATIONS:
            problems.append(f"{entry['file']}: unknown expect {entry['expect']}")
        if entry["expect"] == "known_violations" and not all(v.get("issues") for v in entry["known_violations"]):
            problems.append(f"{entry['file']}: every known violation needs at least one issue link")
        if entry["expect"] == "pending":
            listed.add(entry["replacement"])
    for path in EXAMPLES_DIR.rglob("*.jsonld"):
        if str(path.relative_to(EXAMPLES_DIR)) not in listed:
            problems.append(f"{path.relative_to(EXAMPLES_DIR)} is not listed in manifest.json")
    docs = {path: github_headings(path) for path in sorted(REFERENCES.rglob("*.md"))}
    for entry in manifest["examples"]:
        owners = [path for path, headings in docs.items() if entry["anchor"] in headings]
        if not owners:
            problems.append(f"{entry['file']}: anchor #{entry['anchor']} is not a heading in any file under references/")
        elif not any(f"examples/recipes/{entry['file']}" in path.read_text(encoding="utf-8") for path in owners):
            problems.append(f"{entry['file']}: the file with the heading #{entry['anchor']} does not link the example")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("only", nargs="*", help="Only check manifest entries whose file name contains one of these strings")
    args = parser.parse_args()

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    failures = 0
    for problem in check_manifest_structure(manifest):
        print(f"FAIL manifest: {problem}")
        failures += 1

    shapes = load_shapes(DEFAULT_SHAPES_DIR)
    ontology = Graph().parse(AXIOMS, format="turtle")
    for entry in manifest["examples"]:
        if args.only and not any(token in entry["file"] for token in args.only):
            continue
        problems = check_entry(entry, shapes, ontology)
        outcome = {"conforms": "conforms", "known_violations": "known violations", "pending": "pending"}[entry["expect"]]
        if problems:
            failures += 1
            print(f"FAIL {entry['file']} ({outcome})")
            for problem in problems:
                print(f"       {problem}")
        else:
            print(f"ok   {entry['file']} ({outcome}; {entry['status']})")
    if not args.only or any(token in "build/pipeline.yml" for token in args.only):
        problems = check_builder(shapes, ontology)
        if problems:
            failures += 1
            print("FAIL examples/build/pipeline.yml (built with build_provenance.py)")
            for problem in problems:
                print(f"       {problem}")
        else:
            print("ok   examples/build/pipeline.yml (built with build_provenance.py; conforms; deterministic)")
    if not args.only:
        problems = check_documentation()
        if problems:
            failures += 1
            print("FAIL documentation")
            for problem in problems:
                print(f"       {problem}")
        else:
            print("ok   documentation (links, file sizes, shared step rows)")
    print(f"\n{failures} failing check(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
