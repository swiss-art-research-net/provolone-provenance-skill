---
name: provolone-provenance
description: Create, serialize, and validate PROVOLONE provenance metadata for data processing and enrichment pipelines. PROVOLONE is a CIDOC-CRM / CRMdig / AAAo-based approach (NOT PROV-O) for documenting digital reading pipelines, individual pipeline steps (labelling, model training, prediction, data transformation, data analysis), and the semantics of machine-generated annotations (classifications, similarities, segmentations, geo-references, colour-scheme extractions). Use this skill whenever the user mentions PROVOLONE, provenance for ML or data pipelines, digital reading, CRMdig provenance, annotation provenance, ZE17, ZE14, or wants to document a pipeline run, training step, prediction, transformation, or enrichment in CIDOC-CRM-compatible RDF — even if they don't explicitly say "PROVOLONE".
license: MIT
compatibility: Requires Python 3.10+ and the packages in scripts/requirements.txt (pyshacl, rdflib, pyyaml; network only to install them). Validation runs offline with scripts/validate.py --no-online-ontologies. Compatible with Agent Skills clients including Claude Code, OpenCode, and Cursor.
metadata:
  author: SARI / University of Zurich
  version: "0.3.0"
  project: ARDEAH
---

# PROVOLONE Provenance Metadata

This skill helps document data processing and enrichment pipelines using the **PROVOLONE** approach: a CIDOC-CRM-based way of modelling digital provenance developed by SARI as part of the ORDEA report.

PROVOLONE is **not** PROV-O. It is built on:
- **CIDOC-CRM** — `E*` classes (E13 Attribute Assignment, E54 Dimension, E55 Type, …)
- **CRMdig** — `D7 Digital Machine Event`, `D14 Software`, `D1 Digital Object`, …
- **AAAo** — `ZE17 Digital Reading`, `ZE4 Classificatory Status`, `ZE12 Referential Status`, `ZE14 Similarity Status`, `ZE60 Evental Locative Status`, …

If the user is working in PROV-O, OCDM, or WADM, **stop and confirm** before continuing — those are different modelling approaches and this skill does not apply.

> **After a context reset or summary:** read `provenance/PROGRESS.md` and `provenance/pipeline_provenance_questionnaire.md` in the user's project **first**, not the references. They hold the decisions, the files written and the next action. Open a reference again only for the step you are about to write.

Primary references for the approach itself:
- Modelling rationale: <https://docs.swissartresearch.net/ordea-report/3_sem_modelling/>
- Recipes (JSON-LD examples): <https://docs.swissartresearch.net/ordea-report/4_provolone_recipes/>

---

## When to use this skill

Use when the task involves any of:

- Documenting a full data processing / enrichment pipeline
- Documenting a single pipeline step (labelling, training, prediction, transformation, analysis)
- Modelling the **semantic output** of a step (image classification, similarity, segmentation, geo-referencing, colour-scheme extraction, …)
- Producing JSON-LD or RDF (Turtle/TriG) conforming to PROVOLONE conventions
- Validating existing provenance metadata against PROVOLONE SHACL shapes

Do NOT use when:
- The user is using PROV-O, OCDM, WADM, or RO-Crate alone
- The task is generic CIDOC-CRM modelling unrelated to pipelines
- The task is data cleaning / pipeline execution itself (not its documentation)

---

## Conceptual model — read before generating anything

PROVOLONE organises provenance into **three layers**. Understanding which layer the user's task touches determines which template to apply.

### Layer 1 — Generic entities (the "things")
`Project`, `DigitalObject`, `Software`, `Service`. These are reused across steps and pipelines.

### Layer 2 — Pipeline steps (the "events")
Every step is one of:

- **`crmdig:D7 Digital Machine Event`** — a digital process that produces new or derivative data but makes **no propositional claim** about the input (e.g., format conversion, file download, RDF serialization).
- **`aaao:ZE17 Digital Reading`** — a digital process that **produces propositions** about the content of an input (e.g., classification, similarity computation, segmentation, geo-referencing).

