#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import dedupe_keep_order


def load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def build_queries(profile: dict, company: str, role: str, limit: int) -> dict:
    resume_keywords = profile.get("keywords", [])[:12]
    project_cards = profile.get("project_cards", [])[:3]
    internship_cards = profile.get("internship_cards", [])[:2]

    base_queries = [
        f"{company} {role} 面经".strip(),
        f"{company} {role} 一面 面经".strip(),
        f"{company} {role} 二面 面经".strip(),
        f"{company} {role} 实习 面经".strip(),
        f"{company} {role} 校招 面经".strip(),
    ]

    anchor_queries = []
    for card in project_cards + internship_cards:
        name = card.get("name") or card.get("summary", "")
        tech = card.get("technologies", [])[:2]
        if name:
            anchor_queries.append(f"{company} {role} {name} 面经".strip())
        for item in tech:
            anchor_queries.append(f"{company} {role} {item} 面经".strip())

    keyword_queries = [f"{company} {role} {keyword} 面经".strip() for keyword in resume_keywords[:6]]
    all_queries = dedupe_keep_order(base_queries + anchor_queries + keyword_queries)[:limit]

    redbook_commands = [f'redbook search "{query}" --sort popular --json' for query in all_queries]
    public_queries = [f"site:nowcoder.com {query}" for query in all_queries[: min(8, len(all_queries))]]
    public_queries += [f"site:zhihu.com {query}" for query in all_queries[: min(4, len(all_queries))]]
    public_queries = dedupe_keep_order(public_queries)

    return {
        "queries": all_queries,
        "redbook_commands": redbook_commands,
        "public_queries": public_queries,
    }


def render_markdown(profile: dict, company: str, role: str, plan: dict) -> str:
    lines = [
        "# Interview Collection Plan",
        "",
        f"- Target company: {company or 'Unknown'}",
        f"- Target role: {role or 'Unknown'}",
        f"- Resume hotspots: {', '.join(profile.get('keywords', [])[:12])}",
        "",
        "## Suggested Search Queries",
        "",
    ]
    for query in plan["queries"]:
        lines.append(f"- {query}")

    lines.extend(["", "## redbook Commands", ""])
    for command in plan["redbook_commands"]:
        lines.append(f"- `{command}`")

    lines.extend(["", "## Public Search Fallback", ""])
    for query in plan["public_queries"]:
        lines.append(f"- `{query}`")

    lines.extend(
        [
            "",
            "## Suggested Workflow",
            "",
            "1. Run the redbook searches first.",
            "2. Save high-value results into `./raw-interviews/`.",
            "3. If `redbook` is unavailable, use the public search queries and paste exported content into `.md` or `.txt` files.",
            "4. Run `normalize_interview_corpus.py` after you have 8-20 solid sources.",
            "",
        ]
    )
    return "\n".join(lines).strip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Plan redbook/public collection queries from a resume profile.")
    parser.add_argument("resume_profile", help="Path to resume-profile.json")
    parser.add_argument("-o", "--output", required=True, help="Output markdown path")
    parser.add_argument("--company", required=True, help="Target company")
    parser.add_argument("--role", required=True, help="Target role")
    parser.add_argument("--limit", type=int, default=12, help="Maximum number of generated queries")
    args = parser.parse_args()

    profile = load_json(args.resume_profile)
    plan = build_queries(profile, args.company, args.role, args.limit)
    content = render_markdown(profile, args.company, args.role, plan)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
