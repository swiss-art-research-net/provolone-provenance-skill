# Image segmentation

Shape PROM.19 · class `aaao:ZE12_Referential_Status` · example [`image-segmentation.jsonld`](../../examples/recipes/image-segmentation.jsonld) (validated). What a segment of an object refers to.

The shared context has no aliases for `ZE12`: write the properties with the `aaao:` prefix, and do not reuse `has_target`.

| Field | Pletka id | JSON-LD key | Required |
| --- | --- | --- | --- |
| Reference relation | PROF.29 | `aaao:ZP37_ascribes_referential_relation` = `crm:P67_refers_to` | ★ and the switch |
| Referenced classification | PROF.31 | `aaao:ZP36_ascribes_referent` (a `Type`) | ★ |
| Source (the docs recipe calls it Target) | PROF.27 | `aaao:ZP35_has_referential_subject` | |
| Reference relation mode | PROF.30 | `aaao:ZP38_ascribes_referential_mode` | |
| Confidence score | PROF.2 | `aaao:ZP122_has_ascribed_dimension`: `value` ★ numeric, `unit` ★ (an `E58`, e.g. QUDT `UNITLESS`) | |
| Timestamp | LAF.25 | `timespan` | |
| Is produced by | PROF.7 | `is_produced_by` (`aaao:ZP42i_was_intentionally_initiated_by`) | |

## Ids, dates and links

Status id `{base}referentialstatus/{hash}`, the hash of `{step IRI}` and the defining values (source, referent) in an order you document (BLAKE2b, 20-byte digest, 40 hex characters; algorithm and reuse of an existing per-item hash in [`../status-ids.md`](../status-ids.md)). Child nodes `<status-id>/timespan` and `<status-id>/confidence`. The time-span (begin and end, full `xsd:dateTime` with offset) is this skill's convention; dates: [`../timestamps-and-urls.md`](../timestamps-and-urls.md). The producing step (`is_produced_by`) is a [`../steps/prediction.md`](../steps/prediction.md) `ZE17` node described in the graph with its Name and description. Every rule in full: [`../common.md`](../common.md). A status without its switch relation is skipped by the shape and fails silently: [`../known-deviations.md`](../known-deviations.md#switch-relations-pletka5).
