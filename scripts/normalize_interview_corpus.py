#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from common import (
    dedupe_keep_order,
    detect_company,
    detect_question_type,
    detect_role,
    detect_round,
    extract_keywords,
    normalize_for_dedupe,
    split_sentences,
    summarize_keywords,
)


def collect_paths(raw_paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw_path in raw_paths:
        path = Path(raw_path)
        if path.is_dir():
            for suffix in ("*.json", "*.md", "*.txt"):
                files.extend(sorted(path.rglob(suffix)))
        elif path.is_file():
            files.append(path)
    return dedupe_paths(files)


def dedupe_paths(paths: list[Path]) -> list[Path]:
    seen = set()
    result = []
    for path in paths:
        key = str(path.resolve())
        if key in seen:
            continue
        seen.add(key)
        result.append(path)
    return result


def flatten_text(value: Any) -> list[str]:
    parts: list[str] = []
    if value is None:
        return parts
    if isinstance(value, str):
        if value.strip():
            parts.append(value.strip())
        return parts
    if isinstance(value, (int, float, bool)):
        parts.append(str(value))
        return parts
    if isinstance(value, list):
        for item in value:
            parts.extend(flatten_text(item))
        return parts
    if isinstance(value, dict):
        for key, item in value.items():
            if key.lower() in {"liked_count", "comment_count", "share_count", "collected_count"}:
                continue
            parts.extend(flatten_text(item))
        return parts
    return parts


def extract_question_entries(text: str) -> list[dict]:
    entries = []
    current_round = "未知轮次"
    seen = set()

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        detected_round = detect_round(stripped)
        if detected_round != "未知轮次":
            current_round = detected_round

        compact = " ".join(stripped.split())
        if len(compact) < 6:
            continue
        if any(marker in compact for marker in ["？", "?", "问：", "Q:", "Q：", "面试官", "追问", "手撕", "八股"]):
            key = normalize_for_dedupe(compact)
            if key in seen:
                continue
            seen.add(key)
            entries.append(
                {
                    "text": compact,
                    "normalized": key,
                    "round": current_round,
                    "type": detect_question_type(compact),
                    "keywords": extract_keywords(compact, limit=10),
                }
            )

    if entries:
        return entries[:20]

    interrogative_hints = ["怎么", "如何", "为什么", "是否", "哪里", "怎么办", "哪些", "区别", "原理", "设计"]
    for sentence in split_sentences(text):
        compact = " ".join(sentence.split())
        if len(compact) < 6:
            continue
        if any(hint in compact for hint in interrogative_hints):
            key = normalize_for_dedupe(compact)
            if key in seen:
                continue
            seen.add(key)
            entries.append(
                {
                    "text": compact,
                    "normalized": key,
                    "round": detect_round(compact),
                    "type": detect_question_type(compact),
                    "keywords": extract_keywords(compact, limit=10),
                }
            )
    return entries[:12]


def normalize_text_document(path: Path, text: str, company: str, role: str) -> dict:
    title = ""
    for line in text.splitlines():
        stripped = line.strip().lstrip("#").strip()
        if stripped:
            title = stripped
            break
    combined_company = detect_company(text, fallback=company)
    combined_role = detect_role(text, fallback=role)
    question_entries = extract_question_entries(text)
    keywords = extract_keywords(text, limit=24)
    evidence = split_sentences(text)[:8]
    platform = "nowcoder" if "牛客" in text or "nowcoder" in text.lower() else "unknown"
    if "小红书" in text or "xiaohongshu" in text.lower():
        platform = "xiaohongshu"
    return {
        "source_path": str(path),
        "source_type": path.suffix.lstrip(".") or "text",
        "platform": platform,
        "title": title or path.stem,
        "author": "",
        "company": combined_company,
        "role": combined_role,
        "url": "",
        "text": text.strip(),
        "questions": [entry["text"] for entry in question_entries],
        "question_entries": question_entries,
        "keywords": keywords,
        "evidence": evidence,
        "rounds": dedupe_keep_order([entry["round"] for entry in question_entries if entry["round"] != "未知轮次"]),
    }


def normalize_xhs_search(path: Path, payload: dict, company: str, role: str) -> list[dict]:
    docs = []
    for item in payload.get("items", []):
        note_card = item.get("note_card", {})
        title = note_card.get("display_title") or note_card.get("title") or note_card.get("desc") or path.stem
        body_parts = flatten_text(
            {
                "title": title,
                "desc": note_card.get("desc", ""),
                "user": note_card.get("user", {}),
                "query": payload.get("query", ""),
            }
        )
        text = "\n".join(body_parts)
        question_entries = extract_question_entries(text)
        note_id = item.get("id", "")
        xsec_token = item.get("xsec_token", "")
        url = ""
        if note_id:
            url = f"https://www.xiaohongshu.com/explore/{note_id}"
            if xsec_token:
                url = f"{url}?xsec_token={xsec_token}"
        docs.append(
            {
                "source_path": str(path),
                "source_type": "json",
                "platform": "xiaohongshu",
                "title": title,
                "author": note_card.get("user", {}).get("nickname", ""),
                "company": detect_company(text, fallback=company),
                "role": detect_role(text, fallback=role),
                "url": url,
                "text": text,
                "questions": [entry["text"] for entry in question_entries],
                "question_entries": question_entries,
                "keywords": extract_keywords(text, limit=24),
                "evidence": split_sentences(text)[:6],
                "rounds": dedupe_keep_order([entry["round"] for entry in question_entries if entry["round"] != "未知轮次"]),
            }
        )
    return docs


def normalize_json_document(path: Path, payload: Any, company: str, role: str) -> list[dict]:
    if isinstance(payload, dict) and isinstance(payload.get("items"), list):
        return normalize_xhs_search(path, payload, company, role)

    text = "\n".join(flatten_text(payload))
    if not text.strip():
        return []
    platform = "xiaohongshu" if "xiaohongshu" in text.lower() or "小红书" in text else "unknown"
    if "牛客" in text or "nowcoder" in text.lower():
        platform = "nowcoder"
    document = normalize_text_document(path, text, company, role)
    document["platform"] = platform
    document["source_type"] = "json"
    return [document]


def normalize_file(path: Path, company: str, role: str) -> list[dict]:
    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
        return normalize_json_document(path, payload, company, role)

    text = path.read_text(encoding="utf-8-sig")
    return [normalize_text_document(path, text, company, role)]


def dedupe_documents(documents: list[dict]) -> list[dict]:
    merged: dict[str, dict] = {}
    for document in documents:
        fingerprint = document.get("url") or normalize_for_dedupe(document.get("title", "") + document.get("text", "")[:240])
        if fingerprint not in merged:
            clone = dict(document)
            clone["document_id"] = f"doc-{len(merged) + 1}"
            clone["duplicate_count"] = 1
            clone["related_sources"] = [document["source_path"]]
            merged[fingerprint] = clone
            continue

        target = merged[fingerprint]
        target["duplicate_count"] += 1
        target["related_sources"].append(document["source_path"])
        target["questions"] = dedupe_keep_order(target.get("questions", []) + document.get("questions", []))
        target["question_entries"] = dedupe_question_entries(target.get("question_entries", []) + document.get("question_entries", []))
        target["keywords"] = dedupe_keep_order(target.get("keywords", []) + document.get("keywords", []))
        target["evidence"] = dedupe_keep_order(target.get("evidence", []) + document.get("evidence", []))[:10]
        target["rounds"] = dedupe_keep_order(target.get("rounds", []) + document.get("rounds", []))
    return list(merged.values())


def dedupe_question_entries(entries: list[dict]) -> list[dict]:
    seen = set()
    result = []
    for entry in entries:
        normalized = entry.get("normalized") or normalize_for_dedupe(entry.get("text", ""))
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        result.append(entry)
    return result


def build_question_bank(documents: list[dict]) -> list[dict]:
    bank: dict[str, dict] = {}
    for document in documents:
        for entry in document.get("question_entries", []):
            key = entry.get("normalized") or normalize_for_dedupe(entry.get("text", ""))
            if not key:
                continue
            row = bank.setdefault(
                key,
                {
                    "question": entry.get("text", ""),
                    "normalized_question": key,
                    "type": entry.get("type", "project"),
                    "count": 0,
                    "rounds": set(),
                    "companies": set(),
                    "roles": set(),
                    "platforms": set(),
                    "keywords": [],
                    "source_signals": [],
                },
            )
            row["count"] += 1
            if entry.get("round"):
                row["rounds"].add(entry["round"])
            if document.get("company"):
                row["companies"].add(document["company"])
            if document.get("role"):
                row["roles"].add(document["role"])
            if document.get("platform"):
                row["platforms"].add(document["platform"])
            row["keywords"] = dedupe_keep_order(row["keywords"] + entry.get("keywords", []))
            signal = f"{document.get('platform', 'unknown')} | {document.get('title', '')}".strip()
            row["source_signals"].append(signal)

    result = []
    for row in bank.values():
        result.append(
            {
                "question": row["question"],
                "normalized_question": row["normalized_question"],
                "type": row["type"],
                "count": row["count"],
                "rounds": sorted(row["rounds"]),
                "companies": sorted(row["companies"]),
                "roles": sorted(row["roles"]),
                "platforms": sorted(row["platforms"]),
                "keywords": row["keywords"][:12],
                "source_signals": dedupe_keep_order(row["source_signals"])[:6],
            }
        )
    result.sort(key=lambda item: (item["count"], len(item["keywords"])), reverse=True)
    return result


def build_stats(documents: list[dict], question_bank: list[dict]) -> dict:
    platform_distribution = Counter(doc.get("platform", "unknown") for doc in documents)
    type_distribution = Counter(item.get("type", "project") for item in question_bank)
    topic_distribution = Counter()
    round_distribution = Counter()
    for document in documents:
        topic_distribution.update(document.get("keywords", []))
        round_distribution.update(document.get("rounds", []))
    return {
        "document_count": len(documents),
        "question_count": sum(item.get("count", 0) for item in question_bank),
        "platform_distribution": dict(platform_distribution),
        "type_distribution": dict(type_distribution),
        "round_distribution": dict(round_distribution),
        "hot_topics": summarize_keywords(list(topic_distribution.elements()), limit=12),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Normalize interview notes into a shared corpus.")
    parser.add_argument("inputs", nargs="+", help="Files or directories with raw interview material")
    parser.add_argument("-o", "--output", required=True, help="Output JSON path")
    parser.add_argument("--company", default="", help="Target company hint")
    parser.add_argument("--role", default="", help="Target role hint")
    args = parser.parse_args()

    files = collect_paths(args.inputs)
    documents = []
    for path in files:
        documents.extend(normalize_file(path, args.company, args.role))

    documents = dedupe_documents(documents)
    question_bank = build_question_bank(documents)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "filters": {"company": args.company, "role": args.role},
        "stats": build_stats(documents, question_bank),
        "question_bank": question_bank,
        "documents": documents,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
