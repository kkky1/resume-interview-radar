#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import (
    clean_line,
    dedupe_keep_order,
    detect_company,
    detect_role,
    extract_keywords,
    extract_metrics,
    extract_name_and_summary,
    extract_technologies,
    looks_like_heading,
)


def build_anchor_cards(items: list[str], kind: str) -> list[dict]:
    cards = []
    for item in dedupe_keep_order(items):
        name, summary = extract_name_and_summary(item)
        keywords = extract_keywords(item, limit=14)
        technologies = extract_technologies(item, limit=8)
        metrics = extract_metrics(item)
        cards.append(
            {
                "kind": kind,
                "name": name,
                "summary": summary,
                "raw": item,
                "keywords": keywords,
                "technologies": technologies,
                "metrics": metrics,
            }
        )
    return cards


def parse_resume(text: str) -> dict:
    profile = {
        "summary": "",
        "education": [],
        "internships": [],
        "projects": [],
        "skills": [],
        "strengths": [],
        "highlights": [],
        "keywords": [],
        "target_company_hints": [],
        "target_role_hints": [],
        "project_cards": [],
        "internship_cards": [],
        "strength_cards": [],
    }

    current_section = "summary"
    summary_lines: list[str] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        section = looks_like_heading(line)
        if section:
            current_section = section
            continue
        if line.startswith("#"):
            continue

        value = clean_line(line)
        if not value:
            continue

        if current_section == "summary":
            summary_lines.append(value)
            continue

        if current_section in {"education", "internships", "projects", "skills", "strengths"}:
            profile[current_section].append(value)
            if extract_metrics(value):
                profile["highlights"].append(value)

    profile["summary"] = " ".join(summary_lines[:8]).strip()
    joined = "\n".join(
        [profile["summary"]]
        + profile["education"]
        + profile["internships"]
        + profile["projects"]
        + profile["skills"]
        + profile["strengths"]
        + profile["highlights"]
    )

    for section in ("education", "internships", "projects", "skills", "strengths", "highlights"):
        profile[section] = dedupe_keep_order(profile[section])

    profile["keywords"] = extract_keywords(joined, limit=36)
    company_hint = detect_company(joined)
    role_hint = detect_role(joined)
    profile["target_company_hints"] = [company_hint] if company_hint else []
    profile["target_role_hints"] = [role_hint] if role_hint else []
    profile["project_cards"] = build_anchor_cards(profile["projects"], "project")
    profile["internship_cards"] = build_anchor_cards(profile["internships"], "internship")
    profile["strength_cards"] = build_anchor_cards(profile["strengths"], "strength")
    return profile


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract a structured resume profile from text.")
    parser.add_argument("resume_path", help="Path to a markdown or text resume file")
    parser.add_argument("-o", "--output", help="Output JSON path")
    args = parser.parse_args()

    resume_path = Path(args.resume_path)
    text = resume_path.read_text(encoding="utf-8-sig")
    profile = parse_resume(text)

    payload = json.dumps(profile, ensure_ascii=False, indent=2)
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
