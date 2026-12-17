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
└── provolone-provenance/             # portable skill — install this folder
    ├── SKILL.md                      # skill entry point
    ├── LICENSE                       # copy, so installed skills carry it
    ├── references/
    │   ├── capture-intent.md         # Phase 1 questionnaire
    │   ├── vocabulary.md             # SARI vocabulary lookup table (generated)
    │   ├── creation.md               # metadata templates (planned)
    │   ├── timestamps-and-urls.md    # dating steps/assertions, online URLs
    │   ├── output.md                 # formats, contexts, URI templates
    │   ├── validation.md             # SHACL validation guide
    │   └── pletka-shacl-generation.md # generating the shapes from a Pletka export
    ├── shapes/                       # SHACL shapes (pletka.shapes.ttl, generated from Pletka)
    ├── scripts/
    │   ├── validate.py               # CLI validator
    │   ├── fetch_vocabulary.py       # builds vocabulary lookup tables
    │   ├── pletka_to_shacl.py        # generates shapes/ from a Pletka export
    │   └── requirements.txt
    └── examples/
        └── grp-image-classification-questionnaire.md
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
python scripts/validate.py path/to/metadata.jsonld
```

The script loads all `shapes/*.ttl` files and reports SHACL violations. See `provolone-provenance/references/validation.md` for shape organisation, required ontologies, and interpretation of results.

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

## External references

- Modelling rationale: [ORDEA report §3](https://docs.swissartresearch.net/ordea-report/3_sem_modelling/)
- JSON-LD recipes: [ORDEA report §4](https://docs.swissartresearch.net/ordea-report/4_provolone_recipes/)
- PROVOLONE JSON-LD context: [provolone-context.jsonld](https://docs.swissartresearch.net/ordea-report/provolone-context.jsonld)

## When *not* to use PROVOLONE

This skill targets CIDOC-CRM / CRMdig / AAAo provenance for pipeline documentation. It does not apply to PROV-O, OCDM, WADM, or RO-Crate–only workflows, or to generic CIDOC-CRM modelling unrelated to data pipelines.

## Cross-agent compatibility — TODO

- [x] Add a SPDX license and update `license` in `SKILL.md` frontmatter
- [ ] Complete `references/creation.md` (metadata templates by step type)
- [x] Complete `references/output.md` (serialization, URI templates)
- [ ] Decide on named graphs (TriG / N-Quads) and document them in `references/output.md`
- [ ] Add `skills-ref validate` to CI to check frontmatter and folder naming
- [ ] Test skill discovery and invocation on Claude Code and OpenCode
- [ ] Add a short description variant (≤200 chars) for Claude.ai web uploads
- [ ] Fill in remaining project-specific conventions in `SKILL.md` (step-linking properties)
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
