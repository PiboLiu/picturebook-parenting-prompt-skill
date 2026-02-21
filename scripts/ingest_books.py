#!/usr/bin/env python3
"""Ingest structured parenting technique cards into this skill's reusable knowledge base.

Input cards file format (JSON array):
[
  {
    "chapter_or_page": "Chapter 2",
    "age_range": "5-6",
    "parenting_objective": "emotion coaching",
    "observable_behavior_cues": "child crying and withdrawing",
    "do": "name emotion and stay close",
    "avoid": "dismissing feelings",
    "visual_translation_rules": "caregiver at eye level with open posture",
    "example_scene_seed": "living room after toy conflict",
    "tags": ["emotion", "co-regulation"],
    "source_quote": "optional short quote",
    "source_locator": "ch2 p34"
  }
]
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REQUIRED_FIELDS = [
    "chapter_or_page",
    "age_range",
    "parenting_objective",
    "do",
    "avoid",
    "visual_translation_rules",
    "example_scene_seed",
]

DEFAULT_SKILL_DIR = Path(__file__).resolve().parents[1]

BOOKS_INDEX_HEADER = "| book_slug | book_title | author | source_type | cards_count | last_ingested_utc |"
BOOKS_INDEX_RULE = "|---|---|---|---|---:|---|"
TECH_INDEX_HEADER = "| technique_id | book_slug | age_range | parenting_objective | tags | revision | status | source_locator |"
TECH_INDEX_RULE = "|---|---|---|---|---|---|---|---|"


@dataclass
class Card:
    chapter_or_page: str
    age_range: str
    parenting_objective: str
    observable_behavior_cues: str
    do: str
    avoid: str
    visual_translation_rules: str
    example_scene_seed: str
    tags: str
    source_quote: str
    source_locator: str


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def slugify(text: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if not value:
        raise ValueError("book slug is empty after normalization")
    return value


def normalize(text: Any) -> str:
    return re.sub(r"\s+", " ", str(text or "").strip())


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def load_cards(cards_file: Path) -> list[Card]:
    if not cards_file.exists():
        raise FileNotFoundError(f"cards file not found: {cards_file}")

    data = json.loads(cards_file.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("cards file must contain a JSON array")

    cards: list[Card] = []
    for idx, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"card #{idx} must be an object")

        missing = [k for k in REQUIRED_FIELDS if not normalize(item.get(k))]
        if missing:
            raise ValueError(f"card #{idx} missing required fields: {', '.join(missing)}")

        tags_value = item.get("tags", "")
        if isinstance(tags_value, list):
            tags_text = ", ".join(normalize(v) for v in tags_value if normalize(v))
        else:
            tags_text = normalize(tags_value)

        cards.append(
            Card(
                chapter_or_page=normalize(item.get("chapter_or_page")),
                age_range=normalize(item.get("age_range")),
                parenting_objective=normalize(item.get("parenting_objective")),
                observable_behavior_cues=normalize(item.get("observable_behavior_cues")),
                do=normalize(item.get("do")),
                avoid=normalize(item.get("avoid")),
                visual_translation_rules=normalize(item.get("visual_translation_rules")),
                example_scene_seed=normalize(item.get("example_scene_seed")),
                tags=tags_text,
                source_quote=normalize(item.get("source_quote")),
                source_locator=normalize(item.get("source_locator")),
            )
        )

    return cards


def parse_field(blob: str, key: str) -> str:
    match = re.search(rf"^{re.escape(key)}:\s*(.*)$", blob, flags=re.MULTILINE)
    return normalize(match.group(1)) if match else ""


def dedupe_key(chapter_or_page: str, objective: str) -> str:
    return f"{normalize(chapter_or_page).lower()}::{normalize(objective).lower()}"


def read_existing_dedupe_keys(cards_dir: Path) -> set[str]:
    keys: set[str] = set()
    for path in sorted(cards_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        chapter = parse_field(text, "chapter_or_page")
        objective = parse_field(text, "parenting_objective")
        if chapter and objective:
            keys.add(dedupe_key(chapter, objective))
    return keys


def id_prefix(book_slug: str) -> str:
    token = re.sub(r"[^a-z0-9]", "", book_slug.lower())[:8]
    return (token or "book").upper()


def next_id_number(cards_dir: Path, prefix: str) -> int:
    pattern = re.compile(rf"^TC-{re.escape(prefix)}-(\d{{3}})\.md$")
    highest = 0
    for path in cards_dir.glob("*.md"):
        match = pattern.match(path.name)
        if match:
            highest = max(highest, int(match.group(1)))
    return highest + 1


def card_markdown(
    technique_id: str,
    book_slug: str,
    book_title: str,
    author: str,
    card: Card,
    created_at: str,
) -> str:
    return "\n".join(
        [
            f"# Technique Card: {technique_id}",
            "",
            f"book_slug: {book_slug}",
            f"book_title: {book_title}",
            f"author: {author}",
            f"chapter_or_page: {card.chapter_or_page}",
            f"age_range: {card.age_range}",
            f"parenting_objective: {card.parenting_objective}",
            f"observable_behavior_cues: {card.observable_behavior_cues}",
            f"do: {card.do}",
            f"avoid: {card.avoid}",
            f"visual_translation_rules: {card.visual_translation_rules}",
            f"example_scene_seed: {card.example_scene_seed}",
            f"tags: {card.tags}",
            f"source_quote: {card.source_quote}",
            f"source_locator: {card.source_locator}",
            f"created_at_utc: {created_at}",
            "revision: v1",
            "status: active",
            "",
        ]
    )


def ensure_table(file_path: Path, header: str, rule: str, title: str) -> None:
    if file_path.exists():
        return
    ensure_parent(file_path)
    file_path.write_text(f"# {title}\n\n{header}\n{rule}\n", encoding="utf-8")


def parse_table_rows(file_path: Path) -> list[list[str]]:
    rows: list[list[str]] = []
    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line.startswith("|"):
            continue
        if line in (BOOKS_INDEX_HEADER, BOOKS_INDEX_RULE, TECH_INDEX_HEADER, TECH_INDEX_RULE):
            continue
        if set(line.replace("|", "").strip()) <= {"-", ":", " "}:
            continue
        cols = [c.strip() for c in line.strip("|").split("|")]
        rows.append(cols)
    return rows


def write_books_index(
    books_index_file: Path,
    book_slug: str,
    book_title: str,
    author: str,
    source_type: str,
    cards_count: int,
    now_utc: str,
) -> None:
    ensure_table(books_index_file, BOOKS_INDEX_HEADER, BOOKS_INDEX_RULE, "Books Index")
    row_map: dict[str, list[str]] = {}
    for cols in parse_table_rows(books_index_file):
        if len(cols) >= 6:
            row_map[cols[0]] = cols[:6]

    row_map[book_slug] = [
        book_slug,
        book_title,
        author,
        source_type,
        str(cards_count),
        now_utc,
    ]

    lines = ["# Books Index", "", BOOKS_INDEX_HEADER, BOOKS_INDEX_RULE]
    for slug in sorted(row_map):
        row = row_map[slug]
        lines.append(f"| {row[0]} | {row[1]} | {row[2]} | {row[3]} | {row[4]} | {row[5]} |")
    lines.append("")
    books_index_file.write_text("\n".join(lines), encoding="utf-8")


def append_technique_rows(tech_index_file: Path, rows: list[list[str]]) -> None:
    ensure_table(tech_index_file, TECH_INDEX_HEADER, TECH_INDEX_RULE, "Technique Index")
    content = tech_index_file.read_text(encoding="utf-8")
    new_lines = []
    for row in rows:
        new_lines.append(f"| {row[0]} | {row[1]} | {row[2]} | {row[3]} | {row[4]} | {row[5]} | {row[6]} | {row[7]} |")

    if not content.endswith("\n"):
        content += "\n"
    content += "\n".join(new_lines) + "\n"
    tech_index_file.write_text(content, encoding="utf-8")


def append_log(log_file: Path, line: str) -> None:
    ensure_parent(log_file)
    if not log_file.exists():
        log_file.write_text("# Ingestion Log\n\n", encoding="utf-8")
    with log_file.open("a", encoding="utf-8") as f:
        if log_file.stat().st_size > 0 and not log_file.read_text(encoding="utf-8").endswith("\n"):
            f.write("\n")
        f.write(line + "\n")


def run(args: argparse.Namespace) -> int:
    skill_dir = args.skill_dir.resolve()
    book_slug = slugify(args.book_slug)
    book_title = normalize(args.book_title)
    author = normalize(args.author) or "unknown"
    source_type = normalize(args.source_type) or "excerpt"
    now_utc = utc_now()

    cards = load_cards(args.cards_file)

    cards_dir = skill_dir / "references" / "technique-cards" / book_slug
    books_index_file = skill_dir / "references" / "indices" / "books-index.md"
    tech_index_file = skill_dir / "references" / "indices" / "technique-index.md"
    log_file = skill_dir / "references" / "logs" / "ingestion-log.md"

    cards_dir.mkdir(parents=True, exist_ok=True)

    existing_keys = read_existing_dedupe_keys(cards_dir)
    added = 0
    skipped = 0
    written_rows: list[list[str]] = []
    prefix = id_prefix(book_slug)
    next_num = next_id_number(cards_dir, prefix)

    seen_in_batch: set[str] = set()

    for card in cards:
        key = dedupe_key(card.chapter_or_page, card.parenting_objective)
        if key in existing_keys or key in seen_in_batch:
            skipped += 1
            continue

        technique_id = f"TC-{prefix}-{next_num:03d}"
        next_num += 1
        seen_in_batch.add(key)

        card_path = cards_dir / f"{technique_id}.md"
        payload = card_markdown(
            technique_id=technique_id,
            book_slug=book_slug,
            book_title=book_title,
            author=author,
            card=card,
            created_at=now_utc,
        )

        if not args.dry_run:
            card_path.write_text(payload, encoding="utf-8")

        source_locator = card.source_locator or card.chapter_or_page
        written_rows.append(
            [
                technique_id,
                book_slug,
                card.age_range,
                card.parenting_objective,
                card.tags,
                "v1",
                "active",
                source_locator,
            ]
        )
        added += 1

    total_cards = len(list(cards_dir.glob("*.md"))) if not args.dry_run else len(existing_keys) + added

    if not args.dry_run:
        if written_rows:
            append_technique_rows(tech_index_file, written_rows)
        write_books_index(
            books_index_file=books_index_file,
            book_slug=book_slug,
            book_title=book_title,
            author=author,
            source_type=source_type,
            cards_count=total_cards,
            now_utc=now_utc,
        )
        append_log(
            log_file,
            f"- [{now_utc}] book_slug={book_slug} added={added} skipped={skipped} source={source_type}",
        )

    result = {
        "book_slug": book_slug,
        "book_title": book_title,
        "author": author,
        "source_type": source_type,
        "added": added,
        "skipped": skipped,
        "total_cards": total_cards,
        "dry_run": args.dry_run,
    }
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest reusable technique cards into picturebook-parenting-prompt skill.")
    parser.add_argument("--skill-dir", type=Path, default=DEFAULT_SKILL_DIR, help="Skill root directory")
    parser.add_argument("--book-slug", required=True, help="Book slug (letters/numbers/hyphens preferred)")
    parser.add_argument("--book-title", required=True, help="Book title")
    parser.add_argument("--author", default="", help="Book author")
    parser.add_argument("--source-type", default="excerpt", help="Source type, e.g. full-text/excerpt/notes")
    parser.add_argument("--cards-file", type=Path, required=True, help="JSON file containing card objects")
    parser.add_argument("--dry-run", action="store_true", help="Validate and preview without writing files")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
