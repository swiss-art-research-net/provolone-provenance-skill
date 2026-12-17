#!/usr/bin/env python3
"""Copy the JSON-LD examples of the ORDEA recipes into examples/recipes/.

The recipes (`ordea-report/4_provolone_recipes.md` in swiss-art-research-net/docs)
are the single source of the example files. Each JSON-LD block is written
verbatim (only dedented) to `examples/recipes/<section-slug>.jsonld`; a section
with several blocks gets `-2`, `-3`, ... suffixes. The pinned JSON-LD contexts in
`scripts/contexts/` are refreshed from the same docs ref and from linked.art.

    python scripts/sync_recipes.py                       # fetch docs `master`, write files
    python scripts/sync_recipes.py --ref update-provolone-examples
    python scripts/sync_recipes.py --check               # exit 1 if files differ from the docs
    python scripts/sync_recipes.py --source-file recipes.md --context-file provolone-context.jsonld

`examples/recipes/manifest.json` is maintained by hand: this script reports
sections that have no manifest entry, and manifest entries without a file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = SKILL_ROOT / "examples" / "recipes"
CONTEXTS_DIR = SKILL_ROOT / "scripts" / "contexts"
MANIFEST = EXAMPLES_DIR / "manifest.json"

DEFAULT_REPO = "swiss-art-research-net/docs"
DEFAULT_REF = "master"
RECIPES_PATH = "docs/ordea-report/4_provolone_recipes.md"
CONTEXT_PATH = "docs/ordea-report/provolone-context.jsonld"
LINKED_ART_URL = "https://linked.art/ns/v1/linked-art.json"

HEADING = re.compile(r"^(#{2,4})\s+(.*?)\s*$")
FENCE_OPEN = re.compile(r"^(\s*)```json\s*$")


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "provolone-provenance-skill"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8")


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "example"


def extract_examples(markdown: str) -> dict[str, str]:
    """Return {file stem: JSON text} for every ```json block, keyed by section."""
    examples: dict[str, str] = {}
    counts: dict[str, int] = {}
    section = ""
    lines = markdown.split("\n")
    i = 0
    while i < len(lines):
        heading = HEADING.match(lines[i])
        if heading and len(heading.group(1)) == 3:
            section = slugify(heading.group(2))
        opening = FENCE_OPEN.match(lines[i])
        if opening and section:
            indent = opening.group(1)
            body = []
            i += 1
            while i < len(lines) and lines[i].strip() != "```":
                line = lines[i]
                body.append(line[len(indent):] if line.startswith(indent) else line)
                i += 1
            counts[section] = counts.get(section, 0) + 1
            stem = section if counts[section] == 1 else f"{section}-{counts[section]}"
            text = "\n".join(body).strip("\n") + "\n"
            json.loads(text)  # fail early on invalid JSON
            examples[stem] = text
        i += 1
    return examples


def resolve_commit(repo: str, ref: str) -> str | None:
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/commits/{ref}",
        headers={"User-Agent": "provolone-provenance-skill", "Accept": "application/vnd.github.sha"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8").strip()
    except Exception:  # noqa: BLE001 — the commit is informational
        return None


def load_markdown(args: argparse.Namespace) -> str:
    if args.source_file:
        return args.source_file.read_text(encoding="utf-8")
    return fetch(f"https://raw.githubusercontent.com/{args.repo}/{args.ref}/{RECIPES_PATH}")


def load_contexts(args: argparse.Namespace) -> dict[str, str]:
    if args.context_file:
        provolone = args.context_file.read_text(encoding="utf-8")
    else:
        provolone = fetch(f"https://raw.githubusercontent.com/{args.repo}/{args.ref}/{CONTEXT_PATH}")
    linked_art = fetch(LINKED_ART_URL) if not args.skip_linked_art else None
    contexts = {"provolone-context.jsonld": provolone}
    if linked_art is not None:
        contexts["linked-art.json"] = linked_art
    for text in contexts.values():
        json.loads(text)
    return contexts


def write_if_changed(path: Path, text: str, check: bool, changed: list[str]) -> None:
    current = path.read_text(encoding="utf-8") if path.exists() else None
    if current != text:
        changed.append(str(path.relative_to(SKILL_ROOT)))
        if not check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", default=DEFAULT_REPO, help=f"GitHub repository of the docs (default: {DEFAULT_REPO})")
    parser.add_argument("--ref", default=DEFAULT_REF, help=f"Branch, tag or commit of the docs (default: {DEFAULT_REF})")
    parser.add_argument("--source-file", type=Path, help="Read the recipes from this local file instead of GitHub")
    parser.add_argument("--context-file", type=Path, help="Read provolone-context.jsonld from this local file")
    parser.add_argument("--skip-linked-art", action="store_true", help="Do not refresh the pinned Linked Art context")
    parser.add_argument("--skip-contexts", action="store_true", help="Do not touch scripts/contexts/")
    parser.add_argument("--check", action="store_true", help="Write nothing; exit 1 if any file differs")
    args = parser.parse_args()

    try:
        examples = extract_examples(load_markdown(args))
        contexts = {} if args.skip_contexts else load_contexts(args)
    except Exception as exc:  # noqa: BLE001
        print(f"error: {exc}", file=sys.stderr)
        return 2

    changed: list[str] = []
    for stem, text in examples.items():
        write_if_changed(EXAMPLES_DIR / f"{stem}.jsonld", text, args.check, changed)
    for name, text in contexts.items():
        write_if_changed(CONTEXTS_DIR / name, text, args.check, changed)

    stale = sorted(p.name for p in EXAMPLES_DIR.glob("*.jsonld") if p.stem not in examples)
    for name in stale:
        changed.append(f"examples/recipes/{name} (no longer in the recipes)")
        if not args.check:
            (EXAMPLES_DIR / name).unlink()

    if MANIFEST.exists():
        listed = {entry["file"] for entry in json.loads(MANIFEST.read_text(encoding="utf-8"))["examples"] if entry.get("synced", True)}
        for stem in examples:
            if f"{stem}.jsonld" not in listed:
                print(f"warning: examples/recipes/{stem}.jsonld has no entry in manifest.json", file=sys.stderr)
        for name in sorted(listed - {f"{stem}.jsonld" for stem in examples}):
            print(f"warning: manifest.json lists {name}, which is not in the recipes", file=sys.stderr)

    if MANIFEST.exists() and not args.source_file and not args.check:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        manifest["source"] = {
            "repo": args.repo,
            "path": RECIPES_PATH,
            "ref": args.ref,
            "commit": resolve_commit(args.repo, args.ref) or manifest.get("source", {}).get("commit"),
        }
        text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
        write_if_changed(MANIFEST, text, False, changed)

    source = args.source_file or f"{args.repo}@{args.ref}"
    if changed:
        verb = "differ from" if args.check else "updated from"
        print(f"{len(changed)} file(s) {verb} {source}:")
        for name in changed:
            print(f"  {name}")
        return 1 if args.check else 0
    print(f"{len(examples)} example(s) and {len(contexts)} context(s) already match {source}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
