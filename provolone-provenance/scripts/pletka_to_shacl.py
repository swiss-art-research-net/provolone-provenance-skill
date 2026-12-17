#!/usr/bin/env python3
"""Generate SHACL shapes from a Pletka (SRDM) project export.

Reads the CSV files Pletka exports for a project (models, fields, model-field
overrides) and writes one NodeShape per model, with one property shape per
field the model uses. This is a maintainer tool: agents and users read the
committed shapes, they do not run it.

Only what the export contains can become a constraint. Rows that point at
fields from linked projects carry no ontology path, so they are listed in the
printed report instead of being guessed.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.compare import isomorphic
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SH, XSD

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = SKILL_ROOT / "shapes" / "pletka.shapes.ttl"
SHAPES_NS = "https://vocabulary.swissartresearch.net/provolone/shapes/"
SHAPES = Namespace(SHAPES_NS)

# Prefixes used in Pletka paths and scope classes. The export lists ontology
# names and versions but not always their namespaces, so they are kept here.
DEFAULT_NAMESPACES = {
    "crm": "http://www.cidoc-crm.org/cidoc-crm/",
    "crmdig": "http://www.ics.forth.gr/isl/CRMdig/",
    "aaao": "https://ontology.swissartresearch.net/aaao/",
    "crmpe": "http://parthenos.d4science.org/CRMext/CRMpe.rdfs/",
    "crmsci": "http://www.cidoc-crm.org/extensions/crmsci/",
    "rdfs": str(RDFS),
}

# Value classes that every node satisfies; a sh:class on them says nothing.
TRIVIAL_CLASSES = {"crm:E1_CRM_Entity", "rdfs:Literal"}

# Scope classes too generic to use as a sh:targetClass. A model scoped to
# crm:E54_Dimension would otherwise also validate every confidence score.
UNTARGETED_SCOPES = {"crm:E54_Dimension"}

# Collections whose fields come from linked projects (Linked Art patterns).
LINKED_COLLECTIONS = {"Label", "Type", "Statement", "Timespan", "Identifier"}

NUMERIC_DATATYPES = (XSD.integer, XSD.decimal, XSD.double, XSD.float)
SEVERITIES = {"violation": SH.Violation, "warning": SH.Warning, "info": SH.Info}


class SourceError(Exception):
    """The export could not be read or is inconsistent."""


# --- Loading -----------------------------------------------------------------


@dataclass
class Model:
    id: str
    name: str
    description: str
    scope: str


@dataclass
class Field:
    id: str
    name: str
    description: str
    path: list[tuple[str, str]]  # (property, class) pairs along the path
    value_type: str
    refs: list[str]


@dataclass
class Row:
    model: str
    field_id: str
    position: int
    name: str
    description: str
    collection: str
    value_type: str
    set_value: str
    min_occurs: int
    max_occurs: int | None
    refs: list[str]


@dataclass
class Export:
    models: dict[str, Model]
    fields: dict[str, Field]
    rows: list[Row]
    ontologies: list[str]


def localized(value: str, lang: str = "en") -> str:
    """Return the text of a Pletka localized value such as {"en": "Label"}."""
    value = (value or "").strip()
    if not value:
        return ""
    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        return value
    if isinstance(data, dict):
        return (data.get(lang) or next((v for v in data.values() if v), "") or "").strip()
    return str(data).strip()


def split_refs(value: str) -> list[str]:
    return [ref.strip() for ref in (value or "").split(",") if ref.strip()]


def parse_path(text: str, field_id: str) -> list[tuple[str, str]]:
    """Split '->p1->C1->p2->C2' into [(p1, C1), (p2, C2)].

    Names may contain hyphens (crm:P4_has_time-span), so split on '->' only.
    """
    parts = [part.strip() for part in text.split("->")]
    if parts[0] or len(parts) < 3 or len(parts) % 2 == 0 or not all(parts[1:]):
        raise SourceError(f"field {field_id}: cannot parse ontology path {text!r}")
    items = parts[1:]
    return [(items[i], items[i + 1]) for i in range(0, len(items), 2)]


def read_csv(directory: Path, suffix: str) -> list[dict[str, str]]:
    matches = sorted(directory.glob(f"*{suffix}.csv"))
    if len(matches) != 1:
        raise SourceError(f"expected exactly one *{suffix}.csv in {directory}, found {len(matches)}")
    try:
        with matches[0].open(newline="", encoding="utf-8-sig") as handle:
            return list(csv.DictReader(handle))
    except OSError as exc:
        raise SourceError(f"could not read {matches[0]}: {exc}") from exc


def load_export(directory: Path) -> Export:
    if not directory.is_dir():
        raise SourceError(f"{directory} is not a directory")

    models = {
        row["semantic_id"]: Model(
            id=row["semantic_id"],
            name=localized(row["ui_name"]) or row["system_name"],
            description=localized(row["description"]),
            scope=row["ontology_scope"].strip(),
        )
        for row in read_csv(directory, "-models")
    }

    fields = {}
    for row in read_csv(directory, "-fields"):
        fields[row["semantic_id"]] = Field(
            id=row["semantic_id"],
            name=localized(row["ui_name"]) or row["system_name"],
            description=localized(row["description"]),
            path=parse_path(row["ontology_path"], row["semantic_id"]),
            value_type=row["expected_value_type"].strip(),
            refs=split_refs(row.get("_expected_refs", "")),
        )

    rows = []
    for row in read_csv(directory, "-model-field-overrides"):
        if row["model_semantic_id"] not in models:
            raise SourceError(f"override row refers to unknown model {row['model_semantic_id']}")
        if row["field_semantic_id"] and row["field_semantic_id"] not in fields:
            raise SourceError(f"override row refers to unknown field {row['field_semantic_id']}")
        if row["is_hidden"].strip().lower() == "true":
            continue
        rows.append(
            Row(
                model=row["model_semantic_id"],
                field_id=row["field_semantic_id"],
                position=int(row["position"] or 0),
                name=localized(row["display_name"]),
                description=localized(row["description"]),
                collection=localized(row["collection_name"]),
                value_type=row["expected_value_type"].strip(),
                set_value=row["set_value"].strip(),
                min_occurs=int(row["min_occurs"] or 0),
                max_occurs=int(row["max_occurs"]) if row["max_occurs"].strip() else None,
                refs=split_refs(row["refs"]),
            )
        )

    ontologies = [
        f"{row['ontology_name']} {row['version']}".strip() for row in read_csv(directory, "-ontologies")
    ]
    return Export(models, fields, rows, ontologies)


# --- Generation --------------------------------------------------------------


class Namespaces:
    def __init__(self, extra: dict[str, str]):
        self.prefixes = {**DEFAULT_NAMESPACES, **extra}

    def iri(self, curie: str) -> URIRef:
        prefix, _, local = curie.partition(":")
        if prefix not in self.prefixes or not local:
            raise SourceError(
                f"unknown prefix in {curie!r}; add it with --namespace {prefix}=<namespace IRI>"
            )
        return URIRef(self.prefixes[prefix] + local)


@dataclass
class Report:
    properties: int = 0
    targets: dict[str, str] = field(default_factory=dict)
    shared_scopes: dict[str, list[str]] = field(default_factory=dict)
    generic_scopes: dict[str, str] = field(default_factory=dict)
    unresolved: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    warnings: list[str] = field(default_factory=list)
    missing_refs: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))


def add_value_constraints(
    graph: Graph, shape: URIRef, row: Row, fld: Field, export: Export, ns: Namespaces, report: Report
) -> None:
    value_type = row.value_type or fld.value_type
    refs = row.refs or fld.refs
    last_class = fld.path[-1][1]
    where = f"{row.model}/{fld.id} {fld.name}"

    if row.set_value:
        if value_type == "Concept":
            graph.add((shape, SH.hasValue, URIRef(row.set_value)))
        else:
            report.warnings.append(f"{where}: set_value ignored for value type {value_type or '?'}")

    if value_type in ("Model", "Collection"):
        # Use the classes of the referenced models when all of them are in the
        # export. Otherwise (no refs, or a ref from a linked project) fall back to
        # the last class of the path: a model or collection can only narrow it, so
        # it is always a valid minimum.
        missing = [ref for ref in refs if ref not in export.models]
        for ref in missing:
            report.missing_refs[ref].append(where)
        classes: list[str] = []
        if refs and not missing:
            for ref in refs:
                if export.models[ref].scope not in classes:
                    classes.append(export.models[ref].scope)
        elif last_class not in TRIVIAL_CLASSES:
            classes = [last_class]
        add_class_constraint(graph, shape, classes, ns)
    elif value_type in ("Concept", "URI"):
        graph.add((shape, SH.nodeKind, SH.IRI))
    elif value_type == "String":
        graph.add((shape, SH.nodeKind, SH.Literal))
    elif value_type == "Integer":
        # Scores such as confidences are decimals, so a strict xsd:integer would
        # reject valid data. Accept any numeric literal.
        add_alternatives(graph, shape, [(SH.datatype, datatype) for datatype in NUMERIC_DATATYPES])
        report.warnings.append(f"{where}: value type Integer accepted as any numeric datatype")
    else:
        report.warnings.append(f"{where}: unknown value type {value_type!r}; no value constraint")


def add_class_constraint(graph: Graph, shape: URIRef, classes: list[str], ns: Namespaces) -> None:
    if len(classes) == 1:
        graph.add((shape, SH["class"], ns.iri(classes[0])))
    elif classes:
        add_alternatives(graph, shape, [(SH["class"], ns.iri(cls)) for cls in classes])


def add_alternatives(graph: Graph, shape: URIRef, alternatives: list[tuple[URIRef, URIRef]]) -> None:
    members = []
    for predicate, value in alternatives:
        member = BNode()
        graph.add((member, predicate, value))
        members.append(member)
    head = BNode()
    Collection(graph, head, members)
    graph.add((shape, SH["or"], head))


def build_graph(
    export: Export, ns: Namespaces, target_overrides: dict[str, str], severity: URIRef
) -> tuple[Graph, Report]:
    graph = Graph()
    report = Report()
    graph.bind("sh", SH)
    graph.bind("rdfs", RDFS)
    graph.bind("xsd", XSD)
    graph.bind("dcterms", DCTERMS)
    graph.bind("owl", OWL)
    graph.bind("provolone", SHAPES)
    for prefix, namespace in ns.prefixes.items():
        if prefix != "rdfs":
            graph.bind(prefix, Namespace(namespace))

    ontology = URIRef(SHAPES_NS + "pletka")
    graph.add((ontology, RDF.type, OWL.Ontology))
    graph.add((ontology, RDFS.label, Literal("PROVOLONE SHACL shapes generated from Pletka", lang="en")))

    scope_counts = Counter(model.scope for model in export.models.values())
    rows_by_model: dict[str, list[Row]] = defaultdict(list)
    for row in export.rows:
        rows_by_model[row.model].append(row)

    for model in export.models.values():
        node = SHAPES[model.id]
        graph.add((node, RDF.type, SH.NodeShape))
        graph.add((node, RDFS.label, Literal(model.name, lang="en")))
        if model.description:
            graph.add((node, RDFS.comment, Literal(model.description, lang="en")))
        graph.add((node, DCTERMS.identifier, Literal(model.id)))

        target = target_overrides.get(model.id)
        if target:
            graph.add((node, SH.targetClass, ns.iri(target)))
            report.targets[model.id] = target
        elif model.scope in UNTARGETED_SCOPES:
            report.generic_scopes[model.id] = model.scope
        elif scope_counts[model.scope] > 1:
            report.shared_scopes.setdefault(model.scope, []).append(model.id)
        else:
            graph.add((node, SH.targetClass, ns.iri(model.scope)))
            report.targets[model.id] = model.scope

        used: set[str] = set()
        for row in sorted(rows_by_model[model.id], key=lambda r: r.position):
            if not row.field_id:
                kind = f"{row.collection} (collection)" if row.collection in LINKED_COLLECTIONS else row.name
                report.unresolved[model.id].append(kind)
                continue
            fld = export.fields[row.field_id]
            local = f"{model.id}.{fld.id}" if fld.id not in used else f"{model.id}.{fld.id}-{row.position}"
            used.add(fld.id)
            shape = SHAPES[local]
            graph.add((node, SH.property, shape))
            graph.add((shape, RDF.type, SH.PropertyShape))

            properties = [ns.iri(prop) for prop, _ in fld.path]
            if len(properties) == 1:
                graph.add((shape, SH.path, properties[0]))
            else:
                head = BNode()
                Collection(graph, head, properties)
                graph.add((shape, SH.path, head))

            graph.add((shape, SH.name, Literal(row.name or fld.name, lang="en")))
            description = row.description or fld.description
            if description:
                graph.add((shape, SH.description, Literal(description, lang="en")))
            graph.add((shape, SH.order, Literal(row.position)))
            graph.add((shape, DCTERMS.identifier, Literal(fld.id)))
            if severity != SH.Violation:
                graph.add((shape, SH.severity, severity))
            if row.min_occurs > 0:
                graph.add((shape, SH.minCount, Literal(row.min_occurs)))
            if row.max_occurs is not None:
                graph.add((shape, SH.maxCount, Literal(row.max_occurs)))
            add_value_constraints(graph, shape, row, fld, export, ns, report)
            report.properties += 1

    used_fields = {row.field_id for row in export.rows if row.field_id}
    for fld in export.fields.values():
        if fld.id not in used_fields:
            report.warnings.append(f"{fld.id} {fld.name}: field is not used by any model")
    return graph, report


def render(graph: Graph, export: Export, source: str, today: str) -> str:
    header = [
        "# Generated by scripts/pletka_to_shacl.py. Do not edit by hand; rerun the script.",
        f"# Source: Pletka export {source}",
        f"# Generated: {today}",
        f"# Ontologies: {', '.join(export.ontologies)}",
        "#",
        "# One NodeShape per Pletka model, one property shape per field the model uses.",
        "# Fields from linked projects have no ontology path in the export and are not covered.",
        "",
    ]
    return "\n".join(header) + graph.serialize(format="turtle")


# --- Report ------------------------------------------------------------------


def print_report(export: Export, report: Report, output: Path) -> None:
    print(
        f"{len(export.models)} models, {report.properties} property shapes, "
        f"{len(report.targets)} with a target class."
    )
    if report.shared_scopes:
        print("\nNo target class (scope class shared by several models; they need a discriminator):")
        for scope, ids in sorted(report.shared_scopes.items()):
            print(f"  {scope}: {', '.join(ids)}")
    if report.generic_scopes:
        print("\nNo target class (scope class too generic):")
        for model_id, scope in sorted(report.generic_scopes.items()):
            print(f"  {model_id}: {scope}")
    total = sum(len(items) for items in report.unresolved.values())
    if total:
        print(f"\nNot covered: {total} override rows without a field id (no ontology path in the export):")
        for model_id in export.models:
            items = report.unresolved.get(model_id)
            if items:
                print(f"  {model_id} {export.models[model_id].name}: {len(items)}: {', '.join(items)}")
    for ref, places in sorted(report.missing_refs.items()):
        report.warnings.append(f"{ref} is referenced but not in the export, so the class at the end of the path is checked instead: {', '.join(places)}")
    if report.warnings:
        print("\nWarnings:")
        for warning in report.warnings:
            print(f"  {warning}")


# --- CLI ---------------------------------------------------------------------


def key_value(text: str) -> tuple[str, str]:
    key, separator, value = text.partition("=")
    if not separator or not key or not value:
        raise argparse.ArgumentTypeError(f"expected KEY=VALUE, got {text!r}")
    return key.strip(), value.strip()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate SHACL shapes from a Pletka (SRDM) project export.",
    )
    parser.add_argument("export", type=Path, help="Directory with the exported CSV files")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help=f"Output file (default: {DEFAULT_OUTPUT})")
    parser.add_argument(
        "--target",
        type=key_value,
        action="append",
        default=[],
        metavar="MODEL=CLASS",
        help="Target class for a model, e.g. PROM.17=crmdig:D14_Software. Overrides the model's scope class; "
        "needed for models whose scope class is shared.",
    )
    parser.add_argument(
        "--namespace",
        type=key_value,
        action="append",
        default=[],
        metavar="PREFIX=IRI",
        help="Namespace for a prefix used in the export (adds to or replaces the built-in ones)",
    )
    parser.add_argument(
        "--severity",
        choices=sorted(SEVERITIES),
        default="violation",
        help="Severity of every generated constraint (default: violation)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Do not write; exit 1 if the output file is missing or differs from the export",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    ns = Namespaces(dict(args.namespace))
    try:
        export = load_export(args.export)
        for model_id, _ in args.target:
            if model_id not in export.models:
                raise SourceError(f"--target: unknown model {model_id}")
        graph, report = build_graph(export, ns, dict(args.target), SEVERITIES[args.severity])
    except SourceError as exc:
        print(f"error: {exc}. {args.output} was left unchanged.", file=sys.stderr)
        return 2

    print_report(export, report, args.output)
    print()

    if args.check:
        if not args.output.is_file():
            print(f"{args.output} is missing. Rerun without --check to generate it.")
            return 1
        current = Graph().parse(args.output, format="turtle")
        if isomorphic(current, graph):
            print(f"{args.output} is up to date.")
            return 0
        print(f"{args.output} is out of date. Rerun without --check to regenerate it.")
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(graph, export, args.export.name, date.today().isoformat()), encoding="utf-8")
    print(f"Wrote {len(graph)} triples to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
