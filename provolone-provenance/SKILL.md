---
name: provolone-provenance
description: Create, serialize, and validate PROVOLONE provenance metadata for data processing and enrichment pipelines. PROVOLONE is a CIDOC-CRM / CRMdig / AAAo-based approach (NOT PROV-O) for documenting digital reading pipelines, individual pipeline steps (labelling, model training, prediction, data transformation, data analysis), and the semantics of machine-generated annotations (classifications, similarities, segmentations, geo-references, colour-scheme extractions). Use this skill whenever the user mentions PROVOLONE, provenance for ML or data pipelines, digital reading, CRMdig provenance, annotation provenance, ZE17, ZE14, or wants to document a pipeline run, training step, prediction, transformation, or enrichment in CIDOC-CRM-compatible RDF — even if they don't explicitly say "PROVOLONE".
license: MIT
compatibility: Requires Python 3.10+ and the packages in scripts/requirements.txt (pyshacl, rdflib, pyyaml; network only to install them). Validation runs offline with scripts/validate.py --no-online-ontologies. Compatible with Agent Skills clients including Claude Code, OpenCode, and Cursor.
metadata:
  author: SARI / University of Zurich
  version: "0.4.0"
  project: ARDEAH
---

# PROVOLONE Provenance Metadata

Documents data processing and enrichment pipelines with **PROVOLONE**, a CIDOC-CRM-based way of modelling digital provenance developed by SARI (ORDEA report). It is **not** PROV-O: it uses CIDOC-CRM (`E*`), CRMdig (`D1`, `D7`, `D14`) and AAAo (`ZE17` Digital Reading, `ZE4` / `ZE12` / `ZE14` / `ZE60` statuses). If the user works in PROV-O, OCDM, WADM or RO-Crate alone, or the task is generic CIDOC-CRM modelling or pipeline execution rather than its documentation, **stop and confirm**: this skill does not apply.

> **After a context reset or summary:** read `provenance/PROGRESS.md` and `provenance/pipeline_provenance_questionnaire.md` in the user's project **first**, not the references. They hold the decisions, the files written and the next action. Open a reference again only for the step you are about to write.

Approach and recipes: <https://docs.swissartresearch.net/ordea-report/3_sem_modelling/>, <https://docs.swissartresearch.net/ordea-report/4_provolone_recipes/>.

## Conceptual model

Three layers; which one the task touches decides the file to open.

1. **Generic entities:** `Project`, `DigitalObject`, `Software`, `Service`.
2. **Pipeline steps (events):** `crmdig:D7 Digital Machine Event` (produces or converts data, **no claim** about the input: format conversion, download, serialisation) or `aaao:ZE17 Digital Reading` (**produces propositions** about the input: classification, similarity, segmentation, geo-referencing). Steps are chained with `has_dependency`. Data analysis steps are unsettled (`aaao:ZE62`, not confirmed; [steps/data-analysis.md](references/steps/data-analysis.md)).
3. **Propositional statuses** of a `ZE17` step, with confidence scores as `E54 Dimension` + `E58` unit: `ZE4` classification, `ZE12` reference (segment refers to…), `ZE14` similarity, `ZE60` location.

> **Key decision rule:** if the step's output makes a claim *about* the input ("this image is a landscape") it is `ZE17`; if it only transforms or moves data it is `D7`.

## Core workflow

Follow the phases in order. **Save progress to files, not to the conversation**, in `provenance/` of the user's project:

- `pipeline_provenance_questionnaire.md`: the Phase 1 answers (template in `references/capture-intent.md`). Create it as soon as the first answers are in.
- `PROGRESS.md`: at most about 40 lines: decisions, files written, each step's state (`pending` / `written` / `validated`), and the **next action** (template at the end of `references/capture-intent.md`). Update it after every step.

### Phase 1 — Capture intent
Open **`references/capture-intent.md`**.