Steps in a pipeline are linked via dependency properties so the chain can be reconstructed.

Data analysis steps are not settled yet: the ORDEA recipe currently uses `aaao:ZE62 Digital Analysis` (the docs' current choice, not confirmed) and the vocabulary has no analysis step type. See [creation.md](references/creation.md#data-analysis-step) and tell the user which class you used.

> **Key decision rule:** if the step's output makes a claim *about* the input (e.g., "this image is a landscape"), it is `ZE17`. If it merely transforms or moves data without claiming anything about its content, it is `D7`.

### Layer 3 — Semantics of predictions (the "propositional statuses")
The propositional output of a `ZE17` step is modelled as an institutional fact:
- `ZE4 Classificatory Status` — class labels assigned to an object
- `ZE12 Referential Status` — what a segment refers to / represents / depicts
- `ZE14 Similarity Status` — similarity between pairs of objects
- `ZE60 Evental Locative Status` — location ascribed to an event (e.g., place of creation)

Confidence scores attach to these statuses via `E54 Dimension` + `E58 Measurement Unit`.

---

## Core workflow

Follow these phases in order. Do not skip ahead.

**Save progress to files, not to the conversation.** Two working files live in the user's project, in `provenance/`:

- `pipeline_provenance_questionnaire.md`: the Phase 1 answers. Create it as soon as the first answers are in (template in `references/capture-intent.md`).
- `PROGRESS.md`: short (about 40 lines at most): decisions made, files written, each step's state (`pending` / `written` / `validated`), and the **next action**. Template at the end of `references/capture-intent.md`. Update it after every step, before starting the next.

### Phase 1 — Capture intent
Open **`references/capture-intent.md`** and work through the pipeline provenance questionnaire.

0. **Check the validator now:** run `python scripts/validate.py --help`. If it prints an install command (missing `pyshacl` or `rdflib`), run it and repeat, so that missing dependencies show up before Phase 4, not hours into the work.
1. **Look first** for a filled questionnaire in the user's project (e.g. `provenance/pipeline_provenance_questionnaire.md`). If present, extract answers — do not re-ask what is already documented.
2. **If none exists**, use the template in `capture-intent.md` to infer from the repo what you can (project context, step list, inputs/outputs, software, an existing base IRI) before asking anything.
3. **Ask everything in one message** (see [Ask everything at once](references/capture-intent.md#ask-everything-at-once)): scope including sample or full output, output formats, the user's own vocabularies per slot (step types, task types, score types, class labels, service types), base IRI (offer the one found in the project), actors and roles, and score typing only if scores will be modelled. Do not ask in rounds. Write the answers to the questionnaire file immediately. Never print secrets from `.env` or similar files.
4. **Map each step** to a PROVOLONE type and event class (`D7` vs `ZE17`) before proceeding.
5. **Find timestamp evidence and online URLs** for each step and resource using `references/timestamps-and-urls.md` (most direct source first; file mtimes only as a last resort).
6. Confirm the [Phase 1 checklist](references/capture-intent.md#phase-1-checklist) is complete. **Phase 1 is complete only when `provenance/pipeline_provenance_questionnaire.md` exists on disk** with the answers, and `provenance/PROGRESS.md` is created. Do not start Phase 2 without both: showing the questionnaire in the chat is not enough.

A filled example is in **`examples/grp-image-classification-questionnaire.md`**.

### Phase 2 — Create the metadata
Open **`references/creation.md`**, check its [coverage table](references/creation.md#coverage), and use the template(s) matching the step type and (if applicable) the propositional status. Each template lists required and optional fields with their CIDOC-CRM / CRMdig / AAAo mappings and links to a validated JSON-LD example in **`examples/recipes/`**. Model time-spans and URL identifiers as in **`references/timestamps-and-urls.md`**.

**Write and validate one step at a time.** Write the output file in the user's project as JSON-LD (convert to other formats in Phase 3). For the entities and steps you can write a short YAML file instead and build the JSON-LD with `python scripts/build_provenance.py` (see the YAML section of `references/output.md`); it reports every missing field at once, covers task types, and gives byte-identical output. Add the entities and the first step, then run `python scripts/validate.py --no-online-ontologies <file>`, fix what it reports, and set the step to `validated` in `provenance/PROGRESS.md` before you start the next step. When you write step N, also add `has_dependency` from step N−1 to it, so no link points at a node that is not in the file yet. Do not draft all steps first and validate at the end, and never keep drafts only in the conversation: the file on disk is the deliverable.

### Phase 3 — Serialize / output
Open **`references/output.md`** for:
- Output formats (JSON-LD default, Turtle for review, TriG for triple stores, RDF/XML for delivery; the user chooses) and round-trip checks
- JSON-LD contexts and their pitfalls (type-scoped ZE4 context, silently dropped undefined terms)
- URI templates per entity type and child node, and rules for minting deterministic IDs
- Building JSON-LD, Turtle or TriG from a short YAML file with `scripts/build_provenance.py`
- The template-plus-generator pattern for large outputs

### Phase 4 — Validate
Open **`references/validation.md`** for SHACL shapes and conformance checks. Shapes live in **`shapes/`** (18 `*.shacl.ttl` files downloaded from Pletka). Run **`scripts/validate.py`** on the whole serialised file (each step was already validated in Phase 2) and report violations clearly, proposing fixes that stay within the chosen template.

---

## Decision tree — which reference to consult first

| User's task                                          | Read first                                       |
| ---                                                  | ---                                              |
| Start documenting a pipeline / capture requirements  | `references/capture-intent.md`                   |
| Pick a step type, task, score type, or class label   | `references/vocabulary.md` (or the user's vocabulary table) |
| Document a manual annotation / labelling step        | `references/creation.md#labelling-step`          |
| Document a model-training step                       | `references/creation.md#model-training-step`     |
| Document a prediction / inference step               | `references/creation.md#prediction-step`         |
| Document a format conversion or other transformation | `references/creation.md#data-transformation-step` |
| Document a data analysis step                        | `references/creation.md#data-analysis-step`      |
| Model an image classification result                 | `references/creation.md#image-classification`    |
| Model an image similarity result                     | `references/creation.md#image-similarity`        |
| Model an image segmentation result                   | `references/creation.md#image-segmentation`      |
| Model a geo-referencing result (no recipe yet)       | `references/creation.md#image-geo-referencing`   |
| Model a colour-scheme extraction result (no recipe yet) | `references/creation.md#colour-scheme-extraction` |
| Date a step or assertion / derive timestamps         | `references/timestamps-and-urls.md#timestamps`   |
| Link resources online / replace local or `file://` paths | `references/timestamps-and-urls.md#online-urls-instead-of-local-files` |
| Serialize / pick output format (JSON-LD, Turtle, TriG, RDF/XML) | `references/output.md` |
| Validate / interpret SHACL report                    | `references/validation.md`                       |
| Pipeline, step, or output kind not in the table above | [Undocumented pipelines and steps](#undocumented-pipelines-and-steps) below |

If the task spans multiple step types (e.g., a full pipeline), read the relevant step sections **and** the linking-between-steps section in `references/creation.md`.

---

## Undocumented pipelines and steps

The [coverage table](references/creation.md#coverage) in `references/creation.md` lists what has a template. For anything it does not list or marks as having no recipe (geo-referencing and colour-scheme extraction today, and e.g. OCR, named-entity recognition, a new kind of output), do not force it into the closest recipe. Model what the skill can support and be explicit about what it leaves out:

1. **Tell the user** that the pipeline or step is not covered by the reference examples, before generating anything.
2. **Missing concepts:** if the step type, task type, score type, class label or service type is not in `references/vocabulary.md`, tell the user and ask for IRIs from their own controlled vocabulary (capture-intent section 3). Never mint one.
3. **Model the step itself:** choose `D7` or `ZE17` with the key decision rule above and `classified_as` the best-fitting step type the user confirms, plus a second `classified_as` with the task concept when the vocabulary has one. Running a pretrained model is `provoc:Prediction` / `ZE17`, even without a documented training step. Then fill in what does not depend on the kind of output: `Project`, inputs and outputs (`DigitalObject`), `Software` / `Service`, agents, `timespan`, URLs and step links, using the same templates as for documented steps.
4. **Leave out new semantic modelling:** do not invent a `ZE4` / `ZE12` / `ZE14` / `ZE60`-style status, nor reuse one for a proposition it was not designed for. Describe the output in the step's description and as an output `DigitalObject` instead.
5. **Say the coverage is partial** (Phase 1 checklist item, sample sentence in `capture-intent.md`): state in the reply (and in the step's description if the user agrees) that the provenance graph describes the process but not the meaning of its output. Validation (Phase 4) will not check the omitted parts.

**Example: named entity recognition (NER).**

- *Exists:* the step model (a `provoc:Prediction` step, `ZE17`, with inputs, outputs, software and time-span), the task concept `provoc:NamedEntityRecognition` (second `classified_as`; also `provoc:EntityReconciliation`, `provoc:EntityLinking`) and tag concepts such as the Ekistics NER tagset (`LOC`, `MISC`, `ORG`, `PER`).
- *Does not exist:* a template, a shape and a status class for the extracted entities. Do not model them as `ZE4` classifications; list them in an output `DigitalObject`.
- Do not waver between Labelling and Prediction: running a pretrained model is a Prediction step; Labelling is manual annotation.

---

## Conventions

- **URI namespace (entities):** a per-project base IRI bound to a prefix in the local JSON-LD context (GRP: `https://resource.swissartresearch.net/sari-image-classification/`). Ask if undecided; use `https://examples.swissartresearch.net/` for drafts. Paths follow `references/output.md#uris` (`{base}digitalreading/{slug}`, child nodes `<parent>/{role}`).
- **URI namespace (vocabulary):** `provoc:` = `https://vocabulary.swissartresearch.net/provolone/` (SARI PROVOLONE vocabulary; all concepts are listed in `references/vocabulary.md`)
- **Concept IRIs:** for each slot, use (1) the user's vocabulary if it covers that slot, else (2) the SARI vocabulary, else (3) ask the user. Never invent concept IRIs.
- **JSON-LD contexts:** `https://linked.art/ns/v1/linked-art.json` + `https://docs.swissartresearch.net/ordea-report/provolone-context.jsonld` + a project-local context for prefixes
- **Timestamps:** every step and every assertion gets a `timespan` (`P4_has_time-span` → `E52 Time-Span`, id `<parent-id>/timespan`) carrying `begin_of_the_begin` / `end_of_the_end` as full `xsd:dateTime` with timezone offset — never on the step itself. Use outer bounds when uncertain. See `references/timestamps-and-urls.md`.
- **URLs:** resources get a URL `Identifier` (id `<node-id>/url`) alongside their relative local path, preferring PIDs and commit-pinned permalinks; `has_target` uses the authoritative Digital Object URI. No `file://` IRIs.
- **Confidence scores:** numeric, modelled as `E54 Dimension` (never as strings)
- **Step linking:** `has_dependency` (`crm:P20_had_specific_purpose`) goes from a step to the **subsequent** step, which must be described in the graph with its `type`. `part_of` links a step to its project. See `references/creation.md#linking-between-steps`.
- **Default output format:** JSON-LD; Turtle for review; RDF/XML generated for delivery when required. TriG (one named graph per provenance record) when the user wants to load into a triple store. Ask which formats they want; don't assume.

---

## Anti-patterns

- ❌ Mixing PROV-O classes (`prov:Entity`, `prov:Activity`, `prov:Agent`) into PROVOLONE output. Use the CIDOC-CRM/CRMdig/AAAo equivalents.
- ❌ Encoding confidence scores as strings (WADM-style). Use `E54 Dimension` with a numeric value.
- ❌ Using `D7 Digital Machine Event` for a step that produces propositions about its input — that's a `ZE17 Digital Reading`.
- ❌ Skipping the propositional-status layer and attaching predictions directly to the digital object. Predictions are reified as `ZE4` / `ZE12` / `ZE14` / `ZE60` instances.
- ❌ Putting `begin_of_the_begin` / `end_of_the_end` directly on a step (as in the ORDEA JSON examples). Wrap them in a `timespan` node.
- ❌ Inventing timestamp precision, omitting the timezone offset, or trusting file mtimes that were reset by a copy or clone.
- ❌ `file://` IRIs anywhere in the output, or branch links (`/blob/main/…`) where a commit-pinned permalink or PID exists.
- ❌ Generating IRIs ad hoc when the project has URI templates — always check `references/output.md` first.
- ❌ Inventing concept IRIs, e.g. deriving a `ModelTraining` concept from a step name when the vocabulary has `Training`. Use only IRIs from `references/vocabulary.md` or the user's vocabulary tables; taxonomy terms use opaque identifiers and cannot be inferred from labels.
- ❌ Validating against shapes the user hasn't asked about, or treating SHACL clean-conformance as proof of correctness (see note in `references/validation.md` on partial coverage).

---

## References (bundled with this skill)

- **`references/capture-intent.md`** — Pipeline provenance questionnaire for Phase 1: project context, vocabularies, step inventory, per-step inputs/outputs/software/actors, prediction scope, and mapping to PROVOLONE step types and event classes.

- **`references/vocabulary.md`** — Every concept in the SARI PROVOLONE vocabulary (step types, tasks, score types, services, taxonomies) with its IRI and where it is used. Generated from the SPARQL endpoint by `scripts/fetch_vocabulary.py`; do not edit by hand.

- **`references/creation.md`** — Coverage table, decision tree and field-level tables (required fields from the shapes) for the documented PROVOLONE models: generic entities (Project, DigitalObject, Software, Service), pipeline steps (Labelling, Model Training, Prediction, Data Transformation, Data Analysis), and propositional statuses (classification, similarity, segmentation). Also lists the known deviations between the shapes and the recipes, and how to link steps into pipelines. The JSON-LD lives in `examples/recipes/`.

- **`references/timestamps-and-urls.md`** — Modelling time-spans for steps and assertions, ranking timestamp evidence (logs → embedded metadata → elapsed time → platform → git → mtimes), outer bounds and timezones; adding URL identifiers, choosing stable URLs, resolving `has_target` to Digital Object URIs, and a checklist.

- **`references/output.md`** — Output formats (JSON-LD, Turtle, TriG, RDF/XML), JSON-LD contexts and their pitfalls, URI templates per entity type and child node, ID-minting rules, the template-plus-generator pattern for large outputs, and a worked JSON-LD/Turtle example.

- **`references/validation.md`** — SHACL shapes for PROVOLONE models, target-class conventions, common conformance issues and their fixes, and guidance on partial-coverage validation (PROVOLONE shapes may not cover every field — use complementary SPARQL checks for completeness).

- **`shapes/`** — SHACL shapes: 18 `*.shacl.ttl` files (entities, pipeline steps, enrichments) downloaded from Pletka. Do not edit by hand.

- **`examples/recipes/`** — Validated JSON-LD examples copied from the ORDEA recipes, with `manifest.json` (expected validation result per example). Never edit by hand; they are synced from the docs repository (see the README, *Maintaining the skill*).

- **`scripts/validate.py`** — Validates JSON-LD / Turtle / TriG against all `shapes/*.ttl` files. See `scripts/requirements.txt`.

- **`scripts/build_provenance.py`** — Builds the project, actors, software, digital objects, services and steps (including task types) from a short YAML file into JSON-LD, Turtle or TriG. Reports every error at once, never mints concept IRIs, deterministic output. Template: `examples/build/pipeline.yml`.

- **`scripts/fetch_vocabulary.py`** — Builds a vocabulary lookup table from a SPARQL endpoint, SKOS file, or CSV. Use it to create tables for the user's own vocabularies (written to their project, not this folder).

- **`examples/grp-image-classification-questionnaire.md`** — Filled pipeline provenance questionnaire (GRP image classification); reference for Phase 1.
