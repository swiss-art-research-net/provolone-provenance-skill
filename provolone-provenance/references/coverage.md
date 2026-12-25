# Coverage and decision tree

What has a template, a shape and a validated example, and which file to open. Anything marked *none* (or a pipeline or step not listed) goes to [Undocumented pipelines and steps](../SKILL.md#undocumented-pipelines-and-steps).

## Coverage

| Template | Shape | Example | Status |
| --- | --- | --- | --- |
| [Project](entities.md#project) | PROM.15 | `project.jsonld` | validated |
| [Digital object](entities.md#digital-object) | PROM.7 | `digital-object.jsonld` | validated |
| [Software](entities.md#software) | PROM.17 | `software.jsonld` | validated |
| [Service](entities.md#service) | PROM.1 | `service.jsonld` | validated |
| [Generic pipeline step](steps/generic.md) | (common core of PROM.2–6) | none | field list only |
| [Labelling step](steps/labelling.md) | PROM.2 | `labelling-step.jsonld` | validated |
| [Model training step](steps/model-training.md) | PROM.3 | `model-training-step.jsonld` | validated |
| [Prediction step](steps/prediction.md) | PROM.4 | `prediction-step.jsonld` | validated |
| [Data transformation step](steps/data-transformation.md) | PROM.5 | `data-transformation-step.jsonld` | validated |
| [Data analysis step](steps/data-analysis.md) | PROM.6 | `data-analysis-step.jsonld` | skeleton |
| [Image classification](statuses/classification.md) | PROM.10 | `image-classification.jsonld` | validated |
| [Image similarity](statuses/similarity.md) | PROM.11 | `image-similarity-detection.jsonld` | validated, known violation |
| [Image segmentation](statuses/segmentation.md) | PROM.19 | `image-segmentation.jsonld` | validated |
| [Person, group, place](entities.md#person-group-and-place) | PROM.8, PROM.9, PROM.16 | none | shape only, no recipe |
| [Image geo-referencing](statuses/not-covered.md#image-geo-referencing) | PROM.13, PROM.18 | none | no recipe |
| [Colour scheme extraction](statuses/not-covered.md#colour-scheme-extraction) | none | none | no recipe, no shape |

Status meanings: **validated** = the example conforms to all shapes; **validated, known violation** = it fails only for a recorded shape issue (the manifest names the issue; [`known-deviations.md`](known-deviations.md)); **skeleton** = the recipe is a placeholder; **shape only** = a shape exists and its required fields are in the table, but there is no recipe or example to copy; **no recipe** = nothing to copy.

## Decision tree

1. **Which thing are you describing?**
   - A project, digital object, software or service: [`entities.md`](entities.md).
   - A pipeline step: step 2.
   - What a step concluded about its input (a class, a similarity, a segment): step 3.
2. **Which event class?** If the step's output makes a claim *about* the content of its input it is a `ZE17` Digital Reading; if it only moves or converts data it is a `D7` Digital Machine Event (key decision rule in `SKILL.md`). Then pick the file by step type: [labelling](steps/labelling.md), [model training](steps/model-training.md), [prediction](steps/prediction.md), [data transformation](steps/data-transformation.md), [data analysis](steps/data-analysis.md). Link steps as in [`common.md`](common.md#linking-between-steps).
3. **Which status class?** Classification: `ZE4`. Similarity: `ZE14`. Segmentation: `ZE12`. Geo-referencing: `ZE60` or `ZE12` (no recipe yet). Each status is produced by a prediction step (`is_produced_by`).
4. Not in the table? Use the fallback section of `SKILL.md`; do not stretch the closest template.

## How the files fit

- **Examples** in [`../examples/recipes/`](../examples/recipes/) are copied unchanged from the ORDEA recipes ([`4_provolone_recipes.md`](https://docs.swissartresearch.net/ordea-report/4_provolone_recipes/) in the docs repository) by `scripts/sync_recipes.py`. Never edit them here; change the recipes and sync (README, *Maintaining the skill*). They show **structure**: they use the recipes' ids (`ex:project/1234`, `/appellation/1`), so mint new IRIs as in [`common.md`](common.md).
- **Required (★)** means required by the SHACL shapes in `../shapes/`, not by the recipe text; where the two differ, the shape decides. Every required property is marked in the tables, so **the tables are sufficient: do not read `shapes/`** (reading them took one run about 430k characters). Write the data from the table and the example, run `scripts/validate.py`, and fix what the report names. The one exception is in [`known-deviations.md`](known-deviations.md#switch-relations-pletka5).
- **Expected results** for every example are in [`../examples/recipes/manifest.json`](../examples/recipes/manifest.json), checked by `scripts/check_examples.py`.
- Concept IRIs (step types, task types, score types, class labels) come from [`vocabulary.md`](vocabulary.md) or the user's vocabulary; never invent them.
