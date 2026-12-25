#!/usr/bin/env python3
"""Build the PROVOLONE record of a pipeline (entities and steps) from a short YAML file.

    python scripts/build_provenance.py pipeline.yml -o provenance/pipeline.jsonld
    python scripts/build_provenance.py pipeline.yml -o provenance/pipeline.ttl --format turtle
    python scripts/build_provenance.py pipeline.yml --check        # checks only, writes nothing

The YAML schema is `provolone-provenance/examples/build/pipeline.yml` and the section
"Building the record from YAML" in `references/output.md`. Covered: project, actors,
software, digital objects, services and pipeline steps. Per-item statuses (ZE4, ZE12,
ZE14, ZE60) are out of scope: write a project-specific generator for them.

The script never drops a key silently. Unknown keys, missing required fields, duplicate
slugs, unresolved references, unknown `provoc:` concepts and bad timestamps are all
reported, then it exits with code 1. Before writing it parses its own JSON-LD with the
pinned contexts and compares the triples with the ones the YAML model should produce, so
a term that a context does not define (and that JSON-LD would drop) fails the build.

Output is deterministic: slugs derive from names, nodes and keys have a fixed order, and
no clock or random value is read.

Exit codes: 0 ok, 1 errors in the YAML or the build, 2 a Python dependency is missing.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

try:
    import yaml
except ImportError:
    print(
        "error: missing Python dependency (yaml). Install with:\n"
        f"  python -m pip install -r {SCRIPTS_DIR / 'requirements.txt'}",
        file=sys.stderr,
    )
    sys.exit(2)

from validate import inline_contexts  # noqa: E402  (exits with an install hint if rdflib is missing)
from rdflib import RDF, RDFS, XSD, Dataset, Graph, Literal, Namespace, URIRef  # noqa: E402

SKILL_ROOT = SCRIPTS_DIR.parent
VOCABULARY = SKILL_ROOT / "references" / "vocabulary.md"

SCHEMA = "provolone-build/1"
SHARED_CONTEXTS = [
    "https://linked.art/ns/v1/linked-art.json",
    "https://docs.swissartresearch.net/ordea-report/provolone-context.jsonld",
]
PROVOC = "https://vocabulary.swissartresearch.net/provolone/"
AAT_URL = "https://vocab.getty.edu/aat/300404630"

CRM = Namespace("http://www.cidoc-crm.org/cidoc-crm/")
CRMDIG = Namespace("http://www.ics.forth.gr/isl/CRMdig/")
AAAO = Namespace("https://ontology.swissartresearch.net/aaao/")
CRMPE = Namespace("http://parthenos.d4science.org/CRMext/CRMpe.rdfs/")

RESERVED_PREFIXES = {"provoc", "crm", "crmdig", "aaao", "crmpe", "rdf", "rdfs", "xsd", "la", "dig", "skos", "owl", "sh"}
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
PREFIX = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
DATETIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?(Z|[+-]\d{2}:\d{2})$")

# Step kinds: JSON-LD type, RDF class, IRI segment.
STEP_KINDS = {
    "digital_reading": ("DigitalReading", AAAO.ZE17_Digital_Reading, "digitalreading"),
    "digital_machine_event": ("DigitalMachineEvent", CRMDIG.D7_Digital_Machine_Event, "digitalmachineevent"),
}
ACTOR_KINDS = {"actor": ("Actor", CRM.E39_Actor), "person": ("Person", CRM.E21_Person), "group": ("Group", CRM.E74_Group)}
OBJECT_KINDS = {"dataset", "model"}

TOP_KEYS = {"schema", "base", "prefixes", "graph", "project", "actors", "software", "digital_objects", "services", "steps"}


# ---------------------------------------------------------------------------
# YAML loading: strict (duplicate keys fail, timestamps stay strings)
# ---------------------------------------------------------------------------


class StrictLoader(yaml.SafeLoader):
    pass


StrictLoader.yaml_implicit_resolvers = {
    key: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def _construct_mapping(loader: StrictLoader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=True)
        if key in seen:
            raise yaml.constructor.ConstructorError(
                None, None, f"duplicate key {key!r}", key_node.start_mark
            )
        seen.add(key)
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping)


# ---------------------------------------------------------------------------
# Vocabulary lookup (references/vocabulary.md is the only source of provoc: IRIs)
# ---------------------------------------------------------------------------


def load_vocabulary() -> dict[str, dict]:
    """IRI -> {label, parent, use} for every concept of the bundled SARI vocabulary."""
    concepts: dict[str, dict] = {}
    use = ""
    for line in VOCABULARY.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            use = ""
        elif line.startswith("**Use:**"):
            use = line[len("**Use:**"):].strip()
        elif line.startswith("| ") and "`" in line:
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            match = re.fullmatch(r"`(\S+)`", cells[1]) if len(cells) > 2 else None
            if match:
                concepts[match.group(1)] = {"label": cells[0], "parent": cells[2], "use": use}
    return concepts


# ---------------------------------------------------------------------------
# Validation of the YAML structure
# ---------------------------------------------------------------------------


class Errors(list):
    def add(self, path: str, message: str) -> None:
        self.append(f"{path}: {message}")


def slugify(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def check_keys(obj, path: str, allowed: set[str], required: set[str], errors: Errors) -> bool:
    if not isinstance(obj, dict):
        errors.add(path, f"must be a mapping, found {type(obj).__name__}")
        return False
    ok = True
    for key in sorted(set(obj) - allowed, key=str):
        errors.add(f"{path}.{key}", f"unknown key (allowed: {', '.join(sorted(allowed))})")
        ok = False
    for key in sorted(required - set(obj)):
        errors.add(f"{path}.{key}", "required but missing")
        ok = False
    return ok


def text_value(obj: dict, key: str, path: str, errors: Errors) -> str | None:
    value = obj.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        errors.add(f"{path}.{key}", "must be a non-empty string")
        return None
    return value


def text_list(obj: dict, key: str, path: str, errors: Errors) -> list[str]:
    value = obj.get(key)
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        errors.add(f"{path}.{key}", "must be a list of non-empty strings")
        return []
    return value


class Resolver:
    """Expands CURIEs and looks concepts up; collects errors instead of raising."""

    def __init__(self, base_prefix: str, base_iri: str, prefixes: dict[str, str], errors: Errors):
        self.prefixes = {base_prefix: base_iri, "provoc": PROVOC, **prefixes}
        self.errors = errors
        self.vocabulary = load_vocabulary()

    def expand(self, value: str, path: str) -> str | None:
        if re.match(r"^https?://", value):
            return value
        prefix, sep, local = value.partition(":")
        if not sep or prefix not in self.prefixes or not local:
            self.errors.add(path, f"{value!r} is neither an http(s) IRI nor a CURIE with a declared prefix")
            return None
        return self.prefixes[prefix] + local

    def compact(self, iri: str) -> str:
        """Shortest CURIE for an IRI, so that the JSON-LD stays readable."""
        best = None
        for prefix, namespace in self.prefixes.items():
            if iri.startswith(namespace) and iri != namespace and (best is None or len(namespace) > len(best[1])):
                best = (prefix, namespace)
        return f"{best[0]}:{iri[len(best[1]):]}" if best else iri

    def concept(self, spec, path: str, section_use: str | None) -> dict | None:
        """A concept is a `provoc:` CURIE/IRI found in the bundled vocabulary, or {id, label}."""
        if isinstance(spec, str):
            iri = self.expand(spec, path)
            if iri is None:
                return None
            if not iri.startswith(PROVOC):
                self.errors.add(path, f"{spec!r} is not a provoc: concept; give it as a mapping with `id` and `label`")
                return None
            entry = self.vocabulary.get(iri)
            if entry is None:
                self.errors.add(path, f"{spec!r} is not in references/vocabulary.md (concept IRIs are never minted)")
                return None
            if section_use and not entry["use"].startswith(section_use):
                self.errors.add(path, f"{spec!r} is a concept for '{entry['use'].split('.')[0]}', not for '{section_use}'")
                return None
            if section_use and not entry["parent"]:
                self.errors.add(path, f"{spec!r} is the root of its branch, not a concept to assign")
                return None
            return {"iri": iri, "label": entry["label"]}
        if isinstance(spec, dict):
            if not check_keys(spec, path, {"id", "label"}, {"id", "label"}, self.errors):
                return None
            iri = self.expand(spec["id"], f"{path}.id") if isinstance(spec["id"], str) else None
            if not isinstance(spec["label"], str) or not spec["label"].strip():
                self.errors.add(f"{path}.label", "must be a non-empty string")
                return None
            return {"iri": iri, "label": spec["label"]} if iri else None
        self.errors.add(path, "must be a provoc: concept (string) or a mapping with `id` and `label`")
        return None


def parse_timestamp(value, path: str, errors: Errors) -> datetime | None:
    if not isinstance(value, str) or not DATETIME.match(value):
        errors.add(path, "must be a quoted xsd:dateTime with a timezone offset, e.g. \"2026-02-13T10:47:26+01:00\"")
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        errors.add(path, f"{value!r} is not a valid date and time")
        return None


def parse_model(data, errors: Errors) -> dict | None:
    """Check the YAML structure and return a normalised model, or None after reporting errors."""
    if not check_keys(data, "$", TOP_KEYS, {"schema", "base", "project", "steps"}, errors):
        if isinstance(data, dict) and "statuses" in data:
            errors.add("$.statuses", "per-item statuses are out of scope for this script: use a project-specific generator")
        return None
    if data["schema"] != SCHEMA:
        errors.add("$.schema", f"must be {SCHEMA!r}, found {data['schema']!r}")

    base = data["base"]
    base_ok = check_keys(base, "$.base", {"iri", "prefix"}, {"iri", "prefix"}, errors)
    if base_ok:
        if not (isinstance(base["iri"], str) and re.match(r"^https?://\S+[/#]$", base["iri"])):
            errors.add("$.base.iri", "must be an http(s) IRI ending in / or #")
            base_ok = False
        if not (isinstance(base["prefix"], str) and PREFIX.match(base["prefix"])) or base["prefix"] in RESERVED_PREFIXES:
            errors.add("$.base.prefix", f"must be a new prefix name (not one of {', '.join(sorted(RESERVED_PREFIXES))})")
            base_ok = False
    prefixes = data.get("prefixes", {})
    if not isinstance(prefixes, dict):
        errors.add("$.prefixes", "must be a mapping of prefix to IRI")
        prefixes = {}
    clean_prefixes = {}
    for name, iri in prefixes.items():
        if not (isinstance(name, str) and PREFIX.match(name)) or name in RESERVED_PREFIXES or (base_ok and name == base["prefix"]):
            errors.add(f"$.prefixes.{name}", "invalid or reserved prefix name")
        elif not (isinstance(iri, str) and re.match(r"^https?://\S+[/#]$", iri)):
            errors.add(f"$.prefixes.{name}", "must be an http(s) IRI ending in / or #")
        else:
            clean_prefixes[name] = iri
    if not base_ok:
        return None

    resolver = Resolver(base["prefix"], base["iri"], clean_prefixes, errors)
    model: dict = {"base": base, "prefixes": clean_prefixes, "resolver": resolver}

    def new_slug(entity: dict, path: str, seen: dict[str, str]) -> str | None:
        slug = entity.get("slug") or slugify(entity.get("name", "") if isinstance(entity.get("name"), str) else "")
        if not isinstance(slug, str) or not SLUG.match(slug):
            errors.add(f"{path}.slug", "must be lowercase ASCII words joined by hyphens (derive it from `name` or set `slug`)")
            return None
        if slug in seen:
            errors.add(f"{path}.slug", f"duplicate slug {slug!r} (also used at {seen[slug]})")
            return None
        seen[slug] = path
        return slug

    def entity_list(section: str, allowed: set[str], required: set[str]) -> list[tuple[str, dict]]:
        items = data.get(section, [])
        if not isinstance(items, list):
            errors.add(f"$.{section}", "must be a list")
            return []
        valid, seen = [], {}
        for index, item in enumerate(items):
            path = f"$.{section}[{index}]"
            if check_keys(item, path, allowed, required, errors):
                slug = new_slug(item, path, seen)
                if slug:
                    valid.append((slug, item))
        return valid

    # project
    project = data["project"]
    if check_keys(project, "$.project", {"name", "slug", "description", "participants"}, {"name"}, errors):
        slug = project.get("slug") or slugify(project["name"]) if isinstance(project["name"], str) else ""
        if not SLUG.match(slug or ""):
            errors.add("$.project.slug", "must be lowercase ASCII words joined by hyphens")
        model["project"] = {
            "slug": slug,
            "name": text_value(project, "name", "$.project", errors),
            "description": text_value(project, "description", "$.project", errors),
            "participants": [],
        }
        participants = project.get("participants", [])
        if not isinstance(participants, list):
            errors.add("$.project.participants", "must be a list")
            participants = []
        for index, person in enumerate(participants):
            path = f"$.project.participants[{index}]"
            if check_keys(person, path, {"actor", "role", "role_label"}, {"actor", "role", "role_label"}, errors):
                role = resolver.concept({"id": person["role"], "label": person["role_label"]}, path, None) if isinstance(person["role"], str) else None
                if role is None and isinstance(person["role"], str) is False:
                    errors.add(f"{path}.role", "must be a CURIE or IRI string")
                model["project"]["participants"].append({"actor": person["actor"], "role": role, "path": path})
    else:
        model["project"] = None

    # actors
    model["actors"] = {}
    for slug, item in entity_list("actors", {"name", "slug", "kind", "identifier", "description"}, {"name"}):
        path = f"$.actors[{slug}]"
        kind = item.get("kind", "actor")
        if kind not in ACTOR_KINDS:
            errors.add(f"{path}.kind", f"must be one of {', '.join(ACTOR_KINDS)}")
            continue
        if kind in {"person", "group"} and not item.get("identifier"):
            errors.add(f"{path}.identifier", f"required for kind {kind!r} (the shapes require an identifier)")
        if kind == "group" and not item.get("description"):
            errors.add(f"{path}.description", "required for kind 'group' (the shapes require a description)")
        model["actors"][slug] = {
            "name": text_value(item, "name", path, errors),
            "kind": kind,
            "identifier": text_value(item, "identifier", path, errors),
            "description": text_value(item, "description", path, errors),
        }

    def identifiers(item: dict, path: str) -> tuple[str | None, str | None]:
        local_path, url = text_value(item, "path", path, errors), text_value(item, "url", path, errors)
        if not local_path and not url:
            errors.add(path, "needs at least one of `path` (relative local path) or `url` (the shapes require an identifier)")
        if local_path and (local_path.startswith(("/", "~")) or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", local_path)):
            errors.add(f"{path}.path", "must be a relative local path (no absolute paths, no file:// or other IRIs)")
        if url and not re.match(r"^https?://\S+$", url):
            errors.add(f"{path}.url", "must be an http(s) URL")
        return local_path, url

    # software
    model["software"] = {}
    for slug, item in entity_list("software", {"name", "slug", "description", "path", "url"}, {"name", "description"}):
        path = f"$.software[{slug}]"
        local_path, url = identifiers(item, path)
        model["software"][slug] = {
            "name": text_value(item, "name", path, errors),
            "description": text_value(item, "description", path, errors),
            "path": local_path,
            "url": url,
        }

    # digital objects
    model["objects"] = {}
    for slug, item in entity_list("digital_objects", {"name", "slug", "kind", "description", "path", "url", "iri"}, {"name", "description"}):
        path = f"$.digital_objects[{slug}]"
        kind = item.get("kind")
        if kind is not None and kind not in OBJECT_KINDS:
            errors.add(f"{path}.kind", f"must be one of {', '.join(sorted(OBJECT_KINDS))}")
        local_path, url = identifiers(item, path)
        external = item.get("iri")
        if external is not None and not (isinstance(external, str) and re.match(r"^https?://\S+$", external)):
            errors.add(f"{path}.iri", "must be an absolute http(s) IRI")
            external = None
        model["objects"][slug] = {
            "name": text_value(item, "name", path, errors),
            "description": text_value(item, "description", path, errors),
            "kind": kind,
            "path": local_path,
            "url": url,
            "iri": external,
        }

    # services
    model["services"] = {}
    for slug, item in entity_list("services", {"name", "slug", "description", "type"}, {"name", "description"}):
        path = f"$.services[{slug}]"
        service_type = resolver.concept(item["type"], f"{path}.type", "Service type") if "type" in item else None
        model["services"][slug] = {
            "name": text_value(item, "name", path, errors),
            "description": text_value(item, "description", path, errors),
            "type": service_type,
        }

    # steps
    model["steps"] = {}
    step_required = {"name", "kind", "type", "description", "timespan"}
    step_allowed = step_required | {"slug", "tasks", "inputs", "models", "outputs", "code", "services", "actors", "log_files", "next"}
    for slug, item in entity_list("steps", step_allowed, step_required):
        path = f"$.steps[{slug}]"
        if item["kind"] not in STEP_KINDS:
            errors.add(f"{path}.kind", f"must be one of {', '.join(STEP_KINDS)}")
            continue
        step_type = resolver.concept(item["type"], f"{path}.type", "Step type")
        tasks_spec = item.get("tasks", [])
        if not isinstance(tasks_spec, list):
            errors.add(f"{path}.tasks", "must be a list of task concepts")
            tasks_spec = []
        tasks = [resolver.concept(task, f"{path}.tasks[{i}]", "Task type") for i, task in enumerate(tasks_spec)]
        stamps = item["timespan"]
        begin = end = None
        if check_keys(stamps, f"{path}.timespan", {"begin", "end"}, {"begin", "end"}, errors):
            begin_dt = parse_timestamp(stamps["begin"], f"{path}.timespan.begin", errors)
            end_dt = parse_timestamp(stamps["end"], f"{path}.timespan.end", errors)
            if begin_dt and end_dt:
                if begin_dt > end_dt:
                    errors.add(f"{path}.timespan", "begin is after end")
                begin, end = stamps["begin"], stamps["end"]
        model["steps"][slug] = {
            "name": text_value(item, "name", path, errors),
            "description": text_value(item, "description", path, errors),
            "kind": item["kind"],
            "type": step_type,
            "tasks": [task for task in tasks if task],
            "begin": begin,
            "end": end,
            "refs": {key: text_list(item, key, path, errors) for key in ("inputs", "models", "outputs", "code", "services", "actors", "log_files", "next")},
        }

    # references resolve inside the section named by their key
    targets = {
        "inputs": "objects", "models": "objects", "outputs": "objects", "log_files": "objects",
        "code": "software", "services": "services", "actors": "actors", "next": "steps",
    }
    for slug, step in model["steps"].items():
        for key, refs in step["refs"].items():
            for ref in refs:
                if ref not in model[targets[key]]:
                    errors.add(f"$.steps[{slug}].{key}", f"{ref!r} is not a slug in `{ {'objects': 'digital_objects'}.get(targets[key], targets[key]) }`")
                elif key == "next" and ref == slug:
                    errors.add(f"$.steps[{slug}].next", "a step cannot follow itself")
    if model["project"]:
        for person in model["project"]["participants"]:
            if person["actor"] not in model["actors"]:
                errors.add(person["path"] + ".actor", f"{person['actor']!r} is not a slug in `actors`")
    graph = data.get("graph")
    if graph is not None and not (isinstance(graph, str) and SLUG.match(graph)):
        errors.add("$.graph", "must be a slug (lowercase ASCII words joined by hyphens)")
        graph = None
    model["graph"] = graph or (model["project"]["slug"] if model["project"] else "pipeline")
    return model


# ---------------------------------------------------------------------------
# JSON-LD plus the triples it must produce
# ---------------------------------------------------------------------------


class Record:
    """Builds JSON-LD nodes and, separately, the RDF triples they stand for."""

    def __init__(self, model: dict):
        self.model = model
        self.resolver: Resolver = model["resolver"]
        self.base = model["base"]["iri"]
        self.nodes: list[dict] = []
        self.triples: set[tuple] = set()

    # -- ids and small helpers
    def node_id(self, path: str) -> tuple[str, URIRef]:
        return f"{self.model['base']['prefix']}:{path}", URIRef(self.base + path)

    def add(self, subject: URIRef, predicate, obj) -> None:
        self.triples.add((subject, predicate, obj))

    def typed(self, subject: URIRef, rdf_class) -> None:
        self.add(subject, RDF.type, rdf_class)

    def child(self, parent_id: str, parent: URIRef, role: str) -> tuple[str, URIRef]:
        return f"{parent_id}/{role}", URIRef(f"{parent}/{role}")

    def concept_node(self, concept: dict) -> dict:
        iri = URIRef(concept["iri"])
        self.typed(iri, CRM.E55_Type)
        self.add(iri, RDFS.label, Literal(concept["label"]))
        return {"id": self.resolver.compact(concept["iri"]), "type": "Type", "_label": concept["label"]}

    def text_node(self, parent_id, parent, role, json_type, rdf_class, link_key, link_pred, text):
        cid, curi = self.child(parent_id, parent, role)
        self.add(parent, link_pred, curi)
        self.typed(curi, rdf_class)
        self.add(curi, CRM.P190_has_symbolic_content, Literal(text))
        return {"id": cid, "type": json_type, "content": text}

    def identified_by(self, parent_id, parent, name, extra=()):
        nodes = [self.text_node(parent_id, parent, "name", "Name", CRM.E33_E41_Linguistic_Appellation, "identified_by", CRM.P1_is_identified_by, name)]
        nodes += list(extra)
        return nodes if len(nodes) > 1 else nodes[0]

    def description(self, parent_id, parent, text):
        return self.text_node(parent_id, parent, "description", "LinguisticObject", CRM.E33_Linguistic_Object, "referred_to_by", CRM.P67i_is_referred_to_by, text)

    def identifier(self, parent_id, parent, role, text, url=False):
        node = self.text_node(parent_id, parent, role, "Identifier", CRM.E42_Identifier, "identified_by", CRM.P1_is_identified_by, text)
        if url:
            _, curi = self.child(parent_id, parent, role)
            aat = URIRef(AAT_URL)
            self.add(curi, CRM.P2_has_type, aat)
            self.typed(aat, CRM.E55_Type)
            self.add(aat, RDFS.label, Literal("URL"))
            node["classified_as"] = {"id": AAT_URL, "type": "Type", "_label": "URL"}
        return node

    def ref(self, path: str, json_type: str) -> tuple[dict, URIRef]:
        rid, uri = self.node_id(path)
        return {"id": rid, "type": json_type}, uri

    # -- entities
    def object_ref(self, slug: str) -> tuple[dict, URIRef]:
        obj = self.model["objects"][slug]
        if obj["iri"]:
            return {"id": obj["iri"], "type": "DigitalObject"}, URIRef(obj["iri"])
        return self.ref(self.object_path(slug), "DigitalObject")

    def object_path(self, slug: str) -> str:
        kind = self.model["objects"][slug]["kind"]
        return f"digitalobject/{kind + '/' if kind else ''}{slug}"

    def build(self) -> dict:
        model = self.model
        project = model["project"]
        project_path = f"project/{project['slug']}"
        pid, puri = self.node_id(project_path)
        node = {"id": pid, "type": "Project"}
        self.typed(puri, CRMPE.PE35_Project)
        node["identified_by"] = self.identified_by(pid, puri, project["name"])
        if project["description"]:
            node["referred_to_by"] = self.description(pid, puri, project["description"])
        participations = []
        for person in project["participants"]:
            actor_slug = person["actor"]
            part_id, part_uri = self.child(pid, puri, f"participation/{actor_slug}")
            actor = model["actors"][actor_slug]
            json_type, rdf_class = ACTOR_KINDS[actor["kind"]]
            actor_ref, actor_uri = self.ref(f"actor/{actor_slug}", json_type)
            self.add(puri, CRM.P01i_is_domain_of, part_uri)
            self.typed(part_uri, CRM.PC14_carried_out_by)
            self.add(part_uri, CRM.P02_has_range, actor_uri)
            role_uri = URIRef(person["role"]["iri"])
            self.add(part_uri, URIRef(str(CRM) + "P14.1_in_the_role_of"), role_uri)
            participations.append({
                "id": part_id,
                "type": "crm:PC14_carried_out_by",
                "crm:P02_has_range": actor_ref,
                "crm:P14.1_in_the_role_of": self.concept_node(person["role"]),
            })
        if participations:
            node["crm:P01i_is_domain_of"] = participations if len(participations) > 1 else participations[0]
        self.nodes.append(node)

        for slug in sorted(model["actors"]):
            actor = model["actors"][slug]
            json_type, rdf_class = ACTOR_KINDS[actor["kind"]]
            aid, auri = self.node_id(f"actor/{slug}")
            self.typed(auri, rdf_class)
            extra = [self.identifier(aid, auri, "identifier", actor["identifier"])] if actor["identifier"] else []
            node = {"id": aid, "type": json_type, "identified_by": self.identified_by(aid, auri, actor["name"], extra)}
            if actor["description"]:
                node["referred_to_by"] = self.description(aid, auri, actor["description"])
            self.nodes.append(node)

        for slug in sorted(model["software"]):
            item = model["software"][slug]
            sid, suri = self.node_id(f"software/{slug}")
            self.typed(suri, CRMDIG.D14_Software)
            extra = self.file_identifiers(sid, suri, item)
            self.nodes.append({
                "id": sid, "type": "Software",
                "identified_by": self.identified_by(sid, suri, item["name"], extra),
                "referred_to_by": self.description(sid, suri, item["description"]),
            })

        for slug in sorted(model["objects"]):
            item = model["objects"][slug]
            oid, ouri = (item["iri"], URIRef(item["iri"])) if item["iri"] else self.node_id(self.object_path(slug))
            self.typed(ouri, CRMDIG.D1_Digital_Object)
            extra = self.file_identifiers(oid, ouri, item)
            self.nodes.append({
                "id": oid, "type": "DigitalObject",
                "identified_by": self.identified_by(oid, ouri, item["name"], extra),
                "referred_to_by": self.description(oid, ouri, item["description"]),
            })

        for slug in sorted(model["services"]):
            item = model["services"][slug]
            vid, vuri = self.node_id(f"service/{slug}")
            self.typed(vuri, CRMPE.PE1_Service)
            node = {
                "id": vid, "type": "crmpe:PE1_Service",
                "identified_by": self.identified_by(vid, vuri, item["name"]),
                "referred_to_by": self.description(vid, vuri, item["description"]),
            }
            if item["type"]:
                self.add(vuri, CRM.P2_has_type, URIRef(item["type"]["iri"]))
                node["classified_as"] = self.concept_node(item["type"])
            self.nodes.append(node)

        for slug in sorted(model["steps"]):
            self.nodes.append(self.step(slug, project_path))
        return self.document()

    def file_identifiers(self, parent_id, parent, item) -> list[dict]:
        nodes = []
        if item["path"]:
            nodes.append(self.identifier(parent_id, parent, "path", item["path"]))
        if item["url"]:
            nodes.append(self.identifier(parent_id, parent, "url", item["url"], url=True))
        return nodes

    def step(self, slug: str, project_path: str) -> dict:
        step = self.model["steps"][slug]
        json_type, rdf_class, segment = STEP_KINDS[step["kind"]]
        sid, suri = self.node_id(f"{segment}/{slug}")
        self.typed(suri, rdf_class)
        types = [step["type"], *sorted(step["tasks"], key=lambda concept: concept["iri"])]
        classified = []
        for concept in types:
            self.add(suri, CRM.P2_has_type, URIRef(concept["iri"]))
            classified.append(self.concept_node(concept))
        node = {
            "id": sid, "type": json_type,
            "identified_by": self.identified_by(sid, suri, step["name"]),
            "referred_to_by": self.description(sid, suri, step["description"]),
            "classified_as": classified if len(classified) > 1 else classified[0],
        }
        project_ref, project_uri = self.ref(project_path, "Project")
        self.add(suri, CRM.P9i_forms_part_of, project_uri)
        node["part_of"] = project_ref
        tid, turi = self.child(sid, suri, "timespan")
        self.add(suri, CRM["P4_has_time-span"], turi)
        self.typed(turi, CRM["E52_Time-Span"])
        self.add(turi, CRM.P82a_begin_of_the_begin, Literal(step["begin"], datatype=XSD.dateTime))
        self.add(turi, CRM.P82b_end_of_the_end, Literal(step["end"], datatype=XSD.dateTime))
        node["timespan"] = {"id": tid, "type": "TimeSpan", "begin_of_the_begin": step["begin"], "end_of_the_end": step["end"]}

        refs = step["refs"]
        links = [
            ("input", "inputs", CRMDIG.L10_had_input, lambda s: self.object_ref(s)),
            ("model", "models", CRMDIG.L10_had_input, lambda s: self.object_ref(s)),
            ("output", "outputs", CRMDIG.L11_had_output, lambda s: self.object_ref(s)),
            ("code", "code", CRMDIG.L23_used_software_or_firmware, lambda s: self.ref(f"software/{s}", "Software")),
            ("crmpe:PP61_used_service", "services", CRMPE.PP61_used_service, lambda s: self.ref(f"service/{s}", "crmpe:PE1_Service")),
            ("crm:P14_carried_out_by", "actors", CRM.P14_carried_out_by,
             lambda s: self.ref(f"actor/{s}", ACTOR_KINDS[self.model["actors"][s]["kind"]][0])),
            ("crmdig:L24_created_logfile", "log_files", CRMDIG.L24_created_logfile, lambda s: self.object_ref(s)),
            ("has_dependency", "next", CRM.P20_had_specific_purpose,
             lambda s: self.ref(f"{STEP_KINDS[self.model['steps'][s]['kind']][2]}/{s}", STEP_KINDS[self.model["steps"][s]["kind"]][0])),
        ]
        for key, ref_key, predicate, make_ref in links:
            values = []
            for target in sorted(set(refs[ref_key])):
                ref, uri = make_ref(target)
                self.add(suri, predicate, uri)
                values.append(ref)
            if values:
                node[key] = values if len(values) > 1 else values[0]
        return node

    def document(self) -> dict:
        local = {self.model["base"]["prefix"]: self.base, "provoc": PROVOC, **self.model["prefixes"]}
        return {"@context": [*SHARED_CONTEXTS, local], "@graph": self.nodes}


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def parse_jsonld(document: dict) -> Graph:
    return Graph().parse(data=json.dumps(inline_contexts(document, strict=True)), format="json-ld")


def namespaces(model: dict) -> dict[str, str]:
    return {
        model["base"]["prefix"]: model["base"]["iri"], "provoc": PROVOC, "aaao": str(AAAO), "crm": str(CRM),
        "crmdig": str(CRMDIG), "crmpe": str(CRMPE), "rdfs": str(RDFS), "xsd": str(XSD), **model["prefixes"],
    }


def render(document: dict, model: dict, fmt: str) -> str:
    if fmt == "jsonld":
        return json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    graph = parse_jsonld(document)
    if fmt == "turtle":
        for prefix, iri in sorted(namespaces(model).items()):
            graph.bind(prefix, iri, override=True)
        return graph.serialize(format="turtle")
    dataset = Dataset()
    named = dataset.graph(URIRef(f"{model['base']['iri']}graph/{model['graph']}"))
    for triple in sorted(graph, key=lambda t: tuple(str(term) for term in t)):
        named.add(triple)
    for prefix, iri in sorted(namespaces(model).items()):
        dataset.bind(prefix, iri, override=True)
    return dataset.serialize(format="trig")


def compare(document: dict, expected: set[tuple]) -> list[str]:
    actual = set(parse_jsonld(document))
    problems = []
    for subject, predicate, obj in sorted(expected - actual, key=str):
        problems.append(f"modelled but missing after JSON-LD parsing (undefined term or wrong mapping?): {subject} {predicate} {obj}")
    for subject, predicate, obj in sorted(actual - expected, key=str):
        problems.append(f"produced by the JSON-LD but not modelled: {subject} {predicate} {obj}")
    return problems


def build(path: Path, fmt: str | None) -> tuple[str | None, list[str]]:
    errors = Errors()
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=StrictLoader)
    except (yaml.YAMLError, OSError) as exc:
        return None, [f"{path}: {exc}"]
    model = parse_model(data, errors)
    if errors or model is None:
        return None, list(errors)
    record = Record(model)
    document = record.build()
    problems = compare(document, record.triples)
    if problems:
        return None, problems
    return render(document, model, fmt or "jsonld"), []


FORMATS = {"jsonld": "jsonld", "json": "jsonld", "ttl": "turtle", "turtle": "turtle", "trig": "trig"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input", type=Path, help="YAML file describing the pipeline")
    parser.add_argument("-o", "--output", type=Path, help="Output file (default: standard output)")
    parser.add_argument("--format", choices=("jsonld", "turtle", "trig"), help="Output format (default: from the output file extension, else jsonld)")
    parser.add_argument("--check", action="store_true", help="Run every check and the JSON-LD round trip, write nothing")
    args = parser.parse_args()

    fmt = args.format
    if fmt is None and args.output is not None:
        fmt = FORMATS.get(args.output.suffix.lower().lstrip("."))
    text, problems = build(args.input, fmt)
    if problems:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        print(f"{len(problems)} error(s)", file=sys.stderr)
        return 1
    if args.check:
        print(f"ok: {args.input}")
        return 0
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print(f"wrote {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
