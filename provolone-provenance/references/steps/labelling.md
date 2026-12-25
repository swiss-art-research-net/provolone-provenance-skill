# Labelling step

Shape PROM.2 · class `ZE17` · type `provoc:Labelling` · example [`labelling-step.jsonld`](../../examples/recipes/labelling-step.jsonld) (validated). Manual annotation: a person labels data. Not for running a model (that is [Prediction](prediction.md)).

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Name | LAF.6 | `identified_by` (`Name`) | ★ |
| Description | LAF.15 | `referred_to_by` | ★ |
| Type | LAF.11 | `classified_as` (`provoc:Labelling`) | |
| Task (optional) | | a **second** `classified_as`: a task concept from the SARI `Tasks` branch (e.g. `provoc:NamedEntityRecognition`) or the user's task vocabulary | |
| Timestamp begin / end | LAF.25 / LAF.26 | `timespan` → `begin_of_the_begin` / `end_of_the_end` | |
| Part of project | LAF.42 | `part_of` (a `Project` node with its `type`) | |
| Dependency (the subsequent step) | PROF.3 | `has_dependency` (a step node with its `type`) | |
| Input / output / log file | SEMF.35 / SEMF.34 / PROF.1 | `input` / `output` / `crmdig:L24_created_logfile`¹ | |
| Code (software) | SEMF.133 | `code` | |
| Service or API | PROF.20 | `crmpe:PP61_used_service` | |
| Annotator | LAF.21 | `crm:P14_carried_out_by` | |

¹ `log_file` is not in the shared contexts and is dropped silently; use the prefixed property.

Adds the annotator and the annotation platform (`crmpe:PP61_used_service`); the input is the data to label, the output the labelled data.

## Ids and dates

Step id `{base}digitalreading/{step-slug}` (slug from the step name, lowercase, hyphens); child nodes `<step-id>/name`, `<step-id>/description`, `<step-id>/timespan`; referenced nodes (inputs, outputs, software, project, next step) are described in the same graph with their `type`. The time-span with begin and end as full `xsd:dateTime` with offset is this skill's convention; the shape does not require it. Evidence for the dates: [`../timestamps-and-urls.md`](../timestamps-and-urls.md). Every rule in full: [`../common.md`](../common.md). YAML builder: `kind: digital_reading`, `type: provoc:Labelling`.
