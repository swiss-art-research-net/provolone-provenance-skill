# Phase 1 — Capture intent

Use this questionnaire before generating any PROVOLONE metadata. It collects the facts needed for Phases 2–4.

## How to use

1. **Check for an existing filled questionnaire** in the user's project (e.g. `provenance/pipeline_provenance_questionnaire.md`). If one exists, read it first and extract answers — do not re-ask questions already answered.
2. **If no questionnaire exists**, first infer what you can from the project: repo files, notebooks, code, configuration and git history. Fill the matching questionnaire sections from that. Include a [base IRI search](#find-an-existing-base-iri) before you ask anything.
3. **Ask everything at once.** Collect every open decision into a single message, as described in [Ask everything at once](#ask-everything-at-once). Do not ask in several rounds, and do not start Phase 2 while a decision is open.
4. **Write the answers to the questionnaire file immediately** (`provenance/pipeline_provenance_questionnaire.md` in the user's project), then continue. An answer that exists only in the conversation is lost on the next context reset. **Phase 1 is complete only when this file exists on disk**; also create `provenance/PROGRESS.md` ([template](#progress-file-template)).
5. **Map each step** to a PROVOLONE step type and event class (`D7` vs `ZE17`) using the table in [Step type mapping](#step-type-mapping).
6. **Carry forward** the checklist at the end into Phase 2 ([`coverage.md`](coverage.md)).

## Ask everything at once

Questions that arrive one at a time over hours waste the user's time, and answers that come late change decisions already made. Before the first question, do the inspection from step 2 above and the base IRI search below. Then send **one message** with every decision that is still open, each with the default you propose, so that the user can answer "defaults". Ask only what the project cannot answer.

| Decision | What to ask | Where recorded |
| --- | --- | --- |
| Scope | Full pipeline, a subset of steps, or predictions only? **Sample or full output** (e.g. the first N predictions, one example per step type, or everything)? | section 2 |
| Output formats | JSON-LD (default), Turtle, TriG, RDF/XML? | section 2 |
| Vocabularies | Own vocabularies, taxonomies or tagsets, and which slots they cover (step types, task types, class labels, service types)? Otherwise "SARI for all slots". | section 3 |
| Base IRI | The base IRI and prefix for entity IRIs: the one found in the project (offer it), the example namespace for drafts, or a new one? | section 2 |
| Actors and roles | Which people or institutions took part, in which role? | section 4 |
| Score typing | **Only if scores will be modelled:** which concept types the score `Dimension` (the SARI score concept, another vocabulary, or untyped)? See [`known-deviations.md`](known-deviations.md#score-type). | section 3 |

Add anything else that the inspection could not settle and that blocks a later step (for example a missing timestamp source). If a new decision turns up later, note it in the questionnaire under "Open questions" and ask it together with the next one; do not interrupt for single questions.

### Find an existing base IRI

Before asking for a base IRI, look for the namespace the pipeline already uses: `@base` / `@prefix` / `PREFIX` lines in existing RDF or JSON-LD, a `@context` in the repo, and settings or constants in code and configuration named like `base_uri`, `base_iri`, `namespace`, `NS` or `RESOURCE_URI`. Offer what you find as an option, with the file it came from.

Never print secrets. Do not read or quote `.env`, credential or key files line by line: search for a specific name-like key, and quote only a value that is an IRI. Do not echo tokens, passwords or API keys, in the chat or in the questionnaire.

**Worked example (filled):** [`examples/grp-image-classification-questionnaire.md`](../examples/grp-image-classification-questionnaire.md)

---

## 1) Document metadata

- **Title** — What is the title of this pipeline documentation?
- **Completion time** — From which file(s) can the completion time of this questionnaire be derived? (git history, export timestamps, …)
- **Storage path** — Which repository/path stores this document?
- **Open questions** — Decisions that are not answered yet. Ask them together with the next question, never one by one.

## 2) Scope and intent

- **One-sentence purpose** — What is the pipeline expected to do?
- **Coverage** — Full pipeline or a subset of steps? Which steps?
- **Sample or full output** — Whole pipeline record, or a sample (first N predictions, one example per step type)?
- **Output format** — JSON-LD (default), Turtle, TriG (named graphs, for loading into a triple store), RDF/XML? The user's choice; ask, don't assume. See [`output.md`](output.md#formats).
- **Validation** — Should the result be validated against SHACL shapes?
- **IRIs** — Are entity IRIs already minted, or do they need to be generated? What is the base IRI and prefix (offer one found in the project)?

---

## 3) Vocabularies

Decides where concept IRIs come from for each **slot**: step types, task types, score types, class labels, and service types. The default for every slot is the SARI PROVOLONE vocabulary, listed in [`vocabulary.md`](vocabulary.md).

- Do you have your own **vocabularies, taxonomies, or tagsets** to use? If not, record "SARI for all slots" and skip the rest of this section.
- For each vocabulary: which **slots** does it cover?
- Where does it **live**? (SPARQL endpoint + concept scheme IRI, SKOS RDF file, CSV/spreadsheet, or an external authority such as Getty AAT or Wikidata)
- Does it **replace or extend** the SARI concepts for those slots? Are there `skos:exactMatch` / `skos:closeMatch` mappings to SARI concepts?
- Are its IRIs **published and resolvable**?

For a vocabulary on a SPARQL endpoint, in an RDF file, or in a CSV, generate a lookup table with the skill's `scripts/fetch_vocabulary.py`. Write it to the **user's project**, never into the skill folder, which is shared and replaced on update:

```bash
# SPARQL endpoint
python scripts/fetch_vocabulary.py --endpoint <sparql-url> --scheme <scheme-iri> \
  --role "<slot it fills>" --output <project>/provenance/vocabularies/<name>.md
# SKOS file (Turtle, JSON-LD, …)
python scripts/fetch_vocabulary.py --file <vocab.ttl> --scheme <scheme-iri> --role "<slot>" --output …
# CSV with columns iri,label and optional parent,definition,alt_labels
python scripts/fetch_vocabulary.py --csv <vocab.csv> --title "<name>" --role "<slot>" --output …
```

For large external authorities, do not dump the vocabulary. Record its namespace and how to look terms up, then ask the user for the specific IRIs (or use a lookup tool if one is available).

Record the outcome per slot:

| Slot | Vocabulary | Lookup table |
| --- | --- | --- |
| Step types | SARI PROVOLONE | skill `references/vocabulary.md` |
| Task types (second `classified_as` on the step) | … | … |
| Score types | … | … |
| Class labels | … | … |
| Service types | … | … |

---

## 4) Project context

Maps to Layer 1 — `Project` in PROVOLONE.

| Question | PROVOLONE field |
| --- | --- |
| Project name | `identified_by` → `Name` |
| Project description | `referred_to_by` → `LinguisticObject` |
| Project URL | `identified_by` → `Identifier` (classified as URL) |
| Actors and roles | `crm:P01i_is_domain_of` → `PC14_carried_out_by` + `P14.1_in_the_role_of` |

- What is the **project name**?
- What is the **project description**?
- What **URL** provides further context?
- Who are the **actors** (people/institutions) and what **role** does each play?

---

## 5) Pipeline overview

Maps to pipeline linking and step sequencing.

| Question | PROVOLONE field |
| --- | --- |
| Pipeline name | Step `_label` / documentation title |
| Pipeline type | Informs status class (`ZE4`, `ZE14`, …) |
| Ordered step list | `has_dependency` chain between steps |
| Pipeline timing | Derived from step timestamps |

- What is the **pipeline name**?
- What is the **pipeline type/category**? (e.g. image classification, similarity, segmentation)
- From which file(s) can **pipeline-level timing** be derived?
- What is the **ordered list of steps** in execution sequence?

---

## 6) Pipeline step questionnaire

Repeat this block **once per step** in the pipeline. Copy the block for each step name.

### Step: _{step name}_

#### A. Step identity

| Question | PROVOLONE field |
| --- | --- |
| Step name | `_label`, step IRI |
| Step type | `classified_as` → `provoc:Labelling`, `provoc:Training`, `provoc:Prediction`, `provoc:Transformation`, … |
| Task type (optional) | a second `classified_as` → a concept of the task vocabulary, e.g. `provoc:NamedEntityRecognition` |
| Short description | `referred_to_by` → `LinguisticObject` |
| Event class | `DigitalReading` (`ZE17`) or `DigitalMachineEvent` (`D7`) — see [Step type mapping](#step-type-mapping) |

- What is the **step name**?
- What is the **step type**? (Labelling / ModelTraining / Prediction / DataTransformation / DataAnalysis)
- What **task** does the step perform (named entity recognition, image classification, …)? Take the concept from the task vocabulary (section 3); it is added as a second `classified_as`, next to the step type.
- Is the model **pretrained** (no training step documented)? That is still a Prediction step.
- What is the **short human-readable description**?

#### B. Time and context

| Question | PROVOLONE field |
| --- | --- |
| Start time source | `timespan` → `begin_of_the_begin` |
| End time source | `timespan` → `end_of_the_end` |
| Project | `part_of` → `Project` |
| Previous steps | Inverse of `has_dependency` |
| Next steps | `has_dependency` |

- From which file(s) can this step's **start time** be derived?
- From which file(s) can this step's **end time** be derived?
- For each: how was the value **derived**, and what was **assumed** (timezone, outer bound)?

Rank sources as in [`timestamps-and-urls.md`](timestamps-and-urls.md#where-to-find-the-evidence): tool logs and embedded artifact metadata first, file modification times only as a last resort. A commit that adds a script dates the code, not the run.
- List **every candidate** date you found (log, embedded metadata, commit, file mtime), with its source and what it measures, also those that disagree with the one you chose or look weak. See [When sources disagree](timestamps-and-urls.md#when-sources-disagree).
- Which **project** does this step belong to?
- Which **previous step(s)** must complete before this one?
- Which **next step(s)** depend on this one?

#### C. Inputs and outputs

| Question | PROVOLONE field |
| --- | --- |
| Input objects | `input` → `DigitalObject` (or `Software` for models) |
| Output objects | `output` → `DigitalObject` / `Software` |
| Versions / snapshots | `identified_by`, description in `LinguisticObject` |
| Log file | `DigitalObject` (optional) |

- Which **input digital objects** are consumed?
- For each input: **type/kind**, **contents**, **access location** (path relative to repo root, plus a stable URL — see [choosing the URL](timestamps-and-urls.md#choosing-the-url))?
- For each input: part of a larger **dataset**?
- For each input: specific **version/snapshot** used?
- Which **output digital objects** are produced?
- For each output: **type/kind**, **contents**, **access location** (relative path + URL)?
- For each output: what guarantees **integrity/reproducibility**?
- Is a **log file** produced?

#### D. Execution resources

| Question | PROVOLONE field |
| --- | --- |
| Software | `code` → `Software` |
| Model artifact | `model` or `input`/`output` → `Software` |
| Service / API / platform | `Service` or step-specific property |
| Runtime environment | `referred_to_by` or description on step |

- Which **software** executed this step? (script, notebook, library)
- For each software: **version**, **commit hash**, or **release tag**?
- For each software: **role** and **source location** (path, plus a PID or commit-pinned URL)?
- Which **model artifact(s)** are used? (training input, inference model)
- Which **service/API/platform** is used? (Roboflow, IIIF server, SPARQL API, …)
- For each service: **type**, **endpoint**, **operator**, **role**, **version/configuration**?
- What **runtime environment** details matter? (OS, Python version, GPU, batch size, …)

#### E. Agents and responsibility

| Question | PROVOLONE field |
| --- | --- |
| Responsible actors | `crm:P14_carried_out_by` on step (if modelled) |
| Annotators (labelling) | Step-specific annotator field |
| Reviewer / approver | Documentation; may inform actor roles |

- Which **human/institution actors** are responsible for this step?
- What **role** did each actor play?
- Is there an **approver or reviewer** for this step's output?

---

## 7) Propositional outputs (prediction steps only)

When a step produces claims *about* input content (classification, similarity, segmentation, geo-reference, colour extraction), capture one block **per prediction type** or **per batch scope**.

Maps to Layer 3 — status instances (`ZE4`, `ZE12`, `ZE14`, `ZE60`).

| Question | PROVOLONE field |
| --- | --- |
| Target object | `has_target` → `DigitalObject` |
| Class / relation label | `classified_as` → `Type` |
| Label URI | `Type` IRI, from the class-label vocabulary chosen in section 3 |
| Confidence score | `confidence` → `Dimension` (numeric `value`) |
| Producing step | `is_produced_by` → `DigitalReading` |
| Timestamp | `timespan` (per item if logged, else a copy of the producing step's) |

- Which **status class** applies? (`ZE4` classification, `ZE14` similarity, `ZE12` referential, `ZE60` locative)
- What is the **scope**? (all predictions, first N rows, single example)
- Where is the **predictions file**? (CSV, parquet, RDF)
- Do predictions carry **per-item timestamps**?
- How are **target IRIs** resolved to Digital Object URIs? (lookup table, SPARQL via IIIF manifest, …) Unmatched rows are skipped and reported — never `file://`. See [resolving assertion targets](timestamps-and-urls.md#resolving-assertion-targets).

---

## Step type mapping

Use this when filling section 6A and deciding which [step file](coverage.md#coverage) to open.

| Questionnaire step type | `provoc:` concept | Event class | Propositional output? |
| --- | --- | --- | --- |
| Labelling | `provoc:Labelling` | `ZE17` (`DigitalReading`) | Manual labels → often modelled as training data, not `ZE4` |
| ModelTraining | `provoc:Training` | `ZE17` or `D7`¹ | No — produces a model artifact |
| Prediction | `provoc:Prediction` | `ZE17` (`DigitalReading`) | Yes — `ZE4` / `ZE12` / `ZE14` / `ZE60` per task |
| DataTransformation | `provoc:Transformation` | `D7` (`DigitalMachineEvent`) | No — format conversion, download, serialisation |
| DataAnalysis | `provoc:Analysis` (TBD, not in the vocabulary yet) | `ZE62` (`aaao:ZE62_Digital_Analysis`) is the docs recipe's current choice, not confirmed; otherwise `D7` | Depends on whether output makes content claims |

¹ Model training does not assert propositions about input *content*; some projects still use `DigitalReading` when following ORDEA recipe examples. Prefer `D7` when the step only fits parameters to labelled data without generating new enrichment assertions. **When in doubt, match the ORDEA recipe for the step type.**

### Pipeline type → status class

| Pipeline type | Status class for predictions |
| --- | --- |
| Image classification | `ZE4` Classificatory Status |
| Image similarity | `ZE14` Similarity Status |
| Image segmentation | `ZE12` Referential Status |
| Geo-referencing | `ZE60` Evental Locative Status |
| Colour-scheme extraction | `ZE4` or attribute assignment pattern (see ORDEA recipes) |

These tables map the questionnaire to PROVOLONE classes. Which of them have a template and a validated example is listed once, in the [coverage table](coverage.md#coverage). Geo-referencing and colour-scheme extraction have no recipe yet.

**Step or pipeline type not in these tables or not covered by the coverage table?** Tell the user it is not covered by the reference examples, ask for their own vocabulary for any missing concept, and follow [Undocumented pipelines and steps](../SKILL.md#undocumented-pipelines-and-steps) in `SKILL.md`: model the step, its inputs/outputs, software, actors and timing, but no new status class for the output.

---

## Phase 1 checklist

Before moving to Phase 2, confirm:

- [ ] `provenance/pipeline_provenance_questionnaire.md` is **saved in the user's project** (not only shown in the chat), and `provenance/PROGRESS.md` exists
- [ ] All open decisions were asked in **one** message (scope incl. sample or full output, formats, vocabularies, base IRI, actors and roles, score typing if scores are modelled), and the answers are written to the questionnaire
- [ ] Scope is clear (full pipeline / single step / predictions only)
- [ ] Vocabulary source is decided for every slot used, with a lookup table for each (section 3)
- [ ] Project context is captured (section 4)
- [ ] Step list and dependency order are documented (section 5)
- [ ] Each in-scope step has a completed section 6 block
- [ ] Each step has an assigned event class (`D7` vs `ZE17`)
- [ ] Each step has begin/end evidence with source and assumptions noted
- [ ] Each resource has a relative local path and a stable URL (or is flagged as not online)
- [ ] Prediction steps have a section 7 block (status class, scope, target IRI strategy)
- [ ] Output format(s) chosen by the user (JSON-LD, Turtle, TriG, RDF/XML) and validation requirement are decided
- [ ] IRI strategy is decided (existing vs to be minted)
- [ ] **Partial coverage was said to the user** for every step or output the skill does not fully cover (see the sample sentence below), and the reply is recorded in the questionnaire

**Sample sentence for partial coverage** (adapt it, but always say it before generating anything): "Your step runs named entity recognition. The skill models it as a prediction step with the task concept *Named Entity Recognition* and the Ekistics tag concepts, but it has no template or status class for the extracted entities themselves. The provenance will therefore describe the process, its inputs and its output file, not the meaning of each entity found. Is that acceptable?"

Then open **`references/coverage.md`** and, from its table, the one file for each step type and status you need.

---

## Progress file template

`provenance/PROGRESS.md` is what you read after a context reset, together with the questionnaire. Keep it short and current: rewrite the lines, do not append a log.

```markdown
# Provenance progress

## Decisions
- Scope: <full pipeline | steps ... | sample of N>; output: <formats>; base IRI: <iri> (prefix <p>)
- Vocabularies: <SARI for all slots | slot: vocabulary>; score typing: <...>
- Open questions: <none | list>

## Files
- provenance/pipeline_provenance_questionnaire.md (Phase 1, done)
- provenance/<output file> (Phase 2, steps written so far)

## Steps
| # | Step | Event class | State (pending / written / validated) |
| --- | --- | --- | --- |
| 1 | <name> | ZE17 | validated |

## Next action
<one concrete action, e.g. "write step 3 (prediction) into provenance/pipeline.jsonld, then validate">
```
