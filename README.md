# PROVOLONE Provenance Skill

A portable [Agent Skill](https://agentskills.io/) for creating, serializing, and validating **PROVOLONE** provenance metadata for data processing and enrichment pipelines — especially machine-learning workflows in cultural heritage research.

PROVOLONE is a CIDOC-CRM–based approach (not [PROV-O](https://www.w3.org/TR/prov-o/)) for documenting digital reading pipelines, individual pipeline steps, and the semantics of machine-generated annotations (classifications, similarities, segmentations, geo-references, colour-scheme extractions, and related outputs). It was developed by the [Swiss Art Research Infrastructure (SARI)](https://www.sari.uzh.ch/) as part of the [ORDEA report](https://docs.swissartresearch.net/ordea-report/).

This skill is maintained in the context of the [ARDEAH](https://www.sari.uzh.ch/en/ardeah.html) project (*Advanced Research Data Environment for the Arts and Humanities*), which extends Open Research Data practices for cultural heritage and addresses provenance of ML/AI-generated research data. ARDEAH is funded by [swissuniversities](https://www.swissuniversities.ch/).

The skill follows the open [Agent Skills specification](https://agentskills.io/specification) and works with any compatible agent (Claude Code, OpenCode, Cursor, GitHub Copilot, VS Code, and others). Install the `provolone-provenance/` folder — not the repository root.

## What this skill does

When installed, the skill guides an AI agent through a four-phase workflow:

1. **Capture intent** — questionnaire-driven scoping of pipeline steps, inputs/outputs, software, and prediction types
2. **Create metadata** — templates mapped to CIDOC-CRM, CRMdig, and AAAo classes
3. **Serialize** — JSON-LD, Turtle, or TriG with linked.art and PROVOLONE contexts
4. **Validate** — SHACL conformance checks against bundled shapes

The conceptual model has three layers:

| Layer | What it models | Key classes |
| --- | --- | --- |
| 1 — Entities | Projects, digital objects, software, services | `E*`, `D1`, `D14`, … |
| 2 — Pipeline steps | Labelling, training, prediction, transformation, analysis | `D7 Digital Machine Event`, `ZE17 Digital Reading` |
| 3 — Propositional statuses | Semantic output of a reading step | `ZE4`, `ZE12`, `ZE14`, `ZE60`, … |

## Repository layout

```
provolone-provenance-skill/           # repository root (docs, future CI)
├── README.md
├── LICENSE                           # MIT
├── .github/workflows/recipes.yml     # validate and sync the recipe examples
└── provolone-provenance/             # portable skill — install this folder
    ├── SKILL.md                      # skill entry point
    ├── LICENSE                       # copy, so installed skills carry it
    ├── references/
    │   ├── capture-intent.md         # Phase 1 questionnaire
    │   ├── coverage.md               # what is covered, decision tree, which file for what
    │   ├── entities.md               # project, digital object, software, service, person/group/place
    │   ├── steps/                    # one short self-contained file per step type (+ generic)
    │   ├── statuses/                 # one per status type (classification, similarity, segmentation, not covered)
    │   ├── common.md                 # IRIs, child nodes, dates, step links (canonical rules)
    │   ├── status-ids.md             # hashing status ids (read when needed)
    │   ├── known-deviations.md       # shape/recipe deviations (Pletka issues), score type
    │   ├── worked-example.md         # JSON-LD and Turtle of a prediction step and a status
    │   ├── vocabulary.md             # SARI vocabulary lookup table (generated)
    │   ├── timestamps-and-urls.md    # dating steps/assertions, online URLs
    │   ├── output.md                 # formats, contexts, YAML builder, large outputs
    │   └── validation.md             # SHACL validation guide
    ├── shapes/                       # 18 SHACL shape files (*.shacl.ttl), downloaded from Pletka
    ├── scripts/
    │   ├── validate.py               # CLI validator (offline-capable; also loads pinned contexts)
    │   ├── fetch_vocabulary.py       # builds vocabulary lookup tables
    │   ├── sync_recipes.py           # copies recipe examples from the docs repository
    │   ├── build_provenance.py       # builds JSON-LD / Turtle / TriG from a short YAML file
    │   ├── check_examples.py         # validates the examples against the shapes
    │   ├── contexts/                 # pinned JSON-LD contexts (offline validation)
    │   ├── data/                     # class hierarchy axioms for validation
    │   └── requirements.txt
    └── examples/
        ├── build/pipeline.yml        # input of build_provenance.py (every key)
        ├── grp-image-classification-questionnaire.md
        └── recipes/                  # validated JSON-LD examples + manifest.json
```

## Installing the skill

### With the `skills` CLI

```bash
npx skills@latest add swiss-art-research-net/provolone-provenance-skill
```

This uses the [`skills`](https://skills.sh) CLI (requires Node.js) to install the skill into the agent(s) of your choice.

### Manually

Clone this repository, then symlink or copy the inner `provolone-provenance/` folder into your agent's skills directory. The folder name must stay `provolone-provenance` (it must match the `name` field in `SKILL.md`).

```bash
git clone https://github.com/swiss-art-research-net/provolone-provenance-skill
SKILL_SRC="$(pwd)/provolone-provenance-skill/provolone-provenance"
```

| Agent | Personal (global) | Project (shared via repo) |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/provolone-provenance/` | `.claude/skills/provolone-provenance/` |
| [OpenCode](https://open-code.ai/en/docs/skills) | `~/.config/opencode/skills/provolone-provenance/` | `.opencode/skills/provolone-provenance/` |
| [Cursor](https://cursor.com/docs/context/skills) | `~/.cursor/skills/provolone-provenance/` | `.cursor/skills/provolone-provenance/` |
| Agent Skills (generic) | `~/.agents/skills/provolone-provenance/` | `.agents/skills/provolone-provenance/` |

Example (Claude Code, personal install):

```bash
ln -s "$SKILL_SRC" ~/.claude/skills/provolone-provenance
```

OpenCode also discovers skills in `.claude/skills/` and `.agents/skills/`, so a single project-level install under `.claude/skills/` may work for multiple agents.

Restart your agent after installing so it picks up the new skill.

## Validating metadata

From the skill folder:

```bash
cd provolone-provenance
pip install -r scripts/requirements.txt
python scripts/validate.py --no-online-ontologies path/to/metadata.jsonld
```

The script loads all `shapes/*.ttl` files and reports SHACL violations. With `--no-online-ontologies` it needs no network access: the JSON-LD contexts (`scripts/contexts/`) and the subclass axioms (`scripts/data/subclass-axioms.ttl`, always loaded) are bundled. It exits with the install command if `pyshacl` or `rdflib` is missing. `scripts/build_provenance.py pipeline.yml -o out.jsonld [--format jsonld|turtle|trig] [--check]` builds the entities and steps from a short YAML file (template: `examples/build/pipeline.yml`, schema `provolone-build/1`; needs `pyyaml`, which `requirements.txt` includes). It lists all errors at once and produces byte-identical output; statuses are out of scope. See `provolone-provenance/references/validation.md` for shape organisation, required ontologies, and interpretation of results.

## Vocabularies

Concept IRIs (step types, task types, score types, class labels, service types) come from the [SARI PROVOLONE vocabulary](https://vocabulary.swissartresearch.net/provolone) by default. The skill bundles all of its concepts in `references/vocabulary.md`, and agents are told never to invent concept IRIs.

### Using your own vocabularies

At the start of Phase 1, the agent asks whether you have your own vocabularies, which slots they cover, and where they live. For vocabularies on a SPARQL endpoint, in a SKOS file, or in a CSV, it builds a lookup table in your project (not in the skill folder), for example:

```bash
python scripts/fetch_vocabulary.py --endpoint <sparql-url> --scheme <scheme-iri> \
  --role "Class labels for ZE4" --output <project>/provenance/vocabularies/<name>.md
```

Run `python scripts/fetch_vocabulary.py --help` for the file and CSV options.

## Maintaining the skill

The SARI vocabulary changes over time. To refresh the bundled table from the [SPARQL endpoint](https://vocabulary.swissartresearch.net/sparql):

```bash
cd provolone-provenance
python scripts/fetch_vocabulary.py           # regenerate references/vocabulary.md
python scripts/fetch_vocabulary.py --check   # exit 1 if the table is out of date
python scripts/fetch_vocabulary.py --lint    # report provoc: IRIs in the skill that the vocabulary lacks
```

Review the diff before committing. A new top concept in the vocabulary appears as "Unmapped" until its PROVOLONE role is added to `SARI_ROLES` in the script. Fetching uses only the Python standard library; `--file` input needs `rdflib`.

### Recipe examples

The examples in `provolone-provenance/examples/recipes/` are copies of the JSON-LD blocks in the [ORDEA recipes](https://docs.swissartresearch.net/ordea-report/4_provolone_recipes/) (`docs/ordea-report/4_provolone_recipes.md` in [swiss-art-research-net/docs](https://github.com/swiss-art-research-net/docs)). The docs recipes are the source: **never edit the examples here**. Fix the recipe in the docs repository, then sync:

```bash
cd provolone-provenance
python scripts/sync_recipes.py                          # fetch recipes + contexts from docs@master
python scripts/sync_recipes.py --ref <branch-or-sha>    # sync from another docs ref
python scripts/sync_recipes.py --check                  # exit 1 if the copies differ from the docs
python scripts/check_examples.py                        # validate every example against the shapes
```

`sync_recipes.py` writes one `<section>.jsonld` per example, refreshes the pinned contexts in `scripts/contexts/` (so validation works offline) and records the docs commit in `examples/recipes/manifest.json`. A new `###` section in the recipes needs a manifest entry (the script warns).

`check_examples.py` also builds `examples/build/pipeline.yml` and checks that the result conforms and is byte-identical across runs. It validates each recipe example with the shapes in `shapes/` and compares the result with its manifest entry:

| `expect` | Meaning |
| --- | --- |
| `conforms` | any violation fails the check |
| `known_violations` | the listed `shape` + `component` pairs must occur, and nothing else; each lists the Pletka issues behind it. When the issue is fixed the check fails with "no longer occurs", so remove the entry |
| `pending` | the docs example does not conform yet; a validated `replacement` kept in `examples/recipes/pending/` is checked instead (none at the moment). When the docs catch up, sync, switch the entry to `conforms`, and delete the replacement |

The script also fails when the shape an entry names would not apply to the example (for the status shapes the switch relation must be present), so a pass cannot be vacuous. Each entry's `anchor` must be a heading in a file under `references/` that links the example (the step, status and entity files). The same run checks that every relative link in `SKILL.md`, this README and `references/` resolves to a file and heading, that each file in `references/steps/` and `references/statuses/` stays under 9,000 characters (about 2k tokens, so one step or status can be read on its own), and that the rows the step files share say the same in every file.

The workflow in `.github/workflows/recipes.yml` runs `check_examples.py` on every push and pull request that touches the examples, shapes or scripts. Weekly and on manual dispatch (optionally with a docs ref) it syncs from the docs repository, validates, and opens a pull request when something changed, with the check result in the description. A failing check is not a reason to skip the PR; it tells you what to update in the manifest or the docs.

When the Pletka shapes are updated (`shapes/*.shacl.ttl` is a download), re-run `check_examples.py`: fixed issues show up as "no longer occurs", and the table in `references/known-deviations.md` must change with them. To cover a new recipe, add the section to the docs, sync, add the manifest entry, and add its file under `references/steps/` or `references/statuses/` (heading = the manifest `anchor`, with a link to the example), and a row in `references/coverage.md`.

## External references

- Modelling rationale: [ORDEA report §3](https://docs.swissartresearch.net/ordea-report/3_sem_modelling/)
- JSON-LD recipes: [ORDEA report §4](https://docs.swissartresearch.net/ordea-report/4_provolone_recipes/)
- PROVOLONE JSON-LD context: [provolone-context.jsonld](https://docs.swissartresearch.net/ordea-report/provolone-context.jsonld)

## When *not* to use PROVOLONE

This skill targets CIDOC-CRM / CRMdig / AAAo provenance for pipeline documentation. It does not apply to PROV-O, OCDM, WADM, or RO-Crate–only workflows, or to generic CIDOC-CRM modelling unrelated to data pipelines.

## Cross-agent compatibility — TODO

- [x] Add a SPDX license and update `license` in `SKILL.md` frontmatter
- [x] Write the per-task reference files (`references/steps/`, `references/statuses/`, `entities.md`, `coverage.md`)
- [ ] Add recipes and shapes for geo-referencing and colour scheme extraction (no docs recipe yet; see the coverage table in `references/coverage.md`)
- [ ] Generate the "required" columns of the field tables in `references/` from the shapes (currently written by hand)
- [x] Complete `references/output.md` (serialization, YAML builder; URI templates are in `references/common.md`)
- [x] Document named graphs (TriG) in `references/output.md`
- [ ] Add `skills-ref validate` to CI to check frontmatter and folder naming
- [ ] Test skill discovery and invocation on Claude Code and OpenCode
- [ ] Add a short description variant (≤200 chars) for Claude.ai web uploads
- [x] Fill in the project-specific conventions in `SKILL.md` (step-linking properties)
- [ ] Publish to a skills registry (e.g. [skills.sh](https://skills.sh)) for one-command installs
- [ ] Add an `install.sh` helper script for symlink-based setup across agents

## Vocabulary integration — TODO

- [ ] Decide on a data analysis concept: add it to the SARI vocabulary or drop the step type (`--lint` flags `provoc:Analysis` until then)
- [ ] Add a scheduled CI job running `fetch_vocabulary.py --check --lint`
- [ ] Generate an `sh:in` constraint (warning severity) on step types from the vocabulary
- [ ] Fix upstream vocabulary data on the [SPARQL endpoint](https://vocabulary.swissartresearch.net/sparql), then regenerate `references/vocabulary.md`:
  - [ ] Add a `skos:prefLabel` to the concept scheme (the generated table is currently titled just "provolone")
  - [ ] Store `skos:exactMatch` / `skos:closeMatch` values as IRIs, not language-tagged strings
  - [ ] Remove the stray `"` at the end of the Prediction definition

## License

[MIT](LICENSE)

## Acknowledgements

Developed by [SARI](https://www.sari.uzh.ch/) (University of Zurich) with partners in the [ARDEAH](https://www.sari.uzh.ch/en/ardeah.html) project. Funded by [swissuniversities](https://www.swissuniversities.ch/).
