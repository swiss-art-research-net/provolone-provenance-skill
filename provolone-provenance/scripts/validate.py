#!/usr/bin/env python3
"""Validate PROVOLONE metadata against SHACL shapes in shapes/."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pyshacl import validate
from rdflib import Dataset, Graph

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SHAPES_DIR = SKILL_ROOT / "shapes"

DEFAULT_ONTOLOGY_URLS = [
    "http://www.cidoc-crm.org/cidoc-crm",
    "http://www.ics.forth.gr/isl/CRMdig/",
    "https://ontology.swissartresearch.net/aaao/",
    "http://parthenos.d4science.org/CRMext/CRMpe.rdfs/",
    "https://linked.art/ns/terms/",
]


def _guess_format(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".ttl", ".turtle"}:
        return "turtle"
    if suffix == ".trig":
        return "trig"
    if suffix in {".jsonld", ".json-ld", ".json"}:
        return "json-ld"
    if suffix == ".nq":
        return "nquads"
    if suffix == ".nt":
        return "nt"
    raise ValueError(f"Unsupported file extension: {path}")


def load_data(path: Path) -> Graph:
    fmt = _guess_format(path)
    if fmt not in {"trig", "nquads"}:
        return Graph().parse(path, format=fmt)
    # A plain Graph drops named-graph content (0 triples, vacuous conformance).
    dataset = Dataset(default_union=True)
    dataset.parse(path, format=fmt)
    graph = Graph()
    for triple in dataset.triples((None, None, None)):
        graph.add(triple)
    return graph


def load_shapes(shapes: Path) -> Graph:
    graph = Graph()
    if shapes.is_dir():
        files = sorted(shapes.glob("*.ttl"))
        if not files:
            raise FileNotFoundError(f"No .ttl shape files in {shapes}")
        for shape_file in files:
            graph.parse(shape_file, format="turtle")
    else:
        graph.parse(shapes, format="turtle")
    return graph


def load_ontology_graph(
    ontology_files: list[Path],
    *,
    online: bool,
) -> Graph | None:
    if not ontology_files and not online:
        return None

    graph = Graph()
    for ontology_file in ontology_files:
        graph.parse(ontology_file, format=_guess_format(ontology_file))

    if online:
        for url in DEFAULT_ONTOLOGY_URLS:
            try:
                graph.parse(url)
            except Exception as exc:  # noqa: BLE001 — best-effort fetch
                print(f"warning: could not load ontology {url}: {exc}", file=sys.stderr)

    return graph if len(graph) else None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate PROVOLONE RDF metadata against SHACL shapes.",
    )
    parser.add_argument(
        "data",
        type=Path,
        help="RDF file to validate (JSON-LD, Turtle, TriG, …)",
    )
    parser.add_argument(
        "--shapes",
        type=Path,
        default=DEFAULT_SHAPES_DIR,
        help=f"SHACL shapes file or directory (default: {DEFAULT_SHAPES_DIR})",
    )
    parser.add_argument(
        "--ontology",
        type=Path,
        action="append",
        default=[],
        dest="ontologies",
        help="Local ontology file (repeatable)",
    )
    parser.add_argument(
        "--online-ontologies",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Fetch default PROVOLONE ontologies over HTTP (default: on)",
    )
    parser.add_argument(
        "--report",
        type=Path,
        help="Write SHACL validation report graph to this Turtle file",
    )
    parser.add_argument(
        "--inference",
        choices=("none", "rdfs", "owlrl", "both"),
        default="rdfs",
        help="RDFS/OWL inference for validation (default: rdfs)",
    )
    args = parser.parse_args()

    if not args.data.is_file():
        print(f"error: data file not found: {args.data}", file=sys.stderr)
        return 1

    try:
        shacl_graph = load_shapes(args.shapes)
    except (FileNotFoundError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    try:
        data_graph = load_data(args.data)
    except Exception as exc:  # noqa: BLE001
        print(f"error: could not parse {args.data}: {exc}", file=sys.stderr)
        return 1

    ont_graph = load_ontology_graph(
        args.ontologies,
        online=args.online_ontologies,
    )

    conforms, report_graph, report_text = validate(
        data_graph,
        shacl_graph=shacl_graph,
        ont_graph=ont_graph,
        inference=args.inference,
        abort_on_first=False,
        allow_infos=True,
        allow_warnings=True,
    )

    print(report_text)

    if args.report and report_graph is not None:
        args.report.write_text(report_graph.serialize(format="turtle"), encoding="utf-8")
        print(f"Report written to {args.report}")

    return 0 if conforms else 1


if __name__ == "__main__":
    sys.exit(main())
