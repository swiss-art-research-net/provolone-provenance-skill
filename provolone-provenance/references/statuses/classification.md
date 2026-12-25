# Image classification

Shape PROM.10 · class `aaao:ZE4_Classificatory_Status` · example [`image-classification.jsonld`](../../examples/recipes/image-classification.jsonld) (validated). A class label assigned to an object by a prediction step.

**Type-scoped context:** on a node typed `ClassificatoryStatus` or `aaao:ZE4_Classificatory_Status` (use exactly one of these spellings), `classified_as` means `aaao:ZP12_ascribes_classification`, not `crm:P2_has_type`. The class is a typed node `{"id", "type": "Type", "_label"}`; `has_target` always means *classificatory* subject.

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Ascribed relation | PROF.21 | `aaao:ZP13_ascribes_classification_relation` = `crm:P2_has_type` | ★ and the switch |
| Class label URI | PROF.5 | `classified_as` (a `Type` node) | ★ |
| Class label | PROF.6 | `rdfs:label` (`_label`) on the class node | ★ |
| Target | PROF.4 | `has_target` (a Digital Object with Name, Identifier, description; keep its authoritative URI) | |
| Confidence score | PROF.2 | `confidence` (`Dimension`, max 1): `value` ★ numeric, `unit` ★ (an `E58`, e.g. QUDT `UNITLESS`); typing the Dimension: [`../known-deviations.md`](../known-deviations.md#score-type) | |
| Timestamp | LAF.25 | `timespan` | |
| Is produced by | PROF.7 | `is_produced_by` (a `ZE17` step, with Name and description) | |

## Ids, dates and links

Status id `{base}classificatorystatus/{hash}`, the hash of `{step IRI}|{target URI}|{class label IRI}`, as full IRIs (BLAKE2b, 20-byte digest, 40 hex characters; algorithm and reuse of an existing per-item hash in [`../status-ids.md`](../status-ids.md)). Child nodes `<status-id>/timespan` and `<status-id>/confidence`. The time-span (begin and end, full `xsd:dateTime` with offset) is this skill's convention; dates: [`../timestamps-and-urls.md`](../timestamps-and-urls.md). The producing step (`is_produced_by`) is a [`../steps/prediction.md`](../steps/prediction.md) `ZE17` node described in the graph with its Name and description. Every rule in full: [`../common.md`](../common.md). A status without its switch relation is skipped by the shape and fails silently: [`../known-deviations.md`](../known-deviations.md#switch-relations-pletka5).
