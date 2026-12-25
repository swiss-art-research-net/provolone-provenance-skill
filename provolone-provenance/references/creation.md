# Phase 2 — Create the metadata

Templates for the PROVOLONE models: which fields each one has, which are required, and which example to copy the structure from. The JSON-LD itself is **not** in this file: every template links to a validated example in [`../examples/recipes/`](../examples/recipes/). Read the example next to the table.

How the pieces fit:

- **Examples** are copied unchanged from the ORDEA recipes ([`4_provolone_recipes.md`](https://docs.swissartresearch.net/ordea-report/4_provolone_recipes/) in the docs repository) by `scripts/sync_recipes.py`. Never edit them here; change the recipes and sync (see the README, *Maintaining the skill*).
- **Required (★)** means required by the SHACL shapes in `../shapes/`, not by the recipe text; where the two differ, the shape decides. Every required property in the shapes is marked in the tables below, so **the tables are sufficient: do not read `shapes/`**. The shape files are long (reading them took one run about 430k characters) and add nothing the tables lack. Write the data from the table and the example, run `scripts/validate.py`, and fix what the report names.
- **The one exception** is a violation reported only as an opaque `sh:or` on a status (the wrapper described under [Known deviations](#known-deviations), pletka#5). Then open only the shape file of that status (the one named in the report) and read only that shape.
- **Expected results** for every example are in [`examples/recipes/manifest.json`](../examples/recipes/manifest.json) and checked by `scripts/check_examples.py`.
- The examples show **structure**. They use the recipes' ids (`ex:project/1234`, `/appellation/1`) and are not a model for new IRIs: mint those as in [`output.md`](output.md#uris), and date steps and statuses as in [`timestamps-and-urls.md`](timestamps-and-urls.md).
- Concept IRIs (step types, score types, class labels) come from [`vocabulary.md`](vocabulary.md) or the user's vocabulary; never invent them.

## Coverage

Use this table to decide whether the task is covered. Anything marked *none* (or a pipeline or step not listed) goes to [Undocumented pipelines and steps](../SKILL.md#undocumented-pipelines-and-steps).

| Template | Shape | Example | Status |
| --- | --- | --- | --- |
| [Project](#project) | PROM.15 | `project.jsonld` | validated |
| [Digital object](#digital-object) | PROM.7 | `digital-object.jsonld` | validated |
| [Software](#software) | PROM.17 | `software.jsonld` | validated |
| [Service](#service) | PROM.1 | `service.jsonld` | validated |
| [Generic pipeline step](#generic-pipeline-step) | (common core of PROM.2–6) | none | field list only |
| [Labelling step](#labelling-step) | PROM.2 | `labelling-step.jsonld` | validated |
| [Model training step](#model-training-step) | PROM.3 | `model-training-step.jsonld` | validated |
| [Prediction step](#prediction-step) | PROM.4 | `prediction-step.jsonld` | validated |
| [Data transformation step](#data-transformation-step) | PROM.5 | `data-transformation-step.jsonld` | validated |
| [Data analysis step](#data-analysis-step) | PROM.6 | `data-analysis-step.jsonld` | skeleton |
| [Image classification](#image-classification) | PROM.10 | `image-classification.jsonld` | validated |
| [Image similarity](#image-similarity) | PROM.11 | `image-similarity-detection.jsonld` | validated, known violation |
| [Image segmentation](#image-segmentation) | PROM.19 | `image-segmentation.jsonld` | validated |
| [Person, group, place](#person-group-and-place) | PROM.8, PROM.9, PROM.16 | none | shape only, no recipe |
| [Image geo-referencing](#image-geo-referencing) | PROM.13, PROM.18 | none | no recipe |
| [Colour scheme extraction](#colour-scheme-extraction) | none | none | no recipe, no shape |

Status meanings: **validated** = the example conforms to all shapes; **validated, known violation** = it fails only for a recorded shape issue (the manifest names the issue); **skeleton** = the recipe is a placeholder; **shape only** = a shape exists and its required fields are in the table, but there is no recipe or example to copy; **no recipe** = nothing to copy.

## Decision tree

1. **Which thing are you describing?**
   - A project, digital object, software or service: the matching entity template below.
   - A pipeline step: step 2.
   - What a step concluded about its input (a class, a similarity, a segment): step 3.
2. **Which event class?** If the step's output makes a claim *about* the content of its input it is a `ZE17` Digital Reading; if it only moves or converts data it is a `D7` Digital Machine Event (key decision rule in `SKILL.md`). Then pick the template by step type: labelling, model training, prediction, data transformation, data analysis. Link steps as in [Linking between steps](#linking-between-steps).
3. **Which status class?** Classification: `ZE4`. Similarity: `ZE14`. Segmentation: `ZE12`. Geo-referencing: `ZE60` or `ZE12` (no recipe yet). Each status is produced by a prediction step (`is_produced_by`).
4. Not in the [coverage table](#coverage)? Use the fallback section of `SKILL.md`; do not stretch the closest template.

## Conventions that apply to every template

- **Name and description.** Nearly every entity needs a `Name` (`identified_by`) and a `LinguisticObject` description (`referred_to_by`). Where a table says ★, the shape requires it; where the shape does not, the recipes still list it and you should provide it.
- **Embedded nodes are checked by their own shapes.** A Digital Object, Software, Service, Project or producing step that appears inside another node is validated as that entity, and it needs its `type` in the data. A bare `{"id": …}` reference fails `sh:class`. Describe every referenced node in the same graph.
- **Dimensions** (confidence, similarity scores; PROM.14): `value` ★ (numeric, exactly one) and `unit` ★ (an `E58` Measurement Unit, exactly one) are both required. The examples use QUDT `UNITLESS`. See [Score type](#score-type).
- **Time.** `timespan` node with `begin_of_the_begin` / `end_of_the_end`, never directly on the step. **Shape rule and skill convention differ:** the step shapes (PROM.2 to PROM.6) do **not** require a time-span. They only allow at most one (`sh:maxCount 1`), and begin and end inside it are optional; the classification shape (PROM.10) is the same. Only the similarity shape (PROM.11) requires both begin and end once a time-span is present. This skill's own convention is stricter: every step and every status gets a time-span with begin and end ([`timestamps-and-urls.md`](timestamps-and-urls.md#what-gets-a-timestamp)). Validation does not enforce it, so a clean report does not mean the dates are there; check with the SPARQL query in [`validation.md`](validation.md#complementary-sparql-checks).
- **Required once the shape applies.** The shapes of the statuses (classification, similarity, segmentation, geo-referencing) only apply to nodes that carry their *switch relation* (see [Known deviations](#known-deviations)). Always state the relation.

## Entities

### Project

Shape PROM.15 (`crmpe:PE35_Project`). Example: [`project.jsonld`](../examples/recipes/project.jsonld).

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Name | LAF.6 | `identified_by` (`Name`) | ★ |
| Description | LAF.15 | `referred_to_by` | |
| Actor, actor role | SRDF.129, SRDF.130 | `crm:P01i_is_domain_of` (`PC14_carried_out_by`) | if present: actor ★ and role ★ |
| URL | SRDF.369 | `crm:P02i_is_range_of` (`PC67_refers_to`, a Digital Reference) | if present: the URI ★ |

A URL is a Digital Reference, not an `Identifier` on the project (the shape only allows names there, [pletka#2](https://github.com/swiss-art-research-net/pletka/issues/2)).

### Digital object

Shape PROM.7 (`crmdig:D1_Digital_Object`). Example: [`digital-object.jsonld`](../examples/recipes/digital-object.jsonld).

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Name | | `identified_by` (`Name`) | ★ |
| Identifier | LAF.10 | `identified_by` (`Identifier`) | ★ |
| Description | LAF.15 | `referred_to_by` | ★ |
| Type | LAF.11 | `classified_as` | |
| Part of dataset | PROF.12 | `crm:P148i_is_component_of` | |

### Software

Shape PROM.17. It targets `crmdig:D1_Digital_Object`, not `D14_Software` ([pletka#1](https://github.com/swiss-art-research-net/pletka/issues/1)), so a software node is also checked as a digital object. Example: [`software.jsonld`](../examples/recipes/software.jsonld).

| Field | JSON-LD key | Required |
| --- | --- | --- |
| Name | `identified_by` (`Name`) | ★ |
| Identifier | `identified_by` (`Identifier`) | ★ |
| Description | `referred_to_by` | ★ |
| Type | `classified_as` | |

### Service

Shape PROM.1 (`crmpe:PE1_Service`). Example: [`service.jsonld`](../examples/recipes/service.jsonld).

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Name | LAF.6 | `identified_by` (`Name`) | ★ |
| Description | LAF.15 | `referred_to_by` | ★ |
| Type | LAF.11 | `classified_as` (e.g. a service type from `vocabulary.md`) | |
| Actor, actor role | SRDF.129, SRDF.130 | `crm:P01i_is_domain_of` | if present: actor ★ and role ★ |
| URL | SRDF.369 | `crm:P02i_is_range_of` (Digital Reference) | if present: the URI ★ |

### Person, group and place

No recipe and no example; the fields below are what the shapes require. They apply to an actor or place node that you describe in the graph with its own `type`: `E21_Person` (PROM.8), `E74_Group` (PROM.9), `E53_Place` (PROM.16). A bare IRI reference is not checked.

| Entity | Name (`identified_by`, `Name`) | Identifier (`identified_by`, `Identifier`) | Description (`referred_to_by`) |
| --- | --- | --- | --- |
| Person | ★ | ★ | |
| Group | ★ | ★ | ★ |
| Place | ★ | ★ | ★ |

## Pipeline steps

### Generic pipeline step

No example and no dedicated shape. These fields are shared by all step shapes (PROM.2–6):

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Name | LAF.6 | `identified_by` (`Name`) | ★ |
| Description | LAF.15 | `referred_to_by` | ★ for labelling, training, prediction; not in the shapes for transformation and analysis |
| Type | LAF.11 | `classified_as` (`provoc:` step type) | |
| Task (optional) | | a **second** `classified_as` value: a task concept from the SARI `Tasks` branch (e.g. `provoc:NamedEntityRecognition`) or the user's task vocabulary | |
| Timestamp begin / end | LAF.25 / LAF.26 | `timespan` → `begin_of_the_begin` / `end_of_the_end` | |
| Part of project | LAF.42 | `part_of` | |
| Dependency (the subsequent step) | PROF.3 | `has_dependency` | |
| Input / output / log file | SEMF.35 / SEMF.34 / PROF.1 | `input` / `output` / `log_file`¹ | |
| Code (software) | SEMF.133 | `code` | |
| Service or API | PROF.20 | `crmpe:PP61_used_service` | |
| Annotator | LAF.21 | `crm:P14_carried_out_by` | |

¹ `log_file` is not in the shared contexts; use the prefixed property `crmdig:L24_created_logfile` or define the term in the project context (undefined keys are dropped silently, see `output.md`).

The step-specific sections below list only what differs.

### Labelling step

Shape PROM.2, class `ZE17`, type `provoc:Labelling`. Example: [`labelling-step.jsonld`](../examples/recipes/labelling-step.jsonld). Adds the annotator and the annotation platform (`crmpe:PP61_used_service`); input is the data to label, output the labelled data. Name ★, Description ★.

### Model training step

Shape PROM.3, type `provoc:Training`. The recipe types it `DigitalReading`; the shape targets `crmdig:D7_Digital_Machine_Event`. Prefer `D7` when the step only fits parameters (see `capture-intent.md`, step type mapping). Example: [`model-training-step.jsonld`](../examples/recipes/model-training-step.jsonld). Input is the training data, output the model, `code` the training software. Name ★, Description ★.

### Prediction step

Running a pretrained model is a prediction step (`provoc:Prediction`, `ZE17`) even when no training step is documented: describe the model as an input and leave the training step out. Name what the step does with a second `classified_as`: its task concept (see the Task row above); the shape allows several types. Do not use the step-type concept for this, and do not use a task concept in place of the step type.

Shape PROM.4, class `ZE17`, type `provoc:Prediction`. Example: [`prediction-step.jsonld`](../examples/recipes/prediction-step.jsonld). The model and the input data are both `crmdig:L10_had_input` in the RDF and cannot be told apart by the shape ([pletka#4](https://github.com/swiss-art-research-net/pletka/issues/4)): type or describe the model node. `output` holds the predictions; the statuses it produced link back with `is_produced_by`. Name ★, Description ★.

### Data transformation step

Shape PROM.5, class `D7`, type `provoc:Transformation`. Example: [`data-transformation-step.jsonld`](../examples/recipes/data-transformation-step.jsonld). Name ★. The shape does not require a description, but a `D7` node is also checked by PROM.3, which does (no step-kind discriminator, [pletka#3](https://github.com/swiss-art-research-net/pletka/issues/3)), so provide one.

### Data analysis step

Shape PROM.6, target `aaao:ZE62_Digital_Analysis`. Example: [`data-analysis-step.jsonld`](../examples/recipes/data-analysis-step.jsonld), a skeleton: the recipe section is still work in progress. Name ★ only.

`ZE62` is the docs' current choice and **has not been confirmed**. The vocabulary has no analysis step type yet (`provoc:Analysis` is TBD), and `capture-intent.md` has so far said "usually `D7`". Until this is settled, tell the user which class you used.

### Linking between steps

`has_dependency` (`crm:P20_had_specific_purpose`, PROF.3) goes from a step to the **subsequent** step, which must be described in the graph with its `type` (the shape requires `E7_Activity`). `part_of` (`crm:P9i_forms_part_of`) links a step to its project. Chain the steps of a pipeline in execution order and give every step the same project.

## Statuses (what a prediction step concluded)

### Image classification

Shape PROM.10, class `aaao:ZE4_Classificatory_Status`. Example: [`image-classification.jsonld`](../examples/recipes/image-classification.jsonld). On a `ZE4` node `classified_as` means `aaao:ZP12_ascribes_classification` (type-scoped context).

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Ascribed relation | PROF.21 | `aaao:ZP13_ascribes_classification_relation` = `crm:P2_has_type` | ★ and the switch |
| Class label URI | PROF.5 | `classified_as` (a `Type` node) | ★ |
| Class label | PROF.6 | `rdfs:label` on the class node | ★ |
| Target | PROF.4 | `has_target` (a Digital Object, with Name, Identifier, description) | |
| Confidence score | PROF.2 | `confidence` (`Dimension`, max 1) | |
| Timestamp | LAF.25 | `timespan` | |
| Is produced by | PROF.7 | `is_produced_by` (a `ZE17` step, with Name and description) | |

### Image similarity

Shape PROM.11, class `aaao:ZE14_Similarity_Status`. Example: [`image-similarity-detection.jsonld`](../examples/recipes/image-similarity-detection.jsonld) (a known violation, see [Score type](#score-type)). Properties are prefixed `aaao:`; the shared context has no aliases for `ZE14`.

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Similarity relation | PROF.10 | `aaao:ZP45_ascribes_similarity_relation` = `crm:P130_shows_features_of` | ★ and the switch |
| Target | PROF.9 | `aaao:ZP44_ascribes_similarity_target` (exactly 1) | ★ |
| Source | PROF.8 | `aaao:ZP43_has_similarity_subject` | |
| Similarity score | PROF.2 | `aaao:ZP122_has_ascribed_dimension` (max 1) | |
| Similarity mode | PROF.11 | `aaao:ZP46_ascribes_similarity_mode` | |
| Timestamp | LAF.25, LAF.26 | `timespan`; if present, both begin and end are required | |
| Is produced by | PROF.7 | `is_produced_by` | |

### Image segmentation

Shape PROM.19, class `aaao:ZE12_Referential_Status`. Example: [`image-segmentation.jsonld`](../examples/recipes/image-segmentation.jsonld).

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Reference relation | PROF.29 | `aaao:ZP37_ascribes_referential_relation` = `crm:P67_refers_to` | ★ and the switch |
| Referenced classification | PROF.31 | `aaao:ZP36_ascribes_referent` (a `Type`) | ★ |
| Source (the docs recipe calls it Target) | PROF.27 | `aaao:ZP35_has_referential_subject` | |
| Reference relation mode | PROF.30 | `aaao:ZP38_ascribes_referential_mode` | |
| Confidence score | PROF.2 | `aaao:ZP122_has_ascribed_dimension` | |
| Timestamp | LAF.25 | `timespan` | |
| Is produced by | PROF.7 | `is_produced_by` (`aaao:ZP42i_was_intentionally_initiated_by`) | |

### Image geo-referencing

No recipe (both docs sections are TODO). Shapes exist: PROM.13 (`ZE60`, place of creation, switch `ZP119` = `crm:P94_has_created`) and PROM.18 (`ZE12`, generic, switch `ZP37` = `crm:P67_refers_to`, the same switch as PROM.19). Required by the shapes if you model it anyway: PROM.13: ascribed relation `ZP119` (= `crm:P94_has_created`) ★. PROM.18: referenced place `ZP36` ★ and reference relation `ZP37` (= `crm:P67_refers_to`) ★. Treat as not covered: use the fallback.

### Colour scheme extraction

No recipe and no shape. Not covered: use the fallback.

## Known deviations

Where the shapes do not behave as the recipes or the vocabulary suggest. Each is an open issue in Pletka; the manifest and `check_examples.py` track them, and they should disappear from here when the issue is fixed.

| Issue | Effect | What the examples do |
| --- | --- | --- |
| [pletka#5](https://github.com/swiss-art-research-net/pletka/issues/5) | PROM.10, 11, 13, 18 and 19 are wrapped in `sh:or([sh:not identity] body)`. A status without its switch relation is skipped, so the `minCount` on that relation never fires, and failures inside the body are reported only as one opaque `sh:or` violation. | The examples state the relation. The check script fails an example whose shape would be skipped. |
| [pletka#6](https://github.com/swiss-art-research-net/pletka/issues/6) | The score `Dimension` (SRDC.5) only accepts AAT 300266036 as its type, but `vocabulary.md` says to use `provoc:ConfidenceScore` / `SimilarityScore`. | Classification leaves the Dimension untyped. Similarity keeps `provoc:SimilarityScore` and is a recorded known violation. |
| [pletka#1](https://github.com/swiss-art-research-net/pletka/issues/1) | Software targets `D1_Digital_Object`, so PROM.7 also applies to it. | Software is described with Name, Identifier and description. |
| [pletka#3](https://github.com/swiss-art-research-net/pletka/issues/3) | No discriminator between step kinds: every `ZE17` node is checked by PROM.2 and PROM.4, every `D7` node by PROM.3 and PROM.5. | Every step has Name and description. |
| [pletka#4](https://github.com/swiss-art-research-net/pletka/issues/4) | Model and input of a prediction share one property. | The model node is described so it can be told apart. |

### Score type

Until #6 is fixed, a confidence or similarity score typed with the vocabulary concept does not validate. Follow the user's choice: the vocabulary concept (accepting the known violation, as the similarity example does) or an untyped Dimension (as the classification example does). Say which one you used.
