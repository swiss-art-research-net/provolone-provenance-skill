# PROVOLONE validation

Validate PROVOLONE metadata with the SHACL shapes in `../shapes/`. Shapes are organised by PROVOLONE layer; add or move NodeShapes into the module file that matches the model you are constraining.

## Shape files

| File | Layer | Target classes (RDF) | JSON-LD `type` |
| --- | --- | --- | --- |
| `shapes/generic-entities.shapes.ttl` | 1 — entities | `crmpe:PE35_Project`, `crmdig:D1_Digital_Object`, `crmdig:D14_Software` | `Project`, `DigitalObject`, `Software` |
| `shapes/pipeline-steps.shapes.ttl` | 2 — steps | `aaao:ZE17_Digital_Reading`, `crmdig:D7_Digital_Machine_Event` | `DigitalReading`, `DigitalMachineEvent` |
| `shapes/propositional-statuses.shapes.ttl` | 3 — statuses | `aaao:ZE4_Classificatory_Status`, `aaao:ZE12_Referential_Status`, `aaao:ZE14_Similarity_Status`, `aaao:ZE60_Event_Locative_Status` | `aaao:ZE4_Classificatory_Status`, … |

`shapes/provolone.shapes.ttl` is the ontology header and default entry point. **`scripts/validate.py` loads every `*.ttl` file in `shapes/`**, so you can keep shapes split across modules or merge them into one file.

### Adding your shapes

1. Copy existing NodeShapes into the matching module file (or into `provolone.shapes.ttl`).
2. Set `sh:targetClass` to the RDF class, not the JSON-LD alias (e.g. `aaao:ZE17_Digital_Reading`, not `DigitalReading`).
3. Constrain PROVOLONE JSON-LD terms using the RDF properties from [provolone-context.jsonld](https://docs.swissartresearch.net/ordea-report/provolone-context.jsonld) (`part_of`, `input`, `has_dependency`, `confidence`, …).
4. Run validation (below) against a sample document before committing shape changes.

## Required ontologies

SHACL validation needs the class and property definitions from:

| Prefix | Ontology |
| --- | --- |
| `crm:` | CIDOC-CRM |
| `crmdig:` | CRMdig |
| `aaao:` | AAAo |
| `crmpe:` | CRMpe (Project) |
| `la:` | Linked Art |

`scripts/validate.py` fetches these over HTTP when `--online-ontologies` is set (default). For offline use, pass local ontology files with `--ontology path/to/file.ttl` (repeatable).

## Running validation

### JSON-LD input

Expand JSON-LD to RDF first, then validate:

```bash
pip install -r scripts/requirements.txt

# JSON-LD → Turtle (requires rdflib-jsonld or similar; pyshacl can also ingest via rdflib)
python scripts/validate.py path/to/provenance.jsonld
```

### Turtle / TriG input

```bash
python scripts/validate.py path/to/provenance.ttl
python scripts/validate.py path/to/provenance.trig
```

### Options

```bash
python scripts/validate.py --help

# Custom shapes directory or single file
python scripts/validate.py --shapes shapes/pipeline-steps.shapes.ttl data.ttl

# Write SHACL report to a file
python scripts/validate.py --report report.ttl data.jsonld

# Offline: supply local ontology files
python scripts/validate.py --no-online-ontologies \
  --ontology vendor/cidoc-crm.ttl \
  --ontology vendor/crmdig.ttl \
  data.ttl
```

Exit code `0` = conforms; `1` = violations or parse error.

## Interpreting reports

When validation fails:

1. Read `sh:resultMessage` and `sh:resultPath` for each `sh:ValidationResult`.
2. Map the path back to the JSON-LD field via the PROVOLONE context (e.g. `aaao:ZP11_has_classificatory_subject` → `has_target`).
3. Fix the data to match the template in `creation.md`, not by weakening the shape unless the shape is wrong.
4. Re-run validation until clean.

### Common violations

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Missing `sh:targetClass` match | Wrong `type` / RDF class | Use `DigitalReading` for `ZE17`, `DigitalMachineEvent` for `D7` |
| `confidence` datatype error | Score encoded as string | Use numeric `value` on a `Dimension` node |
| `has_dependency` cardinality | Step chain not linked | Add `has_dependency` to the preceding step |
| `part_of` missing | Step not tied to project | Link step to `Project` via `part_of` |
| PROV-O terms present | Wrong modelling approach | Replace `prov:*` with CRM/CRMdig/AAAo equivalents |

## Partial coverage

PROVOLONE shapes **do not prove semantic correctness** — only structural conformance to the shapes you maintain.

Gaps to expect:

- ORDEA recipes still mark some models as WIP (data analysis, similarity, segmentation, geo-referencing, colour-scheme).
- Shapes may not cover every optional field in the recipes.
- Shapes cannot verify that IRIs resolve or that class labels match a project taxonomy.

When shapes pass, optionally run complementary checks:

- SPARQL: every `Classificatory Status` has `is_produced_by` pointing to a `DigitalReading` with `classified_as` `provoc:Prediction`.
- SPARQL: no `prov:*` triples in the graph.
- Manual: spot-check IRIs against project URI templates in `output.md`.

Do not treat a clean SHACL report as sufficient when the user asked for semantic review — report what the shapes actually cover.
