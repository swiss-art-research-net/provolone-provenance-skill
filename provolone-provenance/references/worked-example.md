# Worked example: a prediction step and one status

Read this when you want to see how the pieces look together in JSON-LD and in RDF; it is not needed to write a step (the step and status files have the field tables). The data is trimmed from GRP (Name and description nodes are omitted, and the referenced nodes are not repeated; a real file describes them, and the shapes require their Name, Identifier and description). Context as in [`output.md`](output.md#json-ld-contexts), with the `ex`, `classification_type` and `provoc` prefixes of the local context.

Every concept is a typed node (`"type": "Type"`): a bare `"classified_as": "provoc:Prediction"` fails validation with "Value does not have class crm:E55_Type". Every embedded reference carries its `type`.

```json
[
  {
    "id": "ex:digitalreading/prediction",
    "type": "DigitalReading",
    "_label": "GRP Image Classification Prediction",
    "classified_as": {
      "id": "provoc:Prediction",
      "type": "Type",
      "_label": "Prediction"
    },
    "part_of": {
      "id": "ex:project/sari-image-classification",
      "type": "Project"
    },
    "timespan": {
      "id": "ex:digitalreading/prediction/timespan",
      "type": "TimeSpan",
      "begin_of_the_begin": "2026-02-13T10:47:26+01:00",
      "end_of_the_end": "2026-03-24T10:14:33+01:00"
    },
    "model": {
      "id": "ex:digitalobject/model/yolo11n-cls-grp",
      "type": "DigitalObject"
    },
    "code": {
      "id": "ex:software/run-dataset-classification-script",
      "type": "Software"
    },
    "input": {
      "id": "ex:digitalobject/dataset/clip-data-images",
      "type": "DigitalObject"
    },
    "output": {
      "id": "ex:digitalobject/predictions-test-csv",
      "type": "DigitalObject"
    }
  },
  {
    "id": "ex:classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10",
    "type": "aaao:ZE4_Classificatory_Status",
    "has_target": {
      "id": "https://resource.gta.arch.ethz.ch/digitalobject/286326",
      "type": "DigitalObject"
    },
    "classified_as": {
      "id": "classification_type:machine-produced-document",
      "type": "Type",
      "_label": "machine-produced document"
    },
    "is_produced_by": {
      "id": "ex:digitalreading/prediction",
      "type": "DigitalReading"
    },
    "timespan": {
      "id": "ex:classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10/timespan",
      "type": "TimeSpan",
      "begin_of_the_begin": "2026-02-13T10:47:26+01:00",
      "end_of_the_end": "2026-03-24T10:14:33+01:00"
    },
    "confidence": {
      "id": "ex:classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10/confidence",
      "type": "Dimension",
      "value": 0.9973
    }
  }
]
```

The same data in Turtle, as rdflib produces it (33 triples; the typed concept and reference nodes add the `a …` lines; `@base` shortens the project IRIs):

```turtle
@base <https://resource.swissartresearch.net/sari-image-classification/> .
@prefix aaao: <https://ontology.swissartresearch.net/aaao/> .
@prefix classification_type: <https://resource.swissartresearch.net/type/classification/> .
@prefix crm: <http://www.cidoc-crm.org/cidoc-crm/> .
@prefix crmdig: <http://www.ics.forth.gr/isl/CRMdig/> .
@prefix crmpe: <http://parthenos.d4science.org/CRMext/CRMpe.rdfs/> .
@prefix provoc: <https://vocabulary.swissartresearch.net/provolone/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

<classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10> a aaao:ZE4_Classificatory_Status ;
    crm:P4_has_time-span <classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10/timespan> ;
    aaao:ZP11_has_classificatory_subject <https://resource.gta.arch.ethz.ch/digitalobject/286326> ;
    aaao:ZP122_has_ascribed_dimension <classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10/confidence> ;
    aaao:ZP12_ascribes_classification classification_type:machine-produced-document ;
    aaao:ZP42i_was_intentionally_initiated_by <digitalreading/prediction> .

<https://resource.gta.arch.ethz.ch/digitalobject/286326> a crmdig:D1_Digital_Object .

<classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10/confidence> a crm:E54_Dimension ;
    crm:P90_has_value 9.973e-01 .

<classificatorystatus/0000b5716da804138d730e6e937a184144c7ff10/timespan> a crm:E52_Time-Span ;
    crm:P82a_begin_of_the_begin "2026-02-13T10:47:26+01:00"^^xsd:dateTime ;
    crm:P82b_end_of_the_end "2026-03-24T10:14:33+01:00"^^xsd:dateTime .

<digitalobject/dataset/clip-data-images> a crmdig:D1_Digital_Object .

<digitalobject/model/yolo11n-cls-grp> a crmdig:D1_Digital_Object .

<digitalobject/predictions-test-csv> a crmdig:D1_Digital_Object .

<digitalreading/prediction> a aaao:ZE17_Digital_Reading ;
    rdfs:label "GRP Image Classification Prediction" ;
    crm:P2_has_type provoc:Prediction ;
    crm:P4_has_time-span <digitalreading/prediction/timespan> ;
    crm:P9i_forms_part_of <project/sari-image-classification> ;
    crmdig:L10_had_input <digitalobject/dataset/clip-data-images>,
        <digitalobject/model/yolo11n-cls-grp> ;
    crmdig:L11_had_output <digitalobject/predictions-test-csv> ;
    crmdig:L23_used_software_or_firmware <software/run-dataset-classification-script> .

<digitalreading/prediction/timespan> a crm:E52_Time-Span ;
    crm:P82a_begin_of_the_begin "2026-02-13T10:47:26+01:00"^^xsd:dateTime ;
    crm:P82b_end_of_the_end "2026-03-24T10:14:33+01:00"^^xsd:dateTime .

<project/sari-image-classification> a crmpe:PE35_Project .

<software/run-dataset-classification-script> a crmdig:D14_Software .

classification_type:machine-produced-document a crm:E55_Type ;
    rdfs:label "machine-produced document" .

provoc:Prediction a crm:E55_Type ;
    rdfs:label "Prediction" .
```

Note how `model` and `input` both became `crmdig:L10_had_input`, and how `classified_as` became `crm:P2_has_type` on the step but `aaao:ZP12_ascribes_classification` on the status.
