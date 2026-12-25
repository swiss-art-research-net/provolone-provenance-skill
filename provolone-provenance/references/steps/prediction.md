# Prediction step

Shape PROM.4 · class `ZE17` · type `provoc:Prediction` · example [`prediction-step.jsonld`](../../examples/recipes/prediction-step.jsonld) (validated). A model applied to data, producing predictions.

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Name | LAF.6 | `identified_by` (`Name`) | ★ |
| Description | LAF.15 | `referred_to_by` | ★ |
| Type | LAF.11 | `classified_as` (`provoc:Prediction`) | |
| Task (optional) | | a **second** `classified_as`: a task concept from the SARI `Tasks` branch (e.g. `provoc:NamedEntityRecognition`) or the user's task vocabulary | |
| Timestamp begin / end | LAF.25 / LAF.26 | `timespan` → `begin_of_the_begin` / `end_of_the_end` | |
| Part of project | LAF.42 | `part_of` (a `Project` node with its `type`) | |
| Dependency (the subsequent step) | PROF.3 | `has_dependency` (a step node with its `type`) | |
| Input / output / log file | SEMF.35 / SEMF.34 / PROF.1 | `input` / `output` / `crmdig:L24_created_logfile`¹ | |
| Code (software) | SEMF.133 | `code` | |
| Service or API | PROF.20 | `crmpe:PP61_used_service` | |
| Annotator | LAF.21 | `crm:P14_carried_out_by` | |

¹ `log_file` is not in the shared contexts and is dropped silently; use the prefixed property.

Running a **pretrained** model is a prediction step (`provoc:Prediction`, `ZE17`) even when no training step is documented: describe the model as an input and leave the training step out. Name what the step does with the second `classified_as`, its task concept (the Task row); the shape allows several types. Do not use the task concept in place of the step type.

The model and the input data are both `crmdig:L10_had_input` in the RDF and the shape cannot tell them apart ([pletka#4](https://github.com/swiss-art-research-net/pletka/issues/4)): type or describe the model node. `output` holds the predictions. What the step concluded about each item is a status (`ZE4` classification: [`../statuses/classification.md`](../statuses/classification.md); similarity and segmentation are in the same folder) that links back with `is_produced_by`.

## Ids and dates

Step id `{base}digitalreading/{step-slug}` (slug from the step name, lowercase, hyphens); child nodes `<step-id>/name`, `<step-id>/description`, `<step-id>/timespan`; referenced nodes (inputs, outputs, software, project, next step) are described in the same graph with their `type`. The time-span with begin and end as full `xsd:dateTime` with offset is this skill's convention; the shape does not require it. Evidence for the dates: [`../timestamps-and-urls.md`](../timestamps-and-urls.md). Every rule in full: [`../common.md`](../common.md). YAML builder: `kind: digital_reading`, `type: provoc:Prediction`.
