#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import extract_keywords


MODE_CHOICES = {"candidate", "interviewer", "gap-report"}


def load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def get_anchor_cards(resume: dict, card_type: str, fallback_key: str) -> list[dict]:
    cards = resume.get(card_type, [])
    if cards:
        return cards
    result = []
    for item in resume.get(fallback_key, []):
        result.append(
            {
                "kind": fallback_key[:-1],
                "name": item[:24],
                "summary": item,
                "raw": item,
                "keywords": extract_keywords(item, limit=12),
                "technologies": [],
                "metrics": [],
            }
        )
    return result


def score_bank_item(anchor_text: str, bank_item: dict, company: str, role: str) -> int:
    anchor_keywords = set(extract_keywords(anchor_text, limit=16))
    bank_keywords = set(bank_item.get("keywords", []))
    score = len(anchor_keywords & bank_keywords) * 3
    if company and company in bank_item.get("companies", []):
        score += 4
    if role and role in bank_item.get("roles", []):
        score += 2
    score += min(bank_item.get("count", 0), 3)
    return score


def select_source_items(anchor_text: str, question_bank: list[dict], company: str, role: str, preferred_types: set[str], limit: int = 3) -> list[dict]:
    ranked = []
    for item in question_bank:
        score = score_bank_item(anchor_text, item, company, role)
        if item.get("type") in preferred_types:
            score += 2
        ranked.append((score, item))
    ranked.sort(key=lambda pair: pair[0], reverse=True)
    return [item for score, item in ranked if score > 0][:limit]


def summarize_strong_answer(kind: str, anchor: dict, hot_topic: str) -> list[str]:
    summary = [
        "讲清背景、目标、你的责任边界和结果。",
        "给出至少一个具体决策，而不是只讲流程。",
    ]
    if anchor.get("metrics"):
        summary.append(f"解释这些指标背后的意义：{', '.join(anchor['metrics'])}。")
    if anchor.get("technologies"):
        summary.append(f"把技术点落回真实场景：{', '.join(anchor['technologies'][:4])}。")
    if kind == "behavioral":
        summary.append("说明冲突、取舍和你最后推动落地的方式。")
    if kind == "fundamental":
        summary.append(f"把 {hot_topic} 讲到原理、工程实现和线上风险。")
    if kind == "pressure":
        summary.append("给出可核验的细节，避免空泛表述。")
    return summary


def build_question_tree(label: str, question: str, why: str, anchor: dict, signal: str, hot_topic: str, difficulty: str, question_type: str) -> dict:
    anchor_text = anchor.get("raw") or anchor.get("summary") or anchor.get("name", "")
    vague_follow_up = f"不要抽象概括，请直接结合 `{anchor.get('name', anchor_text)}` 说你的动作、指标和最终结果。"
    pressure_follow_up = f"如果我追问你在 `{anchor.get('name', anchor_text)}` 里最关键的一次设计或排障，你会拿哪一个细节证明这件事真的是你做的？"
    red_flags = [
        "只讲团队，不讲自己。",
        "只说结论，不讲权衡过程。",
        "提到技术名词，但无法解释为什么这样选。",
    ]
    return {
        "label": label,
        "question_type": question_type,
        "question": question,
        "why": why,
        "resume_anchor": anchor_text,
        "source_signal": signal,
        "difficulty": difficulty,
        "strong_answer_should_cover": summarize_strong_answer(question_type, anchor, hot_topic),
        "follow_up_if_vague": vague_follow_up,
        "pressure_follow_up": pressure_follow_up,
        "red_flags": red_flags,
    }


def collect_hot_topics(corpus: dict) -> list[str]:
    stats = corpus.get("stats", {})
    return stats.get("hot_topics", []) or []


