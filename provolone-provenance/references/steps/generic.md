# Generic pipeline step

For a step with no recipe (OCR, named-entity recognition, a new kind of output) and as the common core of PROM.2 to PROM.6. No example and no dedicated shape. Choose `D7` or `ZE17` with the key decision rule in `SKILL.md`, then use the type that fits best ([`../vocabulary.md`](../vocabulary.md)). Read [Undocumented pipelines and steps](../../SKILL.md#undocumented-pipelines-and-steps) first.

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Name | LAF.6 | `identified_by` (`Name`) | ★ |
| Description | LAF.15 | `referred_to_by` | ★ for labelling, training, prediction; not in the shapes for transformation and analysis |
| Type | LAF.11 | `classified_as` (`provoc:` step type) | |
| Task (optional) | | a **second** `classified_as`: a task concept from the SARI `Tasks` branch (e.g. `provoc:NamedEntityRecognition`) or the user's task vocabulary | |
| Timestamp begin / end | LAF.25 / LAF.26 | `timespan` → `begin_of_the_begin` / `end_of_the_end` | |
| Part of project | LAF.42 | `part_of` (a `Project` node with its `type`) | |
| Dependency (the subsequent step) | PROF.3 | `has_dependency` (a step node with its `type`) | |
| Input / output / log file | SEMF.35 / SEMF.34 / PROF.1 | `input` / `output` / `crmdig:L24_created_logfile`¹ | |
| Code (software) | SEMF.133 | `code` | |
| Service or API | PROF.20 | `crmpe:PP61_used_service` | |
| Annotator | LAF.21 | `crm:P14_carried_out_by` | |

¹ `log_file` is not in the shared contexts and is dropped silently; use the prefixed property.

## Ids and dates

Same as the specific steps: `{base}digitalreading/{step-slug}` or `{base}digitalmachineevent/{step-slug}`, child nodes `/name`, `/description`, `/timespan`; the time-span is this skill's convention. See [`../common.md`](../common.md). Specific steps: [labelling](labelling.md), [model training](model-training.md), [prediction](prediction.md), [data transformation](data-transformation.md), [data analysis](data-analysis.md).
