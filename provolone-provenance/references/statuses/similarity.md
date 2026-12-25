# Image similarity

Shape PROM.11 · class `aaao:ZE14_Similarity_Status` · example [`image-similarity-detection.jsonld`](../../examples/recipes/image-similarity-detection.jsonld) (validated with one **known violation**, the score type: [`../known-deviations.md`](../known-deviations.md#score-type)). Similarity between two objects.

The shared context has no aliases for `ZE14`: write the properties with the `aaao:` prefix, and do not reuse `has_target` (it means the classificatory subject).

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Similarity relation | PROF.10 | `aaao:ZP45_ascribes_similarity_relation` = `crm:P130_shows_features_of` | ★ and the switch |
| Target | PROF.9 | `aaao:ZP44_ascribes_similarity_target` (exactly 1) | ★ |
| Source | PROF.8 | `aaao:ZP43_has_similarity_subject` | |
| Similarity score | PROF.2 | `aaao:ZP122_has_ascribed_dimension` (max 1): `value` ★ numeric, `unit` ★ (an `E58`, e.g. QUDT `UNITLESS`) | |
| Similarity mode | PROF.11 | `aaao:ZP46_ascribes_similarity_mode` | |
| Timestamp | LAF.25, LAF.26 | `timespan`; if present, both begin and end are required | |
| Is produced by | PROF.7 | `is_produced_by` | |

## Ids, dates and links

Status id `{base}similaritystatus/{hash}`, the hash of `{step IRI}|{target A}|{target B}`, as full IRIs (sort the two targets if similarity is symmetric) (BLAKE2b, 20-byte digest, 40 hex characters; algorithm and reuse of an existing per-item hash in [`../status-ids.md`](../status-ids.md)). Child nodes `<status-id>/timespan` and `<status-id>/confidence`. The time-span (begin and end, full `xsd:dateTime` with offset) is this skill's convention (this shape itself requires begin and end once a time-span exists); dates: [`../timestamps-and-urls.md`](../timestamps-and-urls.md). The producing step (`is_produced_by`) is a [`../steps/prediction.md`](../steps/prediction.md) `ZE17` node described in the graph with its Name and description. Every rule in full: [`../common.md`](../common.md). A status without its switch relation is skipped by the shape and fails silently: [`../known-deviations.md`](../known-deviations.md#switch-relations-pletka5).
