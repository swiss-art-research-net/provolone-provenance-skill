# Timestamps and online URLs

Two recurring tasks: dating steps and assertions, and pointing at resources online instead of local files. Use this in Phase 1 (finding evidence) and Phase 2 (modelling). Examples come from the GRP image classification pipeline ([`examples/grp-image-classification-questionnaire.md`](../examples/grp-image-classification-questionnaire.md)); see [issue #1](https://github.com/swiss-art-research-net/grp-image-classification/issues/1) and [issue #3](https://github.com/swiss-art-research-net/grp-image-classification/issues/3) of that repository for the original work.

---

## Timestamps

### What gets a timestamp

- Every pipeline step (`DigitalReading`, `DigitalMachineEvent`): a begin **and** an end.
- Every assertion a step produces (each `ZE4` / `ZE12` / `ZE14` / `ZE60` instance).

### How to model it

Use a time-span node: `crm:P4_has_time-span` → `crm:E52_Time-Span`, serialised with the Linked Art `timespan` shape.

```json
"timespan": {
  "id": "ex:digitalreading/prediction/timespan",
  "type": "TimeSpan",
  "begin_of_the_begin": "2026-02-13T10:47:26+01:00",
  "end_of_the_end": "2026-03-24T10:14:33+01:00"
}
```

- Do **not** put `begin_of_the_begin` / `end_of_the_end` directly on the step. The ORDEA recipes' JSON examples do this, which attaches `crm:P82a` to the event itself and is not valid CIDOC-CRM. The recipes' Turtle examples use the time-span form, so follow those.
- Give each time-span the id `<parent-id>/timespan`.
- Always write a full `xsd:dateTime` with a timezone offset.

### Where to find the evidence

Use the most direct source available, in this order:

1. **Timestamps the tool logged itself**: run logs, or per-item timestamps in output files.
2. **Metadata embedded in artifacts.** Ultralytics checkpoints store a save `date` inside the `.pt` archive: `unzip -p model.pt '*/data.pkl' | strings | grep -A1 '^date$'`. `last.pt` gives the end of training; `best.pt` is saved at the best epoch; an exported or copied model has its own later date.
3. **Elapsed time plus an anchor.** If a log records cumulative seconds (Ultralytics `results.csv` has a `time` column), start = anchor − elapsed. GRP: 10:34:24 − 1517.9 s ≈ 10:09:06.
4. **Platform metadata**: dataset export dates, project creation dates, job histories (Roboflow, Hugging Face, …).
5. **Version control.** The first commit that added an *output* is an upper bound on when it was produced: `git log --diff-filter=A -- path/to/output`. A commit that adds a *script* dates the **code, not the run**: the script may have been run before the commit, long after it, or several times. Use a script's commit only to show that the code existed by then, never as the date of a run.
6. **File modification times, last resort only.** Copying, cloning and unzipping reset them. If many unrelated files share the same mtime, it is probably the copy time and a poor candidate for the run date. (In GRP, every file showed `2026-03-24 10:18:37`.) Weak does not mean ignorable: see [When sources disagree](#when-sources-disagree) before dropping one.

### When sources disagree

File mtimes, commit dates, log lines and embedded metadata often give different dates for the same step. Do not silently pick one. **Record every candidate** in the questionnaire (section 6B of [`capture-intent.md`](capture-intent.md)): its value, its source (file path or commit), what it measures (run, copy, commit, export), and why you chose it or set it aside. Include the weak ones. In one observed run the file mtimes, which probably showed the real run date, were dropped from the notes and the run was dated from commits.

Then choose the value for the graph with the evidence ranking above, state in the questionnaire that it is a choice, and keep the rejected candidates listed. If the candidates differ by more than the step could plausibly last, put the question to the user in the single round of questions (see [Ask everything at once](capture-intent.md#ask-everything-at-once)).

### Uncertain times: use outer bounds

`begin_of_the_begin` and `end_of_the_end` mean the earliest and latest possible moments, so they suit uncertain intervals. Set begin to the earliest moment the step could have started (e.g. when its required input existed). Set end to the latest moment it could have finished (e.g. the output's first commit). Don't invent precision, and don't set begin equal to end unless the event really was instantaneous.

### Timezones

Embedded dates are often naive local time. Add the offset for the place and date of the run, minding daylight saving time (Zurich: `+01:00` in winter, `+02:00` in summer), and record that this was an assumption.

### Assertions without their own timestamps

If outputs (e.g. prediction rows) carry no per-item times, give each assertion a copy of the producing step's time-span with its own id `<assertion-id>/timespan`. Don't leave assertions undated. Generator scripts should read that time-span from the template so there is one source of truth. Recommend per-item timestamp logging for future runs.

### Document the derivation

For each timestamp, record in the questionnaire (or a `referred_to_by` description) its value, its source (file or commit), how it was derived, and any assumptions (timezone, outer bounds), together with the candidates that were not used ([When sources disagree](#when-sources-disagree)).

---

## Online URLs instead of local files

### Two different cases

| Case | What to do |
| --- | --- |
| **Resources describing the pipeline**: software, notebooks, models, datasets, logs, output files | Keep the local-path identifier and **add** a URL identifier next to it. |
| **Subjects of assertions** (`has_target`) | **Replace** the node's IRI with the authoritative URI of the digital object. |

Never use `file://` IRIs. Nobody else can resolve them, and they leak personal machine paths (`file:///Users/<name>/…`).

### URL identifier pattern

Use the project's existing URL identifier pattern, with the stable id `<node-id>/url`:

```json
{
  "id": "ex:software/train-yolo-notebook/url",
  "type": "Identifier",
  "content": "https://github.com/<org>/<repo>/blob/<commit-sha>/notebooks/train.ipynb",
  "classified_as": {
    "id": "https://vocab.getty.edu/aat/300404630",
    "type": "Type",
    "_label": "URL"
  }
}
```

### Choosing the URL

Prefer, in this order:

1. A persistent identifier: DOI, Zenodo, Software Heritage ID, Hugging Face model/dataset revision.
2. The official page for the exact version used (e.g. Roboflow `.../dataset/2`, an Ultralytics `releases/download/v8.3.0/...` asset).
3. A repository permalink pinned to a commit (`/blob/<sha>/path`). Check with `git log -- path` that the file at that commit matches the version actually used.
4. A branch link (`/blob/main/path`): avoid. Provenance describes one fixed state, and branches move.

### Resources that are not online

Link to the closest public proxy that still lets someone obtain them, and say so in the description. In GRP, the local image directory links to the tracked index CSV listing each image's IIIF URL and Digital Object URI. If nothing suitable exists (GRP: the skipped-images log), keep the local path only, don't make up a URL, and flag the file as a candidate for publishing.

### Resolving assertion targets

Map local filenames to Digital Object URIs with a lookup table (e.g. `localIdentifier` → `digital_object`). If the table lacks Digital Object URIs, resolve via the IIIF manifest URL with a SPARQL query. If a row has no match, skip it and report it. Never fall back to `file://`.

### Local paths

Keep local-path identifiers relative to the repository root and correct (`data/output/predictions_test.csv`, not `predictions_test.csv`).

---

## Workflow notes

- If the JSON-LD is generated from a template plus scripts, edit the template, not the generated files. Then regenerate everything derived from it and check that the triple count survives the round trip.
- Expect large RDF/XML diffs: rdflib reorders triples on each run, so diff size does not reflect how much content changed.
- Run checks on the serialised RDF, not just the JSON-LD, so context or mapping mistakes show up.

## Checklist

- [ ] Every step and every assertion has `crm:P4_has_time-span`, with `P82a` / `P82b` typed `xsd:dateTime` and carrying an offset.
- [ ] No `P82a` / `P82b` directly on a step or assertion.
- [ ] Begin ≤ end on every time-span; times follow step dependencies (training ends before prediction begins).
- [ ] Each timestamp's source and assumptions are documented, with every disagreeing candidate (mtimes, commits, logs) listed in the questionnaire.
- [ ] No run is dated from the commit that added the script.
- [ ] No `file://` IRIs in the graph.
- [ ] Every local `D1_Digital_Object` and `D14_Software` has a URL identifier, or is listed as an explicit exception.
- [ ] Every URL returns HTTP 200. Some platforms block automated checks (Roboflow sits behind a Cloudflare challenge), so mark those for a manual browser check.

SPARQL versions of the graph checks are in [`validation.md`](validation.md#complementary-sparql-checks).
