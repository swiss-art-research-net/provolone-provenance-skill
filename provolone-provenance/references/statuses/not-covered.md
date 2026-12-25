# Not covered: geo-referencing and colour-scheme extraction

Neither has a validated recipe. Tell the user, model the step with [`../steps/generic.md`](../steps/generic.md), and follow [Undocumented pipelines and steps](../../SKILL.md#undocumented-pipelines-and-steps): do not stretch the closest status.

## Image geo-referencing

No recipe (both docs sections are TODO). Shapes exist: PROM.13 (`ZE60`, place of creation, switch `ZP119` = `crm:P94_has_created`) and PROM.18 (`ZE12`, generic, switch `ZP37` = `crm:P67_refers_to`, the same switch as PROM.19). Required by the shapes if you model it anyway: PROM.13: ascribed relation `ZP119` (= `crm:P94_has_created`) ★. PROM.18: referenced place `ZP36` ★ and reference relation `ZP37` (= `crm:P67_refers_to`) ★. Treat as not covered: use the fallback.

## Colour scheme extraction

No recipe and no shape. Not covered: use the fallback.
