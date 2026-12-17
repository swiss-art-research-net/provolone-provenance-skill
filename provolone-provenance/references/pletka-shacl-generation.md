# Generating SHACL shapes from Pletka

`scripts/pletka_to_shacl.py` turns a Pletka project export (a directory of CSV files) into a single SHACL file, `pletka.shapes.ttl`. It is a maintainer tool: the shapes in `shapes/` are the 18 `*.shacl.ttl` files downloaded from Pletka, not this script's output, and agents and users do not run it. Use it to compare the export with the downloaded shapes. Do not write its output into `shapes/`, because `scripts/validate.py` loads every `*.ttl` file there and would apply both sets. For how to validate, see `validation.md`.

```bash
python scripts/pletka_to_shacl.py path/to/PRO-annotation-export            # write ./pletka.shapes.ttl
python scripts/pletka_to_shacl.py path/to/PRO-annotation-export --check    # exit 1 if ./pletka.shapes.ttl is out of date
```

Options: `--output FILE`, `--target MODEL=CLASS` (repeatable), `--namespace PREFIX=IRI` (repeatable), `--severity violation|warning|info`. The script prints a report of everything it could not turn into a constraint. Errors in the export (unknown model or field, unparsable path, unknown prefix) stop the run without touching the output file.

## Input files

The script finds each file by its suffix (`*-models.csv`, and so on). Exactly one match per suffix must exist in the directory.

| File | Used for | Columns read |
| --- | --- | --- |
| `annotation-models.csv` | One NodeShape per model, with its label, description and scope class (the `sh:targetClass`) | `semantic_id`, `ui_name`, `system_name`, `description`, `ontology_scope` |
| `annotation-fields.csv` | The SHACL path from `ontology_path`, the value type, the referenced models, and the field name and description | `semantic_id`, `ui_name`, `system_name`, `description`, `ontology_path`, `expected_value_type`, `_expected_refs` |
| `annotation-model-field-overrides.csv` | Which fields each model uses, with cardinality, `set_value`, per-model refs and value type, and order | `model_semantic_id`, `field_semantic_id`, `position`, `display_name`, `description`, `collection_name`, `expected_value_type`, `set_value`, `min_occurs`, `max_occurs`, `is_hidden`, `refs` |
| `annotation-ontologies.csv` | Only the `# Ontologies:` line in the header comment of the generated file. It does not affect the shapes. | `ontology_name`, `version` |

Not read:

