#!/usr/bin/env python3
"""Check the recipe examples in examples/recipes/ against the SHACL shapes.

Offline and deterministic: the JSON-LD contexts are the pinned copies in
`scripts/contexts/`, and the class hierarchy is `scripts/data/subclass-axioms.ttl`.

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
  * the `anchor` exists as a heading in `references/creation.md`.

    python scripts/check_examples.py            # all examples
    python scripts/check_examples.py project    # only manifest entries whose file name contains "project"
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from pyshacl import validate
from rdflib import RDF, RDFS, Graph, Namespace, URIRef

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from validate import DEFAULT_SHAPES_DIR, load_shapes  # noqa: E402

SKILL_ROOT = SCRIPTS.parent
EXAMPLES_DIR = SKILL_ROOT / "examples" / "recipes"
MANIFEST = EXAMPLES_DIR / "manifest.json"
CREATION_MD = SKILL_ROOT / "references" / "creation.md"
AXIOMS = SCRIPTS / "data" / "subclass-axioms.ttl"
SH = Namespace("http://www.w3.org/ns/shacl#")

PINNED_CONTEXTS = {
    "https://linked.art/ns/v1/linked-art.json": SCRIPTS / "contexts" / "linked-art.json",
    "https://docs.swissartresearch.net/ordea-report/provolone-context.jsonld": SCRIPTS / "contexts" / "provolone-context.jsonld",
}
STATUSES = {"validated", "skeleton", "pending"}
EXPECTATIONS = {"conforms", "known_violations", "pending"}


def load_example(path: Path) -> Graph:
    document = json.loads(path.read_text(encoding="utf-8"))
    context = document["@context"]
    inlined = []
    for item in context if isinstance(context, list) else [context]:
        if isinstance(item, str):
            if item not in PINNED_CONTEXTS:
                raise ValueError(f"{path.name}: context {item} is not pinned in scripts/contexts/")
            item = json.loads(PINNED_CONTEXTS[item].read_text(encoding="utf-8"))["@context"]
        inlined.append(item)
    document["@context"] = inlined
    return Graph().parse(data=json.dumps(document), format="json-ld")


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
    if CREATION_MD.exists():
        headings = {re.sub(r"[^a-z0-9]+", "-", m.group(1).lower()).strip("-") for m in re.finditer(r"^#{2,4}\s+(.*?)\s*$", CREATION_MD.read_text(encoding="utf-8"), re.M)}
        for entry in manifest["examples"]:
            if entry["anchor"] not in headings:
                problems.append(f"{entry['file']}: anchor #{entry['anchor']} is not a heading in references/creation.md")
    else:
        problems.append("references/creation.md is missing")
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
    print(f"\n{failures} failing check(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
