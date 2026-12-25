# Data transformation step

Shape PROM.5 · class `D7` · type `provoc:Transformation` · example [`data-transformation-step.jsonld`](../../examples/recipes/data-transformation-step.jsonld) (validated). Converts or moves data without a claim about its content (format conversion, download, serialisation). If the output makes a claim about the input, it is a `ZE17` step instead.

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Name | LAF.6 | `identified_by` (`Name`) | ★ |
| Description | LAF.15 | `referred_to_by` | provide one (the shape PROM.5 does not require it, but a `D7` node is also checked by PROM.3, which does: [pletka#3](https://github.com/swiss-art-research-net/pletka/issues/3)) |
| Type | LAF.11 | `classified_as` (`provoc:Transformation`) | |
| Task (optional) | | a **second** `classified_as`: a task concept from the SARI `Tasks` branch (e.g. `provoc:NamedEntityRecognition`) or the user's task vocabulary | |
| Timestamp begin / end | LAF.25 / LAF.26 | `timespan` → `begin_of_the_begin` / `end_of_the_end` | |
| Part of project | LAF.42 | `part_of` (a `Project` node with its `type`) | |
| Dependency (the subsequent step) | PROF.3 | `has_dependency` (a step node with its `type`) | |
| Input / output / log file | SEMF.35 / SEMF.34 / PROF.1 | `input` / `output` / `crmdig:L24_created_logfile`¹ | |
| Code (software) | SEMF.133 | `code` | |
| Service or API | PROF.20 | `crmpe:PP61_used_service` | |
| Annotator | LAF.21 | `crm:P14_carried_out_by` | |

¹ `log_file` is not in the shared contexts and is dropped silently; use the prefixed property.

Name ★ is the only field PROM.5 requires.

## Ids and dates

Step id `{base}digitalmachineevent/{step-slug}` (slug from the step name, lowercase, hyphens); child nodes `<step-id>/name`, `<step-id>/description`, `<step-id>/timespan`; referenced nodes (inputs, outputs, software, project, next step) are described in the same graph with their `type`. The time-span with begin and end as full `xsd:dateTime` with offset is this skill's convention; the shape does not require it. Evidence for the dates: [`../timestamps-and-urls.md`](../timestamps-and-urls.md). Every rule in full: [`../common.md`](../common.md). YAML builder: `kind: digital_machine_event`, `type: provoc:Transformation`.
