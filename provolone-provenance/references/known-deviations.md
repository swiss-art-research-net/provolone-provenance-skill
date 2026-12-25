# Known deviations between the shapes and the recipes

Read this when a validation report is surprising. Each row is an open issue in Pletka; the manifest and `scripts/check_examples.py` track them, and they should disappear from here when the issue is fixed.

| Issue | Effect | What the examples do |
| --- | --- | --- |
| [pletka#5](https://github.com/swiss-art-research-net/pletka/issues/5) | PROM.10, 11, 13, 18 and 19 are wrapped in `sh:or([sh:not identity] body)`. A status without its switch relation is skipped, so the `minCount` on that relation never fires, and failures inside the body are reported only as one opaque `sh:or` violation. | The examples state the relation. The check script fails an example whose shape would be skipped. |
| [pletka#6](https://github.com/swiss-art-research-net/pletka/issues/6) | The score `Dimension` (SRDC.5) only accepts AAT 300266036 as its type, but `vocabulary.md` says to use `provoc:ConfidenceScore` / `SimilarityScore`. | Classification leaves the Dimension untyped. Similarity keeps `provoc:SimilarityScore` and is a recorded known violation. |
| [pletka#1](https://github.com/swiss-art-research-net/pletka/issues/1) | Software targets `D1_Digital_Object`, so PROM.7 also applies to it. | Software is described with Name, Identifier and description. |
| [pletka#3](https://github.com/swiss-art-research-net/pletka/issues/3) | No discriminator between step kinds: every `ZE17` node is checked by PROM.2 and PROM.4, every `D7` node by PROM.3 and PROM.5. | Every step has Name and description. |
| [pletka#4](https://github.com/swiss-art-research-net/pletka/issues/4) | Model and input of a prediction share one property. | The model node is described so it can be told apart. |
| [pletka#2](https://github.com/swiss-art-research-net/pletka/issues/2) | A project's URL cannot be an `Identifier` (the shape only allows names). | The URL is a Digital Reference (`PC67_refers_to`). |

## Switch relations (pletka#5)

When a violation is reported only as an opaque `sh:or` on a status, open **only** the shape file of that status (the one the report names) and read only that shape. Otherwise do not read `shapes/`: the field tables in [`steps/`](steps/), [`statuses/`](statuses/) and [`entities.md`](entities.md) list every required property. Check that the status carries its switch relation (classification `ZP13`, similarity `ZP45`, segmentation `ZP37`, locative `ZP119`).

## Score type

A score is an `E54` Dimension: `value` ★ (numeric, exactly one) and `unit` ★ (an `E58` Measurement Unit, exactly one). Until #6 is fixed, a confidence or similarity score typed with the vocabulary concept does not validate. Follow the user's choice: the vocabulary concept (accepting the known violation, as the similarity example does) or an untyped Dimension (as the classification example does). Say which one you used.
