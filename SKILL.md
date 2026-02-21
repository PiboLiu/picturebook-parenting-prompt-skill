---
name: picturebook-parenting-prompt
description: Use when user needs Seedream 4.5 single-page children picturebook prompts grounded in child-development or parenting books, including extracting reusable technique cards from provided book content and reusing saved knowledge in later requests.
---

# Picturebook Parenting Prompt

## Overview

Create Seedream 4.5 prompts for one picturebook page at a time.
Ground prompts in reusable parenting technique cards extracted from user-provided books, notes, or excerpts.

Operating mode is fixed:
- Grounding-first with controlled inference
- Cite sources first
- Allow bounded inference only when sources are sparse

## Triggering

Use this skill when user intent is similar to:
- "Turn these parenting books into reusable knowledge"
- "Generate one picturebook page prompt from child-development methods"
- "Create a Seedream 4.5 prompt based on saved parenting techniques"

Do not use this skill when:
- user asks for full-book layout or multi-page sequencing
- user provides no source content and does not want evidence-based output

## Required Inputs

For knowledge ingestion:
- `book_slug`
- `book_title`
- `book content` (full text, chapter excerpts, or notes)

For prompt generation:
- `page_goal`
- `child_age` (or age band)
- `scene_brief`

Optional inputs:
- `visual_style`
- `group_image_count`
- `theme`
- `character_constraints`
- `negative_constraints`

## Workflow A: Ingest And Save Reusable Knowledge

1. Confirm source scope and metadata (`book_slug`, title, author, source type).
2. Extract candidate parenting techniques from the supplied content.
3. Normalize each technique into the card schema in `references/technique-cards/_TEMPLATE.md`.
4. Deduplicate by chapter/page + parenting objective.
5. Save each accepted card under `references/technique-cards/<book_slug>/<technique_id>.md`.
6. Update indexes:
   - `references/indices/books-index.md`
   - `references/indices/technique-index.md`
7. Append ingestion record to `references/logs/ingestion-log.md`.
8. Return added technique IDs and a short summary of what was captured.

If structured JSON cards are available, use:
- `scripts/ingest_books.py`

## Workflow B: Generate Single-Page Prompt

1. Parse request (`page_goal`, `child_age`, `scene_brief`, optional `group_image_count`, `theme`, `visual_style`).
2. Build and always return a `request_profile` block:
   - `applicable_age_months`
   - `image_count`
   - `theme`
   - `style`
3. If any of the above are missing from user input, infer and fill them, then list inferred keys in `request_profile.inferred_fields` with short reasons in `request_profile.inference_basis`.
4. Normalize age band using `references/age-bands.md`.
5. Retrieve top technique cards from `references/indices/technique-index.md`.
6. Convert selected techniques into visual directives using `references/visual-mapping.md`.
7. Build prompt blocks according to `references/seedream45-prompt-rules.md`.
8. Run quality checks:
   - grounding fidelity
   - age appropriateness
   - visual specificity
   - parenting alignment
   - Seedream usability
9. Format result with `assets/output-template.md`.
10. If inference is used, explicitly populate `inference_note`.

## Output Contract

Always return:
- `request_profile` (`applicable_age_months`, `image_count`, `theme`, `style`)
- `pages` (list; at least one page item with `prompt_cn`)
- `source_grounding` (technique IDs + source locator)
- `safety_and_age_check`
- `revision_suggestions`

Optional:
- `prompt_en`
- `inference_note`

## Guardrails

- Never claim to have read content the user did not provide.
- Never output prompt without source grounding unless user explicitly requests free-creative mode.
- Keep inference bounded and marked (`inference_note`).
- Keep prompts age-safe and psychologically safe.
- Prefer one page by default; for group requests return multi-page list and keep each page self-contained.
- When user omits age/style/theme/count, fill them in `request_profile` instead of leaving blanks.

## Quick Commands

Ingest cards from JSON:

```bash
python3 /home/ops17022/.agents/skills/picturebook-parenting-prompt/scripts/ingest_books.py \
  --book-slug how-to-talk-kids \
  --book-title "How To Talk So Kids Will Listen" \
  --author "Faber and Mazlish" \
  --cards-file ./cards.json
```

Score a generated prompt:

```bash
python3 /home/ops17022/.agents/skills/picturebook-parenting-prompt/scripts/score_prompt.py \
  --prompt-file ./prompt.txt \
  --child-age 5 \
  --objective "emotion coaching" \
  --cited-technique TC-HOWTOT-001
```