def build_question_trees(resume: dict, corpus: dict, company: str, role: str, max_questions: int) -> list[dict]:
    question_bank = corpus.get("question_bank", [])
    hot_topics = collect_hot_topics(corpus)
    trees: list[dict] = []

    project_cards = get_anchor_cards(resume, "project_cards", "projects")[:3]
    internship_cards = get_anchor_cards(resume, "internship_cards", "internships")[:2]
    strength_cards = get_anchor_cards(resume, "strength_cards", "strengths")[:2]

    for card in project_cards:
        if len(trees) >= max_questions:
            break
        preferred = select_source_items(card["raw"], question_bank, company, role, {"project", "system-design", "fundamental"})
        signal = preferred[0]["question"] if preferred else "项目高频追问会落在方案选择、容量边界和故障处理。"
        hot_topic = card.get("technologies", [None])[0] or (preferred[0]["keywords"][0] if preferred and preferred[0].get("keywords") else "核心技术点")
        trees.append(
            build_question_tree(
                "项目事实核验",
                f"请你用 2 分钟讲清楚这个项目：{card['raw']}",
                "先确认你能否讲清项目背景、目标、职责和结果。",
                card,
                signal,
                hot_topic,
                "medium",
                "project",
            )
        )
        if len(trees) >= max_questions:
            break
        trees.append(
            build_question_tree(
                "项目深挖",
                f"如果把 `{hot_topic}` 从这个项目里单独拎出来讲，你为什么这么设计？如果流量、数据量或复杂度翻 10 倍，哪里会先出问题？",
                "验证设计取舍、容量意识和线上经验。",
                card,
                signal,
                hot_topic,
                "hard",
                "system-design",
            )
        )
        if len(trees) >= max_questions:
            break
        trees.append(
            build_question_tree(
                "问题复盘",
                f"这个项目里你做过最失败的一次决策是什么？你怎么发现它错了，最后怎么修复？",
                "验证 ownership、复盘能力和诚实度。",
                card,
                signal,
                hot_topic,
                "hard",
                "behavioral",
            )
        )

    for card in internship_cards:
        if len(trees) >= max_questions:
            break
        preferred = select_source_items(card["raw"], question_bank, company, role, {"behavioral", "project", "pressure"})
        signal = preferred[0]["question"] if preferred else "高频实习追问会落在边界、价值和协作冲突。"
        hot_topic = card.get("technologies", [None])[0] or "业务交付"
        trees.append(
            build_question_tree(
                "实习追责",
                f"你在这段实习里最核心的一次独立交付是什么：{card['raw']}？如果结果不理想，责任该怎么拆？",
                "区分边缘参与和真实 owner。",
                card,
                signal,
                hot_topic,
                "medium",
                "project",
            )
        )
        if len(trees) >= max_questions:
            break
        trees.append(
            build_question_tree(
                "协作与影响力",
                "讲一个你和产品、测试、算法或其他研发意见不一致，但最后还要推动落地的例子。",
                "验证推动协作的能力，而不只是执行任务。",
                card,
                signal,
                hot_topic,
                "medium",
                "behavioral",
            )
        )

    for card in strength_cards:
        if len(trees) >= max_questions:
            break
        trees.append(
            build_question_tree(
                "优势验真",
                f"你简历里强调了这个优势：{card['raw']}。请给出一个具体场景、你的动作、以及可量化结果。",
                "把抽象优点变成可核验事实。",
                card,
                "行为题通常会要求拿出真实证据链。",
                card.get("keywords", ["能力"])[0],
                "medium",
                "behavioral",
            )
        )

    resume_keywords = set(resume.get("keywords", []))
    fundamentals = [topic for topic in hot_topics if topic not in resume_keywords][:4]
    for topic in fundamentals:
        if len(trees) >= max_questions:
            break
        anchor = {
            "name": topic,
            "raw": resume.get("summary", topic),
            "summary": resume.get("summary", topic),
            "keywords": extract_keywords(topic, limit=8),
            "technologies": [topic],
            "metrics": [],
        }
        preferred = select_source_items(topic, question_bank, company, role, {"fundamental", "system-design", "coding"})
        signal = preferred[0]["question"] if preferred else f"语料里 `{topic}` 反复出现。"
        trees.append(
            build_question_tree(
                "基础知识",
                f"结合你现在的项目背景，如果面试官追问 `{topic}`，你会怎么从原理、工程实现和常见坑完整讲清楚？",
                "覆盖简历没有主动展开、但面经反复出现的高频知识点。",
                anchor,
                signal,
                topic,
                "medium",
                "fundamental",
            )
        )

    return trees[:max_questions]