| File | Why it can be ignored |
| --- | --- |
| `annotation-base-field-overrides.csv` | Project-wide defaults per field. In the PRO export its `refs` equal `_expected_refs` in `annotation-fields.csv`, it sets no value types or `set_value`, and every `is_required` is `false` (the model rows' `min_occurs` decides). Recheck this if a future export differs. |
| `annotation-categories.csv` | Groups fields in the Pletka UI; no constraint content. |
| `annotation-collections.csv`, `annotation-collection-field-overrides.csv` | Empty in the PRO export. This is why the Label, Type, Statement, Timespan and Identifier collection rows cannot be resolved (see Limits). |

The namespace IRIs are not read from `annotation-ontologies.csv`. They come from a built-in table in the script (`crm`, `crmdig`, `aaao`, `crmpe`, `crmsci`, `rdfs`); add or replace entries with `--namespace`. The export lacks the URIs for AAAo, CRMdig and CRMpe ([#2](https://github.com/swiss-art-research-net/provolone-provenance-skill/issues/2)).

## How a row becomes a constraint

Each row of the model overrides that has a field id becomes one property shape on the model's NodeShape. Values in the model row take precedence over the field's.

| Pletka | SHACL |
| --- | --- |
| Model scope class | `sh:targetClass` (see Targets) |
| `ontology_path` `->p1->C1->p2->C2` | `sh:path` as the property sequence `( p1 p2 )`; a single property is used directly. The classes in the path are not constrained, except the last one for Model and Collection values (see the next row). |
| `min_occurs`, `max_occurs` | `sh:minCount`, `sh:maxCount` (omitted when 0 or empty) |
| Value type `Model` or `Collection` | `sh:class` of the scope class of each model in `refs` (`sh:or` when there are several), when all of them are in the export. Otherwise (no refs, or a ref that is not in the export) `sh:class` of the last class of the path, unless that is `crm:E1_CRM_Entity` or `rdfs:Literal`. A model or collection can only narrow the path's class, so the path's class is always a valid minimum. |
| Value type `Concept` or `URI` | `sh:nodeKind sh:IRI` |
| Value type `String` | `sh:nodeKind sh:Literal` |
| Value type `Integer` | `sh:or` over `xsd:integer`, `xsd:decimal`, `xsd:double`, `xsd:float`. Scores such as confidences are decimals, so a strict integer would reject valid data. |
| `set_value` (Concept only) | `sh:hasValue` |
| `display_name`, `description`, `position`, field id | `sh:name`, `sh:description`, `sh:order`, `dcterms:identifier`. The model row's name and description are used; the field's only when the row has none. Field-level descriptions are unreliable in the PRO export ([#1](https://github.com/swiss-art-research-net/provolone-provenance-skill/issues/1)). |
| `is_hidden = true` | The row is skipped |

IRIs: the NodeShape of model `PROM.10` is `provolone:PROM.10`; its property shape for `PROF.4` is `provolone:PROM.10.PROF.4`. Property shapes are named, not blank, so validation reports point at them.

Paths are split on `->` only. Names can contain hyphens (`crm:P4_has_time-span`, `crm:E52_Time-Span`).

## Targets

A model gets `sh:targetClass` set to its scope class only if that class is unique among the models and is not too generic. Otherwise the shape is generated without a target and the report lists it:

| Case | Models in the PRO export | What to do |
| --- | --- | --- |
| Scope class shared by several models | PROM.2 and PROM.4 (ZE17), PROM.3 and PROM.5 (D7), PROM.7 and PROM.17 (D1), PROM.18 and PROM.19 (ZE12) | Pass `--target MODEL=CLASS`, or add a discriminator (a type that tells the models apart) |
| Generic scope class (`crm:E54_Dimension`, listed in `UNTARGETED_SCOPES`) | PROM.14 | Targeting it would validate every dimension, including confidence scores |

## Limits

- **Rows without a field id are not covered.** In the PRO export that is 94 of 144 override rows. They have no ontology path, so the script lists them per model instead of guessing. They include:
  - the step links: Input, Output, Code or Tool, Model, Annotator and Part of Project;
  - the Label, Type, Statement, Timespan and Identifier collections;
  - all fields of Person, Group, Place, Project, Service and Software.

  PROM.7, 8, 9, 16 and 17 therefore have a NodeShape but no property shapes.
- **References to models outside the export** (`SRDC.5` on the dimension fields) are not resolved. These fields are checked against the last class of the path (`crm:E54_Dimension`), which is looser than the linked collection's own class would be.
- **Unused fields** (PROF.14, 15 and 18) are reported and generate nothing.
- **Unverified IRIs.** The CRM and CRMsci terms in the PRO export were checked against the published ontologies. AAAo, CRMdig and CRMpe could not be retrieved, so their terms are unchecked, and their namespaces in the script's built-in table are not confirmed ([#2](https://github.com/swiss-art-research-net/provolone-provenance-skill/issues/2)).

## Open issues

Both are problems in the data in Pletka, not in the script.

- [#1](https://github.com/swiss-art-research-net/provolone-provenance-skill/issues/1): wrong description on PROF.2 (copied from PROF.3), empty descriptions on PROF.14, 21, 22 and 23, and a typo in the PROF.14 name. The generated shapes are not affected, because the script uses the model row's description.
- [#2](https://github.com/swiss-art-research-net/provolone-provenance-skill/issues/2): `annotation-ontologies.csv` has no `ontology_uri` for AAAo, CRMdig, CRMpe and four other ontologies. Once it does, the script should read the namespaces from the export and keep the built-in table only as a fallback.

## Checks run on the generated output (before the downloaded shapes replaced it)

- Validated the 10 `aaao:ZE4_Classificatory_Status` nodes of the GRP sample (`pipeline_provenance_sample.jsonld`) with pyshacl. Everything conforms except the PROM.10 requirement `ZP13 → crm:P2_has_type` (`PROF.21`), which the sample does not state. Removing `ZP12` from one status triggers the expected `minCount` violations on `PROF.5` and `PROF.6`.
- `--check` reports the generated file as up to date after regeneration. It compares the graphs (isomorphism), not the text, so the header date does not matter.

## Regenerating

1. Change the model in Pletka and export the project.
2. Rerun the script and read its report.
3. To update the shipped shapes, download the new `*.shacl.ttl` files from Pletka into `shapes/`, then validate a sample document (`scripts/validate.py`) before committing.
