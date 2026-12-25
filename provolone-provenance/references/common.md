# IRIs, child nodes, dates and links

The one place for the rules that every entity, step and status file uses. Read it for the details; each step and status file already carries the short version it needs.

## Base IRI and slugs

The base IRI is a **per-project setting**, bound to the entity prefix (`ex:` in the examples) in the project-local JSON-LD context. It is in the questionnaire (section 2, *IRIs*). If the project has none, ask; do not invent a domain. For drafts use `https://examples.swissartresearch.net/`. GRP uses `https://resource.swissartresearch.net/sari-image-classification/`.

IRIs are **deterministic**: regenerating from the same inputs gives the same IRIs. No random UUIDs, no row numbers.

**Named entities** (projects, steps, software, digital objects, actors, local types) get a **slug**: lowercase ASCII, hyphen-separated, derived from the name (`model-training`, `yolo11n-cls-grp`). Leave dates out unless they are part of the identity. A re-run of a step is a separate event and needs its own slug (`prediction-2026-03`), otherwise its statuses collide with the first run's. **Statuses** get a hash: see [`status-ids.md`](status-ids.md).

## Entity templates

`{base}{segment}/{id}`; the segment is the class name, lowercased, without spaces.

| Entity | Class | Template | GRP example |
| --- | --- | --- | --- |
| Project | `PE35` | `{base}project/{slug}` | `ex:project/sari-image-classification` |
| Digital reading step | `ZE17` | `{base}digitalreading/{step-slug}` | `ex:digitalreading/prediction` |
| Digital machine event step | `D7` | `{base}digitalmachineevent/{step-slug}` | none |
| Digital analysis step | `ZE62` (unconfirmed, see [`steps/data-analysis.md`](steps/data-analysis.md)) | `{base}digitalanalysis/{step-slug}` (by the rule above) | none |
| Software (code) | `D14` | `{base}software/{slug}` | `ex:software/run-dataset-classification-script` |
| Digital object | `D1` | `{base}digitalobject/[{kind}/]{slug}` | `ex:digitalobject/model/yolo11n-cls-grp` |
| Service | `PE1` | `{base}service/{slug}` (proposed; no recipe fixes it) | none |
| Classificatory status | `ZE4` | `{base}classificatorystatus/{hash}` | `ex:classificatorystatus/0000b571…` |
| Referential status | `ZE12` | `{base}referentialstatus/{hash}` | none |
| Similarity status | `ZE14` | `{base}similaritystatus/{hash}` | none |
| Evental locative status | `ZE60` | `{base}eventlocativestatus/{hash}` | none |
| Named graph (TriG only) | none | `{base}graph/{slug}` | `ex:graph/prediction` |
| Actor | `E39` | `{base}actor/{slug}` | `ex:actor/matteo-romanello` |
| Type (project-local) | `E55` | `{base}type/{slug}` | `ex:type/project-lead-operator` |

- The optional `{kind}` groups digital objects (`dataset/`, `model/`). Models typed as `DigitalObject` go under `digitalobject/model/`, not `software/`.
- Prefer external vocabularies for types (Getty AAT, Wikidata) or a dedicated taxonomy namespace (GRP: `classification_type:`) over `{base}type/`.
- Assertion targets (`has_target`) keep the authoritative external URI of the digital object; never mint a local IRI for them ([`timestamps-and-urls.md`](timestamps-and-urls.md#online-urls-instead-of-local-files)).

## Child nodes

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

If a parent needs several children with the same role, use a more specific role name (`/doi` next to `/url`). These role names replace the ORDEA recipes' numbered `/appellation/{n}` and `/linguisticobject/{n}` segments.

Classify URL identifiers with `https://vocab.getty.edu/aat/300404630` (the form the validated recipes use), as a typed node `{"id", "type": "Type", "_label": "URL"}`. A concept (class, step type, task, AAT) is always such a typed node: a bare string `"classified_as": "provoc:Prediction"` fails with "Value does not have class crm:E55_Type".

## Embedded nodes

A Digital Object, Software, Service, Project or producing step that appears inside another node is validated as that entity, and it needs its `type` in the data. A bare `{"id": …}` reference fails `sh:class`. Describe every referenced node in the same graph. Where a table marks a field with ★, the shape requires it; Name and description are worth providing everywhere even when the shape does not require them.

## Dates

A step or status carries its dates in a `timespan` node (`crm:P4_has_time-span`, id `<parent-id>/timespan`, type `TimeSpan`) with `begin_of_the_begin` and `end_of_the_end` as full `xsd:dateTime` with a timezone offset. Never put them on the step itself. Use outer bounds when uncertain.

**Shape rule and skill convention differ.** The step shapes (PROM.2 to PROM.6) do not require a time-span: they only allow at most one (`sh:maxCount 1`), and begin and end inside it are optional. The classification shape (PROM.10) is the same. Only the similarity shape (PROM.11) requires both begin and end once a time-span is present. This skill's convention is stricter: every step and every status gets a time-span with begin and end. Validation does not enforce it, so a clean report does not mean the dates are there; check with the SPARQL query in [`validation.md`](validation.md#complementary-sparql-checks). Where the dates come from, how to rank evidence and what to do when sources disagree: [`timestamps-and-urls.md`](timestamps-and-urls.md).

## Linking between steps

`has_dependency` (`crm:P20_had_specific_purpose`, PROF.3) goes from a step to the **subsequent** step, which must be described in the graph with its `type` (the shape requires `E7_Activity`). `part_of` (`crm:P9i_forms_part_of`) links a step to its project. Chain the steps of a pipeline in execution order and give every step the same project. When you write step N, add `has_dependency` from step N−1 to it.
