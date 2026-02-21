#!/usr/bin/env python3
"""Heuristic scorer for single-page Seedream prompts.

This script provides lightweight rubric scoring (0-2 each):
- grounding fidelity
- age appropriateness
- visual specificity
- parenting alignment
- seedream usability
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def read_prompt(prompt_text: str, prompt_file: Path | None) -> str:
    if prompt_text:
        return prompt_text.strip()
    if prompt_file:
        return prompt_file.read_text(encoding="utf-8").strip()
    raise ValueError("either --prompt-text or --prompt-file is required")


def score_grounding(cited_techniques: list[str]) -> tuple[int, str]:
    if len(cited_techniques) >= 2:
        return 2, "two or more cited technique IDs"
    if len(cited_techniques) == 1:
        return 1, "one cited technique ID"
    return 0, "no cited technique IDs"


def score_age(prompt: str, child_age: str) -> tuple[int, str]:
    lowered = prompt.lower()
    risk_terms = ["horror", "blood", "violent", "terror"]
    for term in risk_terms:
        for match in re.finditer(rf"\b{re.escape(term)}\b", lowered):
            # Do not flag explicit negation patterns like "no horror" or "without violence".
            prefix = lowered[max(0, match.start() - 24) : match.start()]
            if re.search(r"\b(no|not|without)\s+$", prefix):
                continue
            return 0, "contains risk terms for children"

    if child_age:
        if str(child_age).lower() in lowered or "age" in lowered or "kid" in lowered or "child" in lowered:
            return 2, "age context is explicit"
        return 1, "age provided but not explicit in prompt"

    return 1, "age not provided"


def score_visual_specificity(prompt: str) -> tuple[int, str]:
    lowered = prompt.lower()
    markers = [
        "composition",
        "framing",
        "lighting",
        "color",
        "expression",
        "gesture",
        "background",
        "camera",
        "close-up",
        "wide shot",
    ]
    hits = sum(1 for m in markers if m in lowered)
    if hits >= 4:
        return 2, f"{hits} visual markers found"
    if hits >= 2:
        return 1, f"{hits} visual markers found"
    return 0, "visual directives are sparse"


def score_parenting_alignment(prompt: str, objective: str) -> tuple[int, str]:
    if not objective:
        return 1, "objective not provided"

    objective_tokens = [t for t in re.split(r"\W+", objective.lower()) if t]
    lowered = prompt.lower()
    overlap = sum(1 for t in objective_tokens if t in lowered)

    if overlap >= max(2, len(objective_tokens) // 2):
        return 2, "objective alignment appears strong"
    if overlap >= 1:
        return 1, "objective partially reflected"
    return 0, "objective not reflected in prompt"


def score_seedream_usability(prompt: str) -> tuple[int, str]:
    lowered = prompt.lower()
    has_negative = "no " in lowered or "negative" in lowered or "avoid" in lowered
    length = len(prompt)

    if length < 80:
        return 0, "prompt is too short"
    if has_negative and 80 <= length <= 1200:
        return 2, "prompt length and negative constraints look usable"
    if 80 <= length <= 1200:
        return 1, "prompt length looks usable but no negative constraints"
    return 1, "prompt is long; may still be usable"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Score a single-page picturebook prompt with a lightweight rubric.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--prompt-text", default="", help="Prompt text")
    group.add_argument("--prompt-file", type=Path, help="Path to prompt text file")
    parser.add_argument("--child-age", default="", help="Target child age or age band")
    parser.add_argument("--objective", default="", help="Parenting objective")
    parser.add_argument("--cited-technique", action="append", default=[], help="Cited technique ID (repeatable)")
    parser.add_argument("--pass-threshold", type=int, default=8, help="Minimum total score to pass")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    prompt = read_prompt(args.prompt_text, args.prompt_file)

    scoring = {
        "grounding_fidelity": score_grounding(args.cited_technique),
        "age_appropriateness": score_age(prompt, args.child_age),
        "visual_specificity": score_visual_specificity(prompt),
        "parenting_alignment": score_parenting_alignment(prompt, args.objective),
        "seedream_usability": score_seedream_usability(prompt),
    }

    details = {k: {"score": v[0], "reason": v[1]} for k, v in scoring.items()}
    total = sum(v[0] for v in scoring.values())

    result = {
        "total": total,
        "pass_threshold": args.pass_threshold,
        "pass": total >= args.pass_threshold,
        "details": details,
    }
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
