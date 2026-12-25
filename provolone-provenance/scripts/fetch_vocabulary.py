#!/usr/bin/env python3
"""Generate a Markdown lookup table of SKOS concepts for the PROVOLONE skill.

Reads concepts from a SPARQL endpoint (default: the SARI PROVOLONE vocabulary),
an RDF file, or a CSV file, and writes a table agents can look IRIs up in.
This is a maintainer tool: agents read the committed output, they do not run it.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from string import Template

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENDPOINT = "https://vocabulary.swissartresearch.net/sparql"
DEFAULT_SCHEME = "https://vocabulary.swissartresearch.net/provolone"
DEFAULT_OUTPUT = SKILL_ROOT / "references" / "vocabulary.md"
DEFAULT_PREFIX = "provoc"
DEFAULT_LINT_PATHS = [
    SKILL_ROOT / "SKILL.md",
    SKILL_ROOT / "references",
    SKILL_ROOT / "shapes",
    SKILL_ROOT / "examples",
]
LINT_SUFFIXES = {".md", ".ttl", ".trig", ".jsonld", ".json"}

# The vocabulary does not say where its concepts go in PROVOLONE, so the slot
# for each SARI top concept is maintained here.
_SARI = DEFAULT_SCHEME + "/"
SARI_ROLES = {
    _SARI + "MachineLearningProcess": (
        "Step type. Use as `classified_as` on a pipeline step "
        "(`DigitalReading` / `DigitalMachineEvent`)."
    ),
    _SARI + "Tasks": (
        "Task type. Describes what a pipeline step does (e.g. Named Entity Recognition). "
        "Use as a second `classified_as` (`crm:P2_has_type`) on the step, next to its step type."
    ),
    _SARI + "Measurements": (
        "Score type. Use as `classified_as` on the `Dimension` (E54) that holds "
        "a confidence, perplexity, or similarity value."
    ),
    _SARI + "Service": "Service type. Use as `classified_as` on a `Service` entity.",
    _SARI + "TaxonomiesTagsets": (
        "Class labels. Each child is a taxonomy or tagset; its members are the values "
        "assigned via `classified_as` in a `ZE4 Classificatory Status` (or tags in NER output)."
    ),
}
UNMAPPED_ROLE = "Unmapped. Review where these concepts fit in PROVOLONE before using them."

GENERATED_LINE = re.compile(r"^- \*\*Generated:\*\* .*$", re.MULTILINE)
SAFE_IRI = re.compile(r"^[^\s<>\"{}|\\^`]+$")
SAFE_LANG = re.compile(r"^[A-Za-z]{1,8}(-[A-Za-z0-9]{1,8})*$")

CONCEPT_QUERY = Template("""
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
SELECT ?c ?label ?broader ?top ?def ?alt ?example ?exact ?close WHERE {
  ?c a skos:Concept ;
     skos:inScheme <$scheme> ;
     skos:prefLabel ?label .
  FILTER(LANG(?label) = "$lang" || LANG(?label) = "")
  OPTIONAL { ?c skos:broader ?broader }
  OPTIONAL {
    { ?c skos:topConceptOf <$scheme> } UNION { <$scheme> skos:hasTopConcept ?c }
    BIND(true AS ?top)
  }
  OPTIONAL { ?c skos:definition ?def FILTER(LANG(?def) = "$lang" || LANG(?def) = "") }
  OPTIONAL { ?c skos:altLabel ?alt FILTER(LANG(?alt) = "$lang" || LANG(?alt) = "") }
  OPTIONAL { ?c skos:example ?example FILTER(LANG(?example) = "$lang" || LANG(?example) = "") }
  OPTIONAL { ?c skos:exactMatch ?exact }
  OPTIONAL { ?c skos:closeMatch ?close }
}
""")

SCHEME_LABEL_QUERY = Template("""
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX dcterms: <http://purl.org/dc/terms/>
SELECT ?label WHERE {
  <$scheme> skos:prefLabel|rdfs:label|dcterms:title ?label .
  FILTER(LANG(?label) = "$lang" || LANG(?label) = "")
}
""")


@dataclass
class Concept:
    iri: str
    labels: set[str] = field(default_factory=set)
    broader: set[str] = field(default_factory=set)
    top: bool = False
    definitions: set[str] = field(default_factory=set)
    alt_labels: set[str] = field(default_factory=set)
    examples: set[str] = field(default_factory=set)
    exact: set[str] = field(default_factory=set)
    close: set[str] = field(default_factory=set)

    @property
    def label(self) -> str:
        return min(self.labels) if self.labels else self.iri

    @property
    def definition(self) -> str:
        return min(self.definitions) if self.definitions else ""


class SourceError(Exception):
    """The vocabulary source could not be read."""


# --- Loading -----------------------------------------------------------------


def sparql_select(endpoint: str, query: str, timeout: float) -> list[dict[str, str]]:
    data = urllib.parse.urlencode({"query": query}).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=data,
        headers={
            "Accept": "application/sparql-results+json",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "provolone-provenance-skill/fetch_vocabulary",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.load(response)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise SourceError(f"could not query {endpoint}: {exc}") from exc
    return [
        {name: value["value"] for name, value in binding.items()}
        for binding in payload["results"]["bindings"]
    ]


def rdf_file_select(path: Path, queries: list[str]) -> list[list[dict[str, str]]]:
    try:
        from rdflib import Graph
    except ImportError as exc:
        raise SourceError("reading RDF files requires rdflib (see scripts/requirements.txt)") from exc
    graph = Graph()
    try:
        graph.parse(path)
    except Exception as exc:  # noqa: BLE001 — rdflib raises many parser-specific errors
        raise SourceError(f"could not parse {path}: {exc}") from exc
    results = []
    for query in queries:
        rows = []
        for row in graph.query(query):
            rows.append({str(k): str(v) for k, v in row.asdict().items() if v is not None})
        results.append(rows)
    return results


def concepts_from_rows(rows: list[dict[str, str]]) -> dict[str, Concept]:
    concepts: dict[str, Concept] = {}
    for row in rows:
        concept = concepts.setdefault(row["c"], Concept(row["c"]))
        concept.labels.add(row["label"])
        if row.get("broader"):
            concept.broader.add(row["broader"])
        if row.get("top"):
            concept.top = True
        for key, target in (
            ("def", concept.definitions),
            ("alt", concept.alt_labels),
            ("example", concept.examples),
            ("exact", concept.exact),
            ("close", concept.close),
        ):
            if row.get(key):
                target.add(row[key])
    return concepts


def concepts_from_csv(path: Path) -> dict[str, Concept]:
    try:
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            missing = {"iri", "label"} - set(reader.fieldnames or [])
            if missing:
                raise SourceError(f"{path} is missing required column(s): {', '.join(sorted(missing))}")
            concepts: dict[str, Concept] = {}
            for row in reader:
                iri = (row.get("iri") or "").strip()
                label = (row.get("label") or "").strip()
                if not iri or not label:
                    continue
                concept = concepts.setdefault(iri, Concept(iri))
                concept.labels.add(label)
                if (parent := (row.get("parent") or "").strip()):
                    concept.broader.add(parent)
                if (definition := (row.get("definition") or "").strip()):
                    concept.definitions.add(definition)
                for alt in (row.get("alt_labels") or "").split(";"):
                    if alt.strip():
                        concept.alt_labels.add(alt.strip())
    except OSError as exc:
        raise SourceError(f"could not read {path}: {exc}") from exc
    return concepts


def load(args: argparse.Namespace) -> tuple[dict[str, Concept], str, str]:
    """Return (concepts, title, source description)."""
    concept_query = CONCEPT_QUERY.substitute(scheme=args.scheme, lang=args.lang)
    label_query = SCHEME_LABEL_QUERY.substitute(scheme=args.scheme, lang=args.lang)
    fallback_title = args.scheme.rstrip("/#").rsplit("/", 1)[-1]

    if args.csv:
        concepts = concepts_from_csv(args.csv)
        return concepts, args.title or args.csv.stem, f"CSV file `{args.csv.name}`"

    if args.file:
        concept_rows, label_rows = rdf_file_select(args.file, [concept_query, label_query])
        source = f"RDF file `{args.file.name}`"
    else:
        concept_rows = sparql_select(args.endpoint, concept_query, args.timeout)
        label_rows = sparql_select(args.endpoint, label_query, args.timeout)
        source = f"SPARQL endpoint <{args.endpoint}>"

    scheme_labels = sorted(row["label"] for row in label_rows if row.get("label"))
    title = args.title or (scheme_labels[0] if scheme_labels else fallback_title)
    return concepts_from_rows(concept_rows), title, source


# --- Rendering ---------------------------------------------------------------


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def _notes(concept: Concept) -> str:
    parts = []
    if concept.alt_labels:
        parts.append("also: " + ", ".join(sorted(concept.alt_labels)))
    if concept.exact:
        parts.append("exactMatch: " + ", ".join(sorted(concept.exact)))
    if concept.close:
        parts.append("closeMatch: " + ", ".join(sorted(concept.close)))
    if concept.examples:
        parts.append("example: " + " / ".join(sorted(concept.examples)))
    return _cell("; ".join(parts))


def _sort_key(concepts: dict[str, Concept]):
    return lambda iri: (concepts[iri].label.casefold(), iri)


def build_sections(concepts: dict[str, Concept]) -> list[tuple[str | None, list[tuple[str, int]]]]:
    """Group concepts under their top concept, in depth-first order.

    Returns (top concept IRI or None for unreachable concepts, [(iri, depth), ...]).
    """
    children: dict[str, list[str]] = {iri: [] for iri in concepts}
    for iri, concept in concepts.items():
        for parent in concept.broader:
            if parent in concepts:
                children[parent].append(iri)

    key = _sort_key(concepts)
    roots = sorted(
        (
            iri
            for iri, concept in concepts.items()
            if concept.top or not any(parent in concepts for parent in concept.broader)
        ),
        key=key,
    )

    sections: list[tuple[str | None, list[tuple[str, int]]]] = []
    reached: set[str] = set()
    for root in roots:
        rows: list[tuple[str, int]] = []
        seen: set[str] = set()
        stack = [(root, 0)]
        while stack:
            iri, depth = stack.pop()
            if iri in seen:
                continue
            seen.add(iri)
            rows.append((iri, depth))
            for child in sorted(children[iri], key=key, reverse=True):
                stack.append((child, depth + 1))
        reached |= seen
        sections.append((root, rows))

    leftovers = sorted(set(concepts) - reached, key=key)
    if leftovers:
        sections.append((None, [(iri, 0) for iri in leftovers]))
    return sections


def render(
    concepts: dict[str, Concept],
    *,
    title: str,
    source: str,
    scheme: str,
    role: str | None,
    today: str,
) -> str:
    lines = [
        "<!-- Generated by scripts/fetch_vocabulary.py. Do not edit by hand; rerun the script. -->",
        "",
        f"# Vocabulary: {title}",
        "",
        f"- **Source:** {source}",
        f"- **Scheme:** <{scheme}>",
        f"- **Generated:** {today}",
        f"- **Concepts:** {len(concepts)}",
        "",
        "Copy IRIs exactly as listed. Do not derive IRIs from labels: some concepts "
        "use opaque identifiers. If no concept fits, ask the user instead of minting one.",
        "",
    ]
    for root, rows in build_sections(concepts):
        if root is None:
            heading, section_role = "Other concepts", UNMAPPED_ROLE
        else:
            heading = concepts[root].label
            section_role = role or SARI_ROLES.get(root, UNMAPPED_ROLE)
        lines += [
            f"## {_cell(heading)}",
            "",
            f"**Use:** {section_role}",
            "",
            "| Label | IRI | Parent | Definition | Notes |",
            "| --- | --- | --- | --- | --- |",
        ]
        for iri, _depth in rows:
            concept = concepts[iri]
            parents = ", ".join(
                sorted(concepts[p].label for p in concept.broader if p in concepts)
            )
            lines.append(
                f"| {_cell(concept.label)} | `{iri}` | {_cell(parents)} "
                f"| {_cell(concept.definition)} | {_notes(concept)} |"
            )
        lines.append("")
    return "\n".join(lines)


def _without_generated_line(text: str) -> str:
    return GENERATED_LINE.sub("", text)


# --- Lint --------------------------------------------------------------------


def lint(
    concepts: dict[str, Concept],
    *,
    namespace: str,
    prefix: str,
    paths: list[Path],
    skip: Path,
) -> list[str]:
    """Report prefixed names and full IRIs in `namespace` that are not in the vocabulary."""
    local = r"([A-Za-z0-9_\-]+)(?![A-Za-z0-9_/\-])"
    patterns = [
        re.compile(rf"(?<![A-Za-z0-9_]){re.escape(prefix)}:{local}"),
        re.compile(re.escape(namespace) + local),
    ]
    known = set(concepts)

    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files += sorted(p for p in path.rglob("*") if p.suffix in LINT_SUFFIXES)
        elif path.is_file():
            files.append(path)

    findings = []
    for file in files:
        if file.resolve() == skip.resolve():
            continue
        for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), start=1):
            for pattern in patterns:
                for match in pattern.finditer(line):
                    if namespace + match.group(1) not in known:
                        findings.append(f"{file}:{number}: {match.group(0)} is not in the vocabulary")
    return findings


# --- CLI ---------------------------------------------------------------------


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a Markdown lookup table of SKOS concepts for the PROVOLONE skill.",
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--endpoint",
        default=DEFAULT_ENDPOINT,
        help=f"SPARQL endpoint (default: {DEFAULT_ENDPOINT})",
    )
    source.add_argument("--file", type=Path, help="SKOS vocabulary as an RDF file (Turtle, JSON-LD, …)")
    source.add_argument(
        "--csv",
        type=Path,
        help="Vocabulary as CSV with columns iri,label and optional parent,definition,alt_labels",
    )
    parser.add_argument("--scheme", default=DEFAULT_SCHEME, help=f"Concept scheme IRI (default: {DEFAULT_SCHEME})")
    parser.add_argument("--lang", default="en", help="Language of labels and definitions (default: en)")
    parser.add_argument("--title", help="Title for the generated file (default: scheme label)")
    parser.add_argument(
        "--role",
        help="PROVOLONE slot the whole vocabulary fills, e.g. 'Class labels for ZE4'. "
        "Without it, SARI top concepts get their built-in roles and others are marked unmapped.",
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help=f"Output file (default: {DEFAULT_OUTPUT})")
    parser.add_argument("--timeout", type=float, default=30.0, help="HTTP timeout in seconds (default: 30)")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Do not write; exit 1 if the output file is missing or out of date (ignores the generation date)",
    )
    parser.add_argument(
        "--lint",
        action="store_true",
        help="Report IRIs in the vocabulary namespace that are used in skill files but not defined",
    )
    parser.add_argument("--namespace", help="Namespace checked by --lint (default: scheme IRI + '/')")
    parser.add_argument("--prefix", default=DEFAULT_PREFIX, help=f"Prefix checked by --lint (default: {DEFAULT_PREFIX})")
    parser.add_argument(
        "--lint-path",
        type=Path,
        action="append",
        dest="lint_paths",
        help="File or directory to lint (repeatable; default: SKILL.md, references/, shapes/, examples/)",
    )
    args = parser.parse_args()

    if args.csv is None and not SAFE_IRI.match(args.scheme):
        parser.error(f"--scheme is not a valid IRI: {args.scheme}")
    if not SAFE_LANG.match(args.lang):
        parser.error(f"--lang is not a valid language tag: {args.lang}")
    return args


def main() -> int:
    args = parse_args()

    try:
        concepts, title, source = load(args)
    except SourceError as exc:
        print(f"error: {exc}. {args.output} was left unchanged.", file=sys.stderr)
        return 2
    if not concepts:
        print(
            f"error: no concepts found for scheme <{args.scheme}>. {args.output} was left unchanged.",
            file=sys.stderr,
        )
        return 2

    text = render(
        concepts,
        title=title,
        source=source,
        scheme=args.scheme,
        role=args.role,
        today=date.today().isoformat(),
    )

    status = 0
    if args.check:
        current = args.output.read_text(encoding="utf-8") if args.output.is_file() else ""
        if _without_generated_line(current) == _without_generated_line(text):
            print(f"{args.output} is up to date ({len(concepts)} concepts).")
        else:
            print(f"{args.output} is out of date. Rerun without --check to regenerate it.")
            status = 1
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print(f"Wrote {len(concepts)} concepts to {args.output}")

    if args.lint:
        namespace = args.namespace or args.scheme.rstrip("/#") + "/"
        findings = lint(
            concepts,
            namespace=namespace,
            prefix=args.prefix,
            paths=args.lint_paths or DEFAULT_LINT_PATHS,
            skip=args.output,
        )
        for finding in findings:
            print(finding)
        if findings:
            print(f"{len(findings)} IRI(s) not found in the vocabulary.")
            status = max(status, 1)
        else:
            print("Lint: all vocabulary IRIs are defined.")

    return status


if __name__ == "__main__":
    sys.exit(main())
