# PROVOLONE validation

Validate PROVOLONE metadata with the SHACL shapes in `../shapes/`. The shapes are the PROVOLONE models downloaded from Pletka; do not edit them by hand.

## Shape files

`shapes/` holds 18 `*.shacl.ttl` files, one per Pletka model group, downloaded from Pletka. Each has the NodeShape(s) of the model (with its `sh:targetClass`) and the shapes of the nested nodes it references. **`scripts/validate.py` loads every `*.ttl` file in `shapes/`.**

| Group | Files |
| --- | --- |
| Entities | `Digital Object`, `Group`, `Person`, `Place`, `Project`, `Service`, `Software` |
| Pipeline steps | `Digital Reading - Data Analysis`, `- Data Transformation`, `- Labeling`, `- Model Training`, `- Prediction` |
| Enrichments (propositional statuses) | `Enrichment - Classification`, `- Similarity`, `- GeoReferencing - Creation Place`, `- GeoReferencing - Generic`, `- Image Segmentation - by Referent Classification`, `- Attributed Dimension` |

Shape IRIs follow the Pletka model ids (`<shapes/PROM.10>`, nested nodes `<shapes/SRDC.5>`). A `#` comment at the top of a file lists shapes whose alternative branches cannot be told apart by class or fixed value.

Constraints are on RDF classes and properties, not JSON-LD aliases (e.g. `aaao:ZE17_Digital_Reading`, not `DigitalReading`). The JSON-LD terms come from [provolone-context.jsonld](https://docs.swissartresearch.net/ordea-report/provolone-context.jsonld). Run validation (below) against a sample document before committing new shapes.

## Required ontologies

SHACL validation needs the class and property definitions from:

| Prefix | Ontology |
| --- | --- |
| `crm:` | CIDOC-CRM |
| `crmdig:` | CRMdig |
| `aaao:` | AAAo |
| `crmpe:` | CRMpe (Project) |
| `la:` | Linked Art |

Run `python scripts/validate.py --no-online-ontologies <file>` to validate fully offline. Nothing is fetched: the JSON-LD contexts (`scripts/contexts/`) and the class hierarchy (`scripts/data/subclass-axioms.ttl`) are bundled. The subclass axioms are **always loaded**, with or without `--ontology`: without them nodes typed only with a subclass (a `D14` software node, a `ZE17` step) fail the class checks of the shapes, and conforming data is reported as invalid. The full ontologies are only fetched over HTTP when `--online-ontologies` is set (the default); pass your own copies with `--ontology path/to/file.ttl` (repeatable) to add to the bundled axioms.

If `pyshacl` or `rdflib` is missing, `validate.py` exits with code 2 and prints the install command (`python -m pip install -r scripts/requirements.txt`).

## Running validation

### JSON-LD input

The script expands JSON-LD to RDF itself, using the pinned copies of the two standard contexts (Linked Art and the PROVOLONE context). A context IRI that is not pinned is fetched over HTTP, so a project-specific remote context needs network access or an inline `@context`.

```bash
pip install -r scripts/requirements.txt

# Contexts are read from scripts/contexts/ (arrays of nodes and documents without @context also work)
python scripts/validate.py --no-online-ontologies path/to/provenance.jsonld
```

### Turtle / TriG input

```bash
python scripts/validate.py path/to/provenance.ttl
python scripts/validate.py path/to/provenance.trig
```

For TriG, `validate.py` validates the union of all named graphs. Report violations by node, not by graph: SHACL results do not name the source graph. See [`output.md`](output.md#trig-named-graphs).

### Options

```bash
python scripts/validate.py --help

# Custom shapes directory or single file
python scripts/validate.py --shapes "shapes/Project.shacl.ttl" data.ttl

# Write SHACL report to a file
python scripts/validate.py --report report.ttl data.jsonld

# Offline, with extra local ontology files (the bundled axioms are always added)
python scripts/validate.py --no-online-ontologies \
  --ontology vendor/cidoc-crm.ttl \
  --ontology vendor/crmdig.ttl \
  data.ttl
```

Exit code `0` = conforms; `1` = violations or parse error; `2` = missing Python dependency.

## Interpreting reports

When validation fails:

1. Read `sh:resultMessage` and `sh:resultPath` for each `sh:ValidationResult`.
2. Map the path back to the JSON-LD field via the PROVOLONE context (e.g. `aaao:ZP11_has_classificatory_subject` → `has_target`).
3. Fix the data to match the template in the step, status or entity file ([`coverage.md`](coverage.md)), not by weakening the shape unless the shape is wrong.
4. Re-run validation until clean.

### Common violations

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Missing `sh:targetClass` match | Wrong `type` / RDF class | Use `DigitalReading` for `ZE17`, `DigitalMachineEvent` for `D7` |
| `confidence` datatype error | Score encoded as string | Use numeric `value` on a `Dimension` node |
| `has_dependency` cardinality | Step chain not linked | Add `has_dependency` to the preceding step |
| `part_of` missing | Step not tied to project | Link step to `Project` via `part_of` |
| PROV-O terms present | Wrong modelling approach | Replace `prov:*` with CRM/CRMdig/AAAo equivalents |
| `P82a`/`P82b` on a step or status | Dates placed directly on the event (ORDEA JSON style) | Wrap them in a `timespan` node — see `timestamps-and-urls.md` |
| `file://` IRIs | Local paths used as IRIs | Use Digital Object URIs for `has_target`; add URL identifiers elsewhere |

## Partial coverage

PROVOLONE shapes **do not prove semantic correctness** — only structural conformance to the shapes you maintain.

Gaps to expect:

- ORDEA recipes still mark some models as WIP (data analysis, similarity, segmentation, geo-referencing, colour-scheme).
- Shapes may not cover every optional field in the recipes.
- Shapes cannot verify that IRIs resolve or that class labels match a project taxonomy.

Do not treat a clean SHACL report as sufficient when the user asked for semantic review — report what the shapes actually cover.

## Complementary SPARQL checks

Run these on the **serialised RDF** (not just the JSON-LD) when shapes pass. Each query should return no rows.

```sparql
PREFIX crm:    <http://www.cidoc-crm.org/cidoc-crm/>
PREFIX crmdig: <http://www.ics.forth.gr/isl/CRMdig/>
PREFIX aaao:   <https://ontology.swissartresearch.net/aaao/>

# Steps and assertions without a time-span
SELECT ?node WHERE {
  VALUES ?class { aaao:ZE17_Digital_Reading crmdig:D7_Digital_Machine_Event
                  aaao:ZE4_Classificatory_Status aaao:ZE12_Referential_Status
                  aaao:ZE14_Similarity_Status aaao:ZE60_Evental_Locative_Status }
  ?node a ?class .
  FILTER NOT EXISTS { ?node crm:P4_has_time-span ?ts }
}
```

```sparql
# Dates attached directly to something other than an E52 Time-Span,
# untyped or missing a timezone, or begin after end
PREFIX crm: <http://www.cidoc-crm.org/cidoc-crm/>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?node ?problem WHERE {
  {
    ?node crm:P82a_begin_of_the_begin|crm:P82b_end_of_the_end ?d .
    FILTER NOT EXISTS { ?node a crm:E52_Time-Span }
    BIND("date not on a time-span" AS ?problem)
  } UNION {
    ?node crm:P82a_begin_of_the_begin|crm:P82b_end_of_the_end ?d .
    FILTER(datatype(?d) != xsd:dateTime || tz(?d) = "")
    BIND("not xsd:dateTime with offset" AS ?problem)
  } UNION {
    ?node crm:P82a_begin_of_the_begin ?b ; crm:P82b_end_of_the_end ?e .
    FILTER(?b > ?e)
    BIND("begin after end" AS ?problem)
  }
}
```

```sparql
# file:// IRIs and PROV-O terms
SELECT DISTINCT ?term WHERE {
  { ?term ?p ?o } UNION { ?s ?term ?o } UNION { ?s ?p ?term }
  FILTER(isIRI(?term) && (STRSTARTS(STR(?term), "file:")
                          || STRSTARTS(STR(?term), "http://www.w3.org/ns/prov#")))
}
```

Also check, outside SPARQL or by hand:

- Every `Classificatory Status` has `is_produced_by` pointing to a `DigitalReading` classified as `provoc:Prediction`.
- Step time-spans follow dependency order (e.g. training ends before prediction begins).
- Every local `D1_Digital_Object` / `D14_Software` has a URL identifier, or is a listed exception.
- Every URL returns HTTP 200; mark bot-protected hosts (e.g. Roboflow) for a manual browser check.
- IRIs match the project URI templates in [`common.md`](common.md).