def render_candidate_mode(trees: list[dict], snapshot: list[str]) -> str:
    lines = ["# Personalized Mock Interview", "", "## Candidate Snapshot", *snapshot, "", "## Mock Questions", ""]
    for index, tree in enumerate(trees, start=1):
        lines.append(f"### {index}. {tree['label']}")
        lines.append(f"- Question: {tree['question']}")
        lines.append(f"- Why this is being asked: {tree['why']}")
        lines.append(f"- What a strong answer should cover: {'; '.join(tree['strong_answer_should_cover'])}")
        lines.append(f"- Follow-up if vague: {tree['follow_up_if_vague']}")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def render_interviewer_mode(trees: list[dict], snapshot: list[str]) -> str:
    lines = ["# Personalized Mock Interview", "", "## Interviewer Snapshot", *snapshot, "", "## Interview Trees", ""]
    for index, tree in enumerate(trees, start=1):
        lines.append(f"### {index}. {tree['label']}")
        lines.append(f"- Question: {tree['question']}")
        lines.append(f"- Why: {tree['why']}")
        lines.append(f"- Resume anchor: {tree['resume_anchor']}")
        lines.append(f"- Source signal: {tree['source_signal']}")
        lines.append(f"- Difficulty: {tree['difficulty']}")
        lines.append(f"- Strong answer should cover: {'; '.join(tree['strong_answer_should_cover'])}")
        lines.append(f"- Follow-up if vague: {tree['follow_up_if_vague']}")
        lines.append(f"- Pressure follow-up: {tree['pressure_follow_up']}")
        lines.append(f"- Red flags: {'; '.join(tree['red_flags'])}")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def render_gap_report(resume: dict, corpus: dict, trees: list[dict], snapshot: list[str]) -> str:
    hot_topics = collect_hot_topics(corpus)
    uncovered = [topic for topic in hot_topics if topic not in set(resume.get("keywords", []))][:10]
    lines = ["# Interview Gap Report", "", "## Snapshot", *snapshot, "", "## Coverage Gaps", ""]
    lines.append(f"- Missing or weakly-covered hotspots: {', '.join(uncovered) or 'None'}")
    lines.append("- Recommended preparation order: 项目事实核验 -> 项目深挖 -> 实习价值 -> 基础知识 -> 行为题。")
    lines.append("")
    lines.append("## Highest-Risk Questions")
    lines.append("")
    for tree in trees[: min(8, len(trees))]:
        lines.append(f"### {tree['label']}")
        lines.append(f"- Risk question: {tree['question']}")
        lines.append(f"- Why risky: {tree['why']}")
        lines.append(f"- Evidence to prepare: {'; '.join(tree['strong_answer_should_cover'])}")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def build_pack(resume: dict, corpus: dict, company: str, role: str, max_questions: int, mode: str) -> str:
    trees = build_question_trees(resume, corpus, company, role, max_questions)
    hot_topics = collect_hot_topics(corpus)
    snapshot = [
        f"- Target company: {company or corpus.get('filters', {}).get('company') or 'General big-tech'}",
        f"- Target role: {role or corpus.get('filters', {}).get('role') or 'General engineering role'}",
        f"- Summary: {resume.get('summary') or 'No summary provided.'}",
        f"- Resume keywords: {', '.join(resume.get('keywords', [])[:15])}",
        f"- Corpus hotspots: {', '.join(hot_topics[:10])}",
        f"- Corpus question count: {sum(item.get('count', 0) for item in corpus.get('question_bank', []))}",
    ]

    if mode == "candidate":
        return render_candidate_mode(trees, snapshot)
    if mode == "gap-report":
        return render_gap_report(resume, corpus, trees, snapshot)
    return render_interviewer_mode(trees, snapshot)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a resume-aware mock interview pack.")
    parser.add_argument("resume_profile", help="Path to resume-profile.json")
    parser.add_argument("interview_corpus", help="Path to normalized interview corpus JSON")
    parser.add_argument("-o", "--output", required=True, help="Output markdown path")
    parser.add_argument("--company", default="", help="Target company")
    parser.add_argument("--role", default="", help="Target role")
    parser.add_argument("--max-questions", type=int, default=18, help="Maximum number of questions")
    parser.add_argument("--mode", choices=sorted(MODE_CHOICES), default="interviewer", help="Output mode")
    args = parser.parse_args()

    resume = load_json(args.resume_profile)
    corpus = load_json(args.interview_corpus)
    output = build_pack(resume, corpus, args.company, args.role, args.max_questions, args.mode)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(output, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
