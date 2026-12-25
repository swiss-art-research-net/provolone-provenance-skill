# Data analysis step

Shape PROM.6 · target `aaao:ZE62_Digital_Analysis` · example [`data-analysis-step.jsonld`](../../examples/recipes/data-analysis-step.jsonld), a **skeleton**: the recipe section is still work in progress.

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Name | LAF.6 | `identified_by` (`Name`) | ★ |
| Description | LAF.15 | `referred_to_by` | not in the shape |
| Type | LAF.11 | `classified_as` (the vocabulary has no analysis step type yet; the docs list it as TBD) | |
| Task (optional) | | a **second** `classified_as`: a task concept from the SARI `Tasks` branch (e.g. `provoc:NamedEntityRecognition`) or the user's task vocabulary | |
| Timestamp begin / end | LAF.25 / LAF.26 | `timespan` → `begin_of_the_begin` / `end_of_the_end` | |
| Part of project | LAF.42 | `part_of` (a `Project` node with its `type`) | |
| Dependency (the subsequent step) | PROF.3 | `has_dependency` (a step node with its `type`) | |
| Input / output / log file | SEMF.35 / SEMF.34 / PROF.1 | `input` / `output` / `crmdig:L24_created_logfile`¹ | |
| Code (software) | SEMF.133 | `code` | |
| Service or API | PROF.20 | `crmpe:PP61_used_service` | |
| Annotator | LAF.21 | `crm:P14_carried_out_by` | |

¹ `log_file` is not in the shared contexts and is dropped silently; use the prefixed property.

Name ★ is the only field PROM.6 requires.

`ZE62` is the docs' current choice and **has not been confirmed**. The vocabulary has no analysis step type yet, and [`../capture-intent.md`](../capture-intent.md#step-type-mapping) has so far said "usually `D7`". Until this is settled, tell the user which class you used. The YAML builder has no `ZE62` kind; use `digital_machine_event` only if you decide on `D7`, otherwise write this step by hand.

## Ids and dates

Step id `{base}digitalanalysis/{step-slug}` (slug from the step name, lowercase, hyphens); child nodes `<step-id>/name`, `<step-id>/description`, `<step-id>/timespan`; referenced nodes (inputs, outputs, software, project, next step) are described in the same graph with their `type`. The time-span with begin and end as full `xsd:dateTime` with offset is this skill's convention; the shape does not require it. Evidence for the dates: [`../timestamps-and-urls.md`](../timestamps-and-urls.md). Every rule in full: [`../common.md`](../common.md).