0. Run `python scripts/validate.py --help`. If it prints an install command (missing `pyshacl` or `rdflib`), run it, so that missing dependencies show up now and not in Phase 4.
1. **Look first** for a filled questionnaire in the project; do not re-ask what is documented.
2. **If none exists**, infer what you can from the repo (context, steps, inputs/outputs, software, an existing base IRI) before asking.
3. **Ask everything in one message** ([Ask everything at once](references/capture-intent.md#ask-everything-at-once)); write the answers to the questionnaire file immediately. Never print secrets from `.env` or similar files.
4. **Map each step** to a step type and event class (`D7` vs `ZE17`).
5. **Find timestamp evidence and online URLs** ([`references/timestamps-and-urls.md`](references/timestamps-and-urls.md)).
6. Phase 1 is complete only when the [checklist](references/capture-intent.md#phase-1-checklist) is done, `provenance/pipeline_provenance_questionnaire.md` exists on disk and `provenance/PROGRESS.md` is created. Showing the questionnaire in the chat is not enough. A filled example: `examples/grp-image-classification-questionnaire.md`.

### Phase 2 — Create the metadata
Open **only the file for the step or status you are writing** (table below): it has the field table with required fields (★ = required by the shapes), the example to copy and the id and date rules it needs. **Do not read `shapes/`**; the tables are sufficient.

**Write and validate one step at a time.** Write the output in the user's project as JSON-LD, or write a short YAML file and build it with `python scripts/build_provenance.py` ([`references/output.md`](references/output.md#building-the-record-from-yaml); lists every error at once, covers task types, deterministic). Add the entities and the first step, run `python scripts/validate.py --no-online-ontologies <file>`, fix what it reports, and set the step to `validated` in `PROGRESS.md` before the next step. When you write step N, add `has_dependency` from step N−1 to it. Never keep drafts only in the conversation: the file on disk is the deliverable.

### Phase 3 — Serialize
[`references/output.md`](references/output.md): formats (JSON-LD default, Turtle for review, TriG for triple stores, RDF/XML for delivery; the user chooses), contexts and their pitfalls, the YAML builder, large outputs.

### Phase 4 — Validate
[`references/validation.md`](references/validation.md): run `scripts/validate.py` on the whole file and report violations clearly, proposing fixes that stay within the template. A clean report is not proof of correctness (partial shape coverage).

## Which file to open

| User's task | Open (one file) |
| --- | --- |
| Start documenting / capture requirements | `references/capture-intent.md` |
| Pick a step type, task, score type, class label | `references/vocabulary.md` (or the user's vocabulary table) |
| Project, digital object, software, service, person, group, place | `references/entities.md` |
| Manual annotation / labelling step | `references/steps/labelling.md` |
| Model-training step | `references/steps/model-training.md` |
| Prediction / inference step (also a pretrained model) | `references/steps/prediction.md` |
| Format conversion or other transformation | `references/steps/data-transformation.md` |
| Data analysis step | `references/steps/data-analysis.md` |
| A step with no recipe (OCR, NER, new kind) | `references/steps/generic.md`, after the section below |
| Image classification result (`ZE4`) | `references/statuses/classification.md` |
| Image similarity result (`ZE14`) | `references/statuses/similarity.md` |
| Image segmentation result (`ZE12`) | `references/statuses/segmentation.md` |
| Geo-referencing, colour-scheme extraction (no recipe) | `references/statuses/not-covered.md` |
| What is covered; which file for what | `references/coverage.md` |
| IRIs, child nodes, dates, step links (full rules) | `references/common.md` |
| Date a step, link resources online | `references/timestamps-and-urls.md` |
| Mint a status id (hash), write a generator | `references/status-ids.md` |
| Surprising validation result | `references/known-deviations.md` |
| Serialize, formats, YAML builder, large outputs | `references/output.md` |
| See a whole example (JSON-LD and Turtle) | `references/worked-example.md` |
| Validate / interpret a SHACL report | `references/validation.md` |

A full pipeline needs one file per step type and status it contains; each is self-contained. Documenting one prediction step takes this file plus `references/steps/prediction.md`.

## Undocumented pipelines and steps

[`references/coverage.md`](references/coverage.md) lists what has a template. For anything it does not list or marks as no recipe (geo-referencing and colour-scheme extraction today, and e.g. OCR, named-entity recognition, a new kind of output), do not force it into the closest recipe. Model what the skill supports and be explicit about what it leaves out:

1. **Tell the user** that the step is not covered by the reference examples, before generating anything.
2. **Missing concepts:** if the step type, task type, score type, class label or service type is not in `references/vocabulary.md`, ask for IRIs from the user's own vocabulary. Never mint one.
3. **Model the step itself:** choose `D7` or `ZE17` with the key decision rule, `classified_as` the best-fitting step type the user confirms, plus a second `classified_as` with the task concept when the vocabulary has one. Running a pretrained model is `provoc:Prediction` / `ZE17`, even without a documented training step. Fill in the rest with the generic step and entity files.
4. **Leave out new semantic modelling:** do not invent a `ZE4` / `ZE12` / `ZE14` / `ZE60`-style status, nor reuse one for a proposition it was not designed for. Describe the output in the step's description and as an output `DigitalObject`.
5. **Say the coverage is partial** (Phase 1 checklist item, sample sentence in `capture-intent.md`): the graph describes the process, not the meaning of its output. Validation will not check the omitted parts.

**Example, named entity recognition (NER).** *Exists:* the step model (a `provoc:Prediction` step, `ZE17`, with inputs, outputs, software and time-span), the task concept `provoc:NamedEntityRecognition` (second `classified_as`; also `provoc:EntityReconciliation`, `provoc:EntityLinking`) and tag concepts such as the Ekistics NER tagset (`LOC`, `MISC`, `ORG`, `PER`). *Does not exist:* a template, a shape and a status class for the extracted entities. Do not model them as `ZE4`; list them in an output `DigitalObject`. Do not waver between Labelling and Prediction: running a pretrained model is Prediction, Labelling is manual annotation.

## Conventions

- **Concept IRIs:** use (1) the user's vocabulary for that slot, else (2) the SARI vocabulary (`provoc:` = `https://vocabulary.swissartresearch.net/provolone/`, all concepts in `references/vocabulary.md`), else (3) ask. Never invent concept IRIs. A concept is a typed `Type` node.
- **JSON-LD contexts:** `https://linked.art/ns/v1/linked-art.json`, `https://docs.swissartresearch.net/ordea-report/provolone-context.jsonld`, then a project-local context for prefixes ([`output.md`](references/output.md#json-ld-contexts)).
- **IRIs, child nodes, dates, URLs, step links:** [`common.md`](references/common.md) and [`timestamps-and-urls.md`](references/timestamps-and-urls.md) are the only sources. Every step and status gets a `timespan` with begin and end (full `xsd:dateTime` with offset), and URLs are never `file://`.
- **Confidence scores:** numeric `E54 Dimension`, never strings.
- **Output format:** ask which formats the user wants; do not assume.

## Anti-patterns

- ❌ PROV-O classes (`prov:Entity`, `prov:Activity`, `prov:Agent`) in PROVOLONE output.
- ❌ Confidence scores as strings (WADM-style).
- ❌ `D7` for a step that produces propositions about its input (that is `ZE17`).
- ❌ Attaching predictions directly to the digital object instead of reifying them as `ZE4` / `ZE12` / `ZE14` / `ZE60` statuses.
- ❌ `begin_of_the_begin` / `end_of_the_end` directly on a step (as in the ORDEA JSON examples); wrap them in a `timespan` node.
- ❌ Invented timestamp precision, a missing timezone offset, or file mtimes reset by a copy or clone.
- ❌ `file://` IRIs, or branch links (`/blob/main/…`) where a commit-pinned permalink or PID exists.
- ❌ Ad hoc IRIs when templates exist ([`common.md`](references/common.md)).
- ❌ Invented concept IRIs (e.g. a `ModelTraining` concept when the vocabulary has `Training`); taxonomy terms use opaque identifiers.
- ❌ A bare string for a concept (`"classified_as": "provoc:Prediction"`); it must be a typed `Type` node.
- ❌ Treating SHACL conformance as proof of correctness, or validating against shapes the user did not ask about.

## Bundled with this skill

- **`references/`**: the files in the table above. `vocabulary.md` is generated by `scripts/fetch_vocabulary.py`; do not edit it by hand.
- **`shapes/`**: 18 `*.shacl.ttl` files from Pletka. Do not edit, and do not read them (see Phase 2).
- **`examples/recipes/`**: validated JSON-LD copied from the ORDEA recipes, with `manifest.json` (expected result per example). Never edit by hand; synced from the docs repository (README, *Maintaining the skill*). `examples/build/pipeline.yml`: input of the YAML builder. `examples/grp-image-classification-questionnaire.md`: a filled Phase 1 questionnaire.
- **`scripts/validate.py`**: validates JSON-LD / Turtle / TriG against `shapes/` (offline with `--no-online-ontologies`). **`scripts/build_provenance.py`**: builds JSON-LD, Turtle or TriG for the entities and steps from YAML. **`scripts/fetch_vocabulary.py`**: builds vocabulary lookup tables from a SPARQL endpoint, SKOS file or CSV (also for the user's vocabularies, written to their project). Dependencies: `scripts/requirements.txt`.
