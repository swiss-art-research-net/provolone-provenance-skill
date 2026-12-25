# Phase 3 — Serialize and output

How to write PROVOLONE metadata out: which format, which JSON-LD contexts, and which IRIs to give each node. Examples come from the GRP image classification pipeline ([`examples/grp-image-classification-questionnaire.md`](../examples/grp-image-classification-questionnaire.md)).

---

## Formats

| Format | Use for |
| --- | --- |
| **JSON-LD** (default) | Authoring and delivery. Compatible with Linked Art and the ORDEA recipes. |
| **Turtle** | Reviewing, diffing and debugging. Shows what the JSON-LD actually means in RDF. |
| **TriG** | Loading provenance straight into a triple store, with one named graph per provenance record. Generate it from the JSON-LD; never hand-edit it. See [TriG](#trig-named-graphs). |
| **RDF/XML** | Delivery only, when a consumer requires it. Always generate it from the JSON-LD; never hand-edit it. |

The format is the **user's choice**: ask which ones they want (questionnaire section 2) and generate only those. JSON-LD stays the authored source, so produce it even when the delivery format is TriG. JSON-LD, Turtle and RDF/XML hold one default graph per file; only TriG uses named graphs.

Convert with rdflib and check that the triple count survives the round trip:

```python
from rdflib import Graph

g = Graph().parse("provenance.jsonld", format="json-ld")
g.serialize("provenance.ttl", format="turtle")
assert len(Graph().parse("provenance.ttl", format="turtle")) == len(g)
```

A matching count does not prove nothing was lost — see [undefined terms](#undefined-terms-are-dropped-silently).

### TriG (named graphs)

Put each **provenance record** in its own named graph: one documented pipeline run, or one step with its statuses. Leave the default graph empty. The graph IRI is `{base}graph/{slug}` (e.g. `ex:graph/prediction`), minted deterministically like other [named entities](#minting-instance-ids), so re-loading replaces the same graph. Convert the JSON-LD graph into a `Dataset` and bind the same prefixes as in the Turtle:

```python
from rdflib import Dataset, Graph, URIRef

g = Graph().parse("provenance.jsonld", format="json-ld")
ds = Dataset()
named = ds.graph(URIRef("https://resource.swissartresearch.net/sari-image-classification/graph/prediction"))
for triple in g:
    named.add(triple)
for prefix, namespace in g.namespaces():
    ds.bind(prefix, namespace)
ds.serialize("provenance.trig", format="trig")

union = Dataset(default_union=True).parse("provenance.trig", format="trig")
assert len(union) == len(g)
```

The triples are the same as in the Turtle; only the `<graph-iri> { … }` wrapper is added, so the Turtle guidance and the [undefined terms](#undefined-terms-are-dropped-silently) check apply unchanged.

**Validate TriG through the union of its graphs.** `Graph().parse(..., format="trig")` silently loads nothing when all triples are in named graphs, and pyshacl then reports a vacuous pass. `scripts/validate.py` handles `.trig` correctly; if you call pyshacl yourself, pass `Dataset(default_union=True)` as above. SHACL results do not say which named graph a violation came from.

---

## JSON-LD contexts

Use the two shared contexts, in this order, followed by a project-local context for prefixes:

```json
"@context": [
  "https://linked.art/ns/v1/linked-art.json",
  "https://docs.swissartresearch.net/ordea-report/provolone-context.jsonld",
  {
    "ex": "https://resource.swissartresearch.net/sari-image-classification/",
    "classification_type": "https://resource.swissartresearch.net/type/classification/",
    "provoc": "https://vocabulary.swissartresearch.net/provolone/"
  }
]
```

- **Linked Art** provides the generic terms: `id`, `type`, `_label`, `identified_by`, `referred_to_by`, `classified_as`, `timespan`, `content`, `value`, and types such as `Name`, `Identifier`, `LinguisticObject`, `Type`, `TimeSpan`, `Dimension`, `Actor`.
- **PROVOLONE** adds the pipeline terms:

  | Term | RDF |
  | --- | --- |
  | `Project` | `crmpe:PE35_Project` |
  | `DigitalReading` / `DigitalMachineEvent` | `aaao:ZE17_Digital_Reading` / `crmdig:D7_Digital_Machine_Event` |
  | `DigitalObject` / `Software` | `crmdig:D1_Digital_Object` / `crmdig:D14_Software` |
  | `ClassificatoryStatus` | `aaao:ZE4_Classificatory_Status` |
  | `input`, `model` | `crmdig:L10_had_input` |
  | `output` | `crmdig:L11_had_output` |
  | `code` | `crmdig:L23_used_software_or_firmware` |
  | `part_of` | `crm:P9i_forms_part_of` |
  | `has_dependency` | `crm:P20_had_specific_purpose` |
  | `has_target` | `aaao:ZP11_has_classificatory_subject` |
  | `is_produced_by` | `aaao:ZP42i_was_intentionally_initiated_by` |
  | `confidence` | `aaao:ZP122_has_ascribed_dimension` |

- **The project-local context** binds the entity prefix to the project's base IRI (see [URIs](#uris)), plus any taxonomy and vocabulary prefixes.

### Context pitfalls

- **ZE4 has a type-scoped context.** On a node typed `ClassificatoryStatus` or `aaao:ZE4_Classificatory_Status`, `classified_as` maps to `aaao:ZP12_ascribes_classification` instead of `crm:P2_has_type`. Use one of those two type spellings exactly, or the class label is asserted with the wrong property.
- **Only ZE4 is covered.** The shared context has no aliases for `ZE12`, `ZE14` or `ZE60`, and `has_target` always means *classificatory* subject. For those statuses, use the prefixed AAAo class and properties from the matching ORDEA recipe, or define them in the project-local context. Don't reuse `has_target`.
- **`model` and `input` are the same property.** Both become `crmdig:L10_had_input`, so the RDF doesn't distinguish a model from other inputs. Type or describe the model node so it can be told apart.

### Undefined terms are dropped silently

A JSON-LD key that no context defines produces **no triples and no error**. In GRP, the prediction step's `log_file` link to the skipped-images CSV is not in any context and vanishes in the RDF. The triple-count check can't catch this, because the term is dropped on the first parse.

So: every key must be a term from the contexts above, a prefixed IRI (`crm:P01i_is_domain_of`), or a term you define in the project-local context. After converting, spot-check in the Turtle that every relationship you modelled is there.

---

## URIs

### Base IRI

The base IRI is a **per-project setting**, bound to the entity prefix (`ex:` in the examples) in the project-local context. Record it in the questionnaire (section 2, *IRIs*). If the project hasn't chosen one, ask; don't invent a domain. For drafts and examples, use `https://examples.swissartresearch.net/`.

| Source | Base IRI |
| --- | --- |
| GRP (one namespace per project) | `https://resource.swissartresearch.net/sari-image-classification/` |
| ORDEA recipes | `https://resource.swissartresearch.net/` |

### Entity templates

`{base}{segment}/{id}`. The segment is the class name, lowercased, without spaces.

| Entity | Class | Template | GRP example |
| --- | --- | --- | --- |
| Project | `PE35` | `{base}project/{slug}` | `ex:project/sari-image-classification` |
| Digital reading step | `ZE17` | `{base}digitalreading/{step-slug}` | `ex:digitalreading/prediction` |
| Digital machine event step | `D7` | `{base}digitalmachineevent/{step-slug}` | — |
| Software (code) | `D14` | `{base}software/{slug}` | `ex:software/run-dataset-classification-script` |
| Digital object | `D1` | `{base}digitalobject/[{kind}/]{slug}` | `ex:digitalobject/model/yolo11n-cls-grp` |
| Classificatory status | `ZE4` | `{base}classificatorystatus/{id}` | `ex:classificatorystatus/0000b571…` |
| Referential status | `ZE12` | `{base}referentialstatus/{id}` | — |
| Similarity status | `ZE14` | `{base}similaritystatus/{id}` | — |
| Evental locative status | `ZE60` | `{base}eventlocativestatus/{id}` | — |
| Named graph (TriG only) | — | `{base}graph/{slug}` | `ex:graph/prediction` |
| Actor | `E39` | `{base}actor/{slug}` | `ex:actor/matteo-romanello` |
| Type (project-local) | `E55` | `{base}type/{slug}` | `ex:type/project-lead-operator` |

- The optional `{kind}` groups digital objects (`dataset/`, `model/`). Models typed as `DigitalObject` go under `digitalobject/model/`, not `software/`.
- Prefer external vocabularies for types (Getty AAT, Wikidata) or a dedicated taxonomy namespace (GRP: `classification_type:`) over `{base}type/`.
- Assertion targets (`has_target`) keep the authoritative external URI of the digital object; never mint a local IRI for them (see [`timestamps-and-urls.md`](timestamps-and-urls.md#online-urls-instead-of-local-files)).

### Child nodes

Nodes that only describe a parent get `{parent-iri}/{role}`:

| Role | Node | Example |
| --- | --- | --- |
| `name` | `Name` | `ex:software/train-yolo-notebook/name` |
| `description` | `LinguisticObject` | `ex:digitalreading/prediction/description` |
| `path` | `Identifier` (relative local path) | `ex:digitalobject/model/yolo11n-cls-grp/path` |
| `url` | `Identifier` classified as URL | `ex:digitalobject/model/yolo11n-cls-grp/url` |
| `timespan` | `TimeSpan` | `ex:digitalreading/prediction/timespan` |
| `confidence` | `Dimension` | `ex:classificatorystatus/0000b571…/confidence` |
| `participation/{actor-slug}` | `crm:PC14_carried_out_by` | `ex:project/sari-image-classification/participation/matteo-romanello` |

If a parent needs several children with the same role, use a more specific role name (`/doi` next to `/url`). These role names intentionally replace the ORDEA recipes' numbered `/appellation/{n}` and `/linguisticobject/{n}` segments.

Classify URL identifiers with `https://vocab.getty.edu/aat/300404630` (the form the validated recipes use), as a typed node `{"id", "type": "Type", "_label": "URL"}`.

### Minting instance IDs

IDs must be **deterministic**: regenerating from the same inputs gives the same IRIs. No random UUIDs, and no row numbers if row order can change.

**Named entities** (projects, steps, software, digital objects, actors, local types) get a **slug**: lowercase ASCII, hyphen-separated, derived from the name (`model-training`, `yolo11n-cls-grp`). Leave dates out unless they are part of the identity. A re-run of a step is a separate event and needs its own slug (`prediction-2026-03`), otherwise its statuses collide with the first run's.

**Statuses** get a **hash** of the values that make the assertion unique:

1. Build a canonical key: the defining values as full, expanded IRIs (no prefixes), in a fixed order, joined with `|`.

   | Status | Key |
   | --- | --- |
   | `ZE4` Classificatory | `{step IRI}\|{target URI}\|{class label IRI}` |
   | `ZE14` Similarity | `{step IRI}\|{target A}\|{target B}`, with the two targets sorted if similarity is symmetric |
   | `ZE12`, `ZE60`, others | `{step IRI}`, then the status's defining values (target, referent, place, …) in an order you document |

2. Hash the UTF-8 key with BLAKE2b, 20-byte digest, and use the 40-character hex string as `{id}`:

   ```python
   from hashlib import blake2b

   def status_id(*iris: str) -> str:
       return blake2b("|".join(iris).encode("utf-8"), digest_size=20).hexdigest()

   status_id(
       "https://resource.swissartresearch.net/sari-image-classification/digitalreading/prediction",
       "https://resource.gta.arch.ethz.ch/digitalobject/286326",
       "https://resource.swissartresearch.net/type/classification/machine-produced-document",
   )  # → ex:classificatorystatus/{this hash}
   ```

3. Document the key (fields, order, separator) next to the generator, so anyone can recompute an ID from the data.

Including the step IRI keeps different runs apart, and including the label keeps multiple labels on one target apart.

**Reusing an existing per-item hash is fine** if it is unique per assertion within the project namespace. GRP does this: its status IDs are the images' `localIdentifier`, which `sari-iiif-clip-search` computes as BLAKE2b (20-byte digest) of the **IIIF URL string**, not of the image content. That is unique because GRP stores one prediction per image, but it changes if an IIIF URL is renamed, and it would collide if the pipeline stored several labels per image or a second run reused the IDs.

---

## Building the record from YAML

For the entities and the steps (not the statuses), do not write JSON-LD by hand: write a short YAML file and let **`scripts/build_provenance.py`** produce the JSON-LD, Turtle or TriG. It is the cheapest way to stay within a small context window, because the YAML is about a third of the size of the JSON-LD it produces and the script applies every IRI, child-node and typing rule of this file.

```
python scripts/build_provenance.py provenance/pipeline.yml -o provenance/pipeline.jsonld
python scripts/build_provenance.py provenance/pipeline.yml -o provenance/pipeline.ttl --format turtle   # or trig
python scripts/build_provenance.py provenance/pipeline.yml --check                                      # check only
```

Start from [`examples/build/pipeline.yml`](../examples/build/pipeline.yml), which uses every key (schema `provolone-build/1`). Sections: `base`, `project`, `actors`, `software`, `digital_objects`, `services`, `steps`. A step has `kind` (`digital_reading` = ZE17, `digital_machine_event` = D7), `type` (a step type of [`vocabulary.md`](vocabulary.md)), optional `tasks` (task types, a second `classified_as`), a required `timespan`, and lists of slugs for `inputs`, `models`, `outputs`, `code`, `services`, `actors`, `log_files` and `next` (`has_dependency`). Rules the script enforces:

- Unknown keys, missing required fields (including the identifier, name and description the shapes need), duplicate slugs, unresolved slugs, bad or inverted timestamps and `provoc:` concepts that are not in `vocabulary.md` all fail with the path of the problem, and all of them are listed at once. Nothing is dropped silently, and no concept IRI is minted.
- A concept that is not `provoc:` is written as `{id, label}`; its prefix must be declared in `prefixes`.
- The time-span is required by this skill's convention. The step shapes do not require one (PROM.11 only requires `begin` and `end` when a time-span exists), so use the evidence rules of [`timestamps-and-urls.md`](timestamps-and-urls.md).
- Output is byte-identical for the same YAML: slugs derive from names, order is fixed, there is no clock or randomness.
- Before writing, the script parses its own JSON-LD with the pinned contexts and compares the triples with the ones the YAML implies, so a relation that a context would drop fails the build.
- Statuses (ZE4, ZE12, ZE14, ZE60) are out of scope (a `statuses` key is rejected): add them with a project-specific generator, see below.

Run `scripts/validate.py --no-online-ontologies` on the result as in Phase 2; the output of the example validates.

---

## Large outputs: template plus generator

When a step yields thousands of assertions, don't write them by hand. GRP's pattern:

1. A hand-maintained **template** JSON-LD holds the project, steps, software, digital objects and a few example statuses (`provenance/pipeline_provenance_sample.jsonld`).
2. A **generator** script drops the template's example statuses and emits one status per prediction row. It copies the producing step's time-span from the template and resolves targets to Digital Object URIs (`scripts/generate_prediction_provenance.py`).
3. It writes a committed **sample** (first N rows, e.g. `data/output/provenance_500_sample.jsonld`) and the **full** output, then converts each to RDF/XML.

Fix errors in the template or generator, never in generated files, then regenerate everything downstream.

---

## Worked example

A prediction step and one of its classificatory statuses, trimmed from GRP (context as [above](#json-ld-contexts)):

```json
[
  {
    "id": "ex:digitalreading/prediction",
    "type": "DigitalReading",
    "_label": "GRP Image Classification Prediction",
    "classified_as": "provoc:Prediction",
    "part_of": { "id": "ex:project/sari-image-classification" },
    "timespan": {
      "id": "ex:digitalreading/prediction/timespan",
      "type": "TimeSpan",
      "begin_of_the_begin": "2026-02-13T10:47:26+01:00",
      "end_of_the_end": "2026-03-24T10:14:33+01:00"
    },
    "model": { "id": "ex:digitalobject/model/yolo11n-cls-grp" },
    "code": { "id": "ex:software/run-dataset-classification-script" },
    "input": { "id": "ex:digitalobject/dataset/clip-data-images" },
    "output": { "id": "ex:digitalobject/predictions-test-csv" }
  },
  {
    "id": "ex:classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10",
    "type": "aaao:ZE4_Classificatory_Status",
    "has_target": { "id": "https://resource.gta.arch.ethz.ch/digitalobject/286326", "type": "DigitalObject" },
    "classified_as": {
      "id": "classification_type:machine-produced-document",
      "type": "Type",
      "_label": "machine-produced document"
    },
    "is_produced_by": { "id": "ex:digitalreading/prediction" },
    "timespan": {
      "id": "ex:classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10/timespan",
      "type": "TimeSpan",
      "begin_of_the_begin": "2026-02-13T10:47:26+01:00",
      "end_of_the_end": "2026-03-24T10:14:33+01:00"
    },
    "confidence": {
      "id": "ex:classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10/confidence",
      "type": "Dimension",
      "value": 0.9973
    }
  }
]
```

The same data in Turtle, as rdflib produces it (26 triples; `@base` shortens the project IRIs):

```turtle
@base <https://resource.swissartresearch.net/sari-image-classification/> .
@prefix aaao: <https://ontology.swissartresearch.net/aaao/> .
@prefix classification_type: <https://resource.swissartresearch.net/type/classification/> .
@prefix crm: <http://www.cidoc-crm.org/cidoc-crm/> .
@prefix crmdig: <http://www.ics.forth.gr/isl/CRMdig/> .
@prefix provoc: <https://vocabulary.swissartresearch.net/provolone/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

<digitalreading/prediction> a aaao:ZE17_Digital_Reading ;
    rdfs:label "GRP Image Classification Prediction" ;
    crm:P2_has_type provoc:Prediction ;
    crm:P4_has_time-span <digitalreading/prediction/timespan> ;
    crm:P9i_forms_part_of <project/sari-image-classification> ;
    crmdig:L10_had_input <digitalobject/dataset/clip-data-images>,
        <digitalobject/model/yolo11n-cls-grp> ;
    crmdig:L11_had_output <digitalobject/predictions-test-csv> ;
    crmdig:L23_used_software_or_firmware <software/run-dataset-classification-script> .

<digitalreading/prediction/timespan> a crm:E52_Time-Span ;
    crm:P82a_begin_of_the_begin "2026-02-13T10:47:26+01:00"^^xsd:dateTime ;
    crm:P82b_end_of_the_end "2026-03-24T10:14:33+01:00"^^xsd:dateTime .

<classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10> a aaao:ZE4_Classificatory_Status ;
    crm:P4_has_time-span <classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10/timespan> ;
    aaao:ZP11_has_classificatory_subject <https://resource.gta.arch.ethz.ch/digitalobject/286326> ;
    aaao:ZP122_has_ascribed_dimension <classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10/confidence> ;
    aaao:ZP12_ascribes_classification classification_type:machine-produced-document ;
    aaao:ZP42i_was_intentionally_initiated_by <digitalreading/prediction> .

<classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10/timespan> a crm:E52_Time-Span ;
    crm:P82a_begin_of_the_begin "2026-02-13T10:47:26+01:00"^^xsd:dateTime ;
    crm:P82b_end_of_the_end "2026-03-24T10:14:33+01:00"^^xsd:dateTime .

<classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10/confidence> a crm:E54_Dimension ;
    crm:P90_has_value 9.973e-01 .

<https://resource.gta.arch.ethz.ch/digitalobject/286326> a crmdig:D1_Digital_Object .

classification_type:machine-produced-document a crm:E55_Type ;
    rdfs:label "machine-produced document" .
```

Note how `model` and `input` both became `crmdig:L10_had_input`, and how `classified_as` became `crm:P2_has_type` on the step but `aaao:ZP12_ascribes_classification` on the status.

---

## Checklist

- [ ] The base IRI is the project's configured one; every IRI follows the entity and child-node templates.
- [ ] IRIs are deterministic: slugs for named entities, documented key hashes (or a proven-unique existing hash) for statuses.
- [ ] Contexts are listed in order; every JSON-LD key is defined (no silently dropped terms).
- [ ] Non-ZE4 statuses don't use `has_target`.
- [ ] No `file://` IRIs; targets use authoritative Digital Object URIs.
- [ ] The format(s) delivered are the ones the user asked for.
- [ ] The triple count matches across JSON-LD, Turtle and RDF/XML, and across the union of the named graphs in TriG.
- [ ] TriG: one named graph per provenance record, default graph empty.
- [ ] Then validate (Phase 4, [`validation.md`](validation.md)).
