#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from build_interview_pack import build_question_trees, load_json
from common import extract_keywords, extract_metrics


def prompt_question_count(default_count: int) -> int:
    raw = input(f"请选择题目数量 [默认 {default_count}]: ").strip()
    if not raw:
        return default_count
    try:
        value = int(raw)
    except ValueError:
        print("输入无效，使用默认题量。")
        return default_count
    return max(1, min(value, 30))


def collect_multiline_answer(index: int, total: int, question: str) -> str:
    print("")
    print(f"[Question {index}/{total}] {question}")
    print("请输入你的回答。单独输入 `END` 结束当前回答，输入 `SKIP` 跳过。")
    lines: list[str] = []
    while True:
        line = input("> ")
        if not lines and line.strip().upper() == "SKIP":
            return ""
        if line.strip().upper() == "END":
            break
        lines.append(line)
    return "\n".join(lines).strip()


def score_answer(answer: str, tree: dict) -> dict:
    text = answer.strip()
    lower = text.lower()
    char_count = len(text)
    line_count = len([line for line in text.splitlines() if line.strip()])
    keywords = set(extract_keywords(text, limit=20))
    metrics = extract_metrics(text)
    anchor_keywords = set(extract_keywords(tree.get("resume_anchor", ""), limit=20))
    hot_keyword_overlap = len(keywords & anchor_keywords)

    specificity = 0
    if char_count >= 180:
        specificity += 8
    elif char_count >= 100:
        specificity += 5
    elif char_count >= 50:
        specificity += 2
    if line_count >= 3:
        specificity += 6
    if any(token in text for token in ["例如", "比如", "当时", "后来", "最后", "先", "然后", "for example", "then", "finally", "after that"]):
        specificity += 6

    ownership = 0
    if "我" in text or " i " in f" {lower} ":
        ownership += 8
    if any(token in text for token in ["负责", "推动", "主导", "排查", "设计", "上线", "优化"]) or any(
        token in lower for token in ["led", "owned", "designed", "implemented", "debugged", "launched", "optimized"]
    ):
        ownership += 7

    evidence = 0
    if metrics:
        evidence += min(10, 4 + len(metrics) * 3)
    if any(token in text for token in ["指标", "P99", "%", "ms", "QPS", "耗时", "成功率"]) or any(
        token in lower for token in ["latency", "throughput", "success rate", "availability"]
    ):
        evidence += 5

    technical_depth = 0
    if hot_keyword_overlap >= 2:
        technical_depth += 8
    elif hot_keyword_overlap == 1:
        technical_depth += 4
    if any(token.lower() in lower for token in ["redis", "mysql", "kafka", "architecture", "cache", "index", "rate limit", "idempot", "degrad", "rerank", "latency"]):
        technical_depth += 6
    if any(token in text for token in ["原理", "一致性", "瓶颈", "权衡", "复杂度", "容灾"]) or any(
        token in lower for token in ["tradeoff", "bottleneck", "consistency", "complexity", "fallback", "failure mode"]
    ):
        technical_depth += 6

    tradeoff = 0
    if any(token in text for token in ["因为", "所以", "但是", "不过", "取舍", "权衡", "如果", "风险"]) or any(
        token in lower for token in ["because", "so", "but", "however", "tradeoff", "risk", "if", "fallback"]
    ):
        tradeoff += 10
    if any(token in text for token in ["方案A", "方案B", "替代", "降级", "兜底"]) or any(
        token in lower for token in ["alternative", "option a", "option b", "degrade", "backup"]
    ):
        tradeoff += 5

    communication = 0
    if any(token in text for token in ["背景", "目标", "结果", "问题", "方案"]) or any(
        token in lower for token in ["background", "goal", "result", "problem", "solution"]
    ):
        communication += 8
    if any(token in text for token in ["第一", "第二", "第三", "首先", "其次", "最后"]) or any(
        token in lower for token in ["first", "second", "third", "finally", "firstly", "secondly"]
    ):
        communication += 7

    penalties = []
    penalty_score = 0
    if not text:
        penalties.append("未作答")
        penalty_score += 30
    if any(token in text for token in ["不知道", "不清楚", "忘了", "没印象"]) or any(
        token in lower for token in ["i don't know", "not sure", "forgot", "no idea"]
    ):
        penalties.append("答案存在明显回避或失忆表述")
        penalty_score += 12
    if char_count < 40 and text:
        penalties.append("答案过短")
        penalty_score += 8
    if "我们" in text and "我" not in text:
        penalties.append("只讲团队，不讲个人责任")
        penalty_score += 8

    raw_total = specificity + ownership + evidence + technical_depth + tradeoff + communication - penalty_score
    total = max(0, min(100, raw_total))
    verdict = "强通过" if total >= 85 else "通过" if total >= 75 else "临界" if total >= 65 else "不通过"

    return {
        "score": total,
        "verdict": verdict,
        "dimensions": {
            "specificity": min(20, specificity),
            "ownership": min(15, ownership),
            "evidence": min(15, evidence),
            "technical_depth": min(20, technical_depth),
            "tradeoff": min(15, tradeoff),
            "communication": min(15, communication),
        },
        "metrics_detected": metrics,
        "penalties": penalties,
    }


def build_session_payload(trees: list[dict], answers: list[dict], company: str, role: str) -> dict:
    scores = [item["evaluation"]["score"] for item in answers]
    average = round(sum(scores) / len(scores), 2) if scores else 0.0
    overall = "强通过" if average >= 85 else "通过" if average >= 75 else "临界" if average >= 65 else "不通过"
    weakest = sorted(answers, key=lambda item: item["evaluation"]["score"])[:3]
    strongest = sorted(answers, key=lambda item: item["evaluation"]["score"], reverse=True)[:3]
    return {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "target_company": company,
        "target_role": role,
        "question_count": len(trees),
        "overall_score": average,
        "overall_verdict": overall,
        "answers": answers,
        "weakest_questions": [
            {"label": item["label"], "question": item["question"], "score": item["evaluation"]["score"]}
            for item in weakest
        ],
        "strongest_questions": [
            {"label": item["label"], "question": item["question"], "score": item["evaluation"]["score"]}
            for item in strongest
        ],
    }


def render_report(session: dict) -> str:
    lines = [
        "# Interview Session Report",
        "",
        f"- Target company: {session.get('target_company') or 'Unknown'}",
        f"- Target role: {session.get('target_role') or 'Unknown'}",
        f"- Question count: {session['question_count']}",
        f"- Overall score: {session['overall_score']}/100",
        f"- Overall verdict: {session['overall_verdict']}",
        "",
        "## Strict Score Summary",
        "",
    ]

    for index, answer in enumerate(session["answers"], start=1):
        evaluation = answer["evaluation"]
        lines.append(f"### {index}. {answer['label']}")
        lines.append(f"- Question: {answer['question']}")
        lines.append(f"- Score: {evaluation['score']}/100")
        lines.append(f"- Verdict: {evaluation['verdict']}")
        dims = evaluation["dimensions"]
        lines.append(
            "- Dimension breakdown: "
            f"specificity {dims['specificity']}/20; "
            f"ownership {dims['ownership']}/15; "
            f"evidence {dims['evidence']}/15; "
            f"technical_depth {dims['technical_depth']}/20; "
            f"tradeoff {dims['tradeoff']}/15; "
            f"communication {dims['communication']}/15"
        )
        lines.append(f"- Strong answer should cover: {'; '.join(answer['strong_answer_should_cover'])}")
        if evaluation["metrics_detected"]:
            lines.append(f"- Metrics detected: {', '.join(evaluation['metrics_detected'])}")
        if evaluation["penalties"]:
            lines.append(f"- Strict penalties: {'; '.join(evaluation['penalties'])}")
        else:
            lines.append("- Strict penalties: none")
        lines.append("")

    lines.extend(
        [
            "## Weakest Questions",
            "",
        ]
    )
    for item in session["weakest_questions"]:
        lines.append(f"- {item['label']} | {item['score']}/100 | {item['question']}")

    lines.extend(
        [
            "",
            "## Strongest Questions",
            "",
        ]
    )
    for item in session["strongest_questions"]:
        lines.append(f"- {item['label']} | {item['score']}/100 | {item['question']}")

    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run an interactive interviewer-style mock interview.")
    parser.add_argument("resume_profile", help="Path to resume-profile.json")
    parser.add_argument("interview_corpus", help="Path to normalized interview corpus JSON")
    parser.add_argument("--company", default="", help="Target company")
    parser.add_argument("--role", default="", help="Target role")
    parser.add_argument("--question-count", type=int, help="How many questions to ask")
    parser.add_argument("--default-question-count", type=int, default=6, help="Default prompt count if question-count is omitted")
    parser.add_argument("--session-output", help="Path to output JSON transcript")
    parser.add_argument("--report-output", help="Path to output Markdown report")
    args = parser.parse_args()

    resume = load_json(args.resume_profile)
    corpus = load_json(args.interview_corpus)
    question_count = args.question_count if args.question_count else prompt_question_count(args.default_question_count)
    trees = build_question_trees(resume, corpus, args.company, args.role, question_count)

    print("")
    print(f"开始 mock interview，共 {len(trees)} 题。")
    answers = []
    for index, tree in enumerate(trees, start=1):
        answer = collect_multiline_answer(index, len(trees), tree["question"])
        evaluation = score_answer(answer, tree)
        answers.append(
            {
                "label": tree["label"],
                "question": tree["question"],
                "answer": answer,
                "strong_answer_should_cover": tree["strong_answer_should_cover"],
                "evaluation": evaluation,
            }
        )
        print(f"已记录回答。当前严格评分：{evaluation['score']}/100 ({evaluation['verdict']})")

    session = build_session_payload(trees, answers, args.company, args.role)
    report = render_report(session)

    print("")
    print(report)

    if args.session_output:
        session_output = Path(args.session_output)
        session_output.parent.mkdir(parents=True, exist_ok=True)
        session_output.write_text(json.dumps(session, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.report_output:
        report_output = Path(args.report_output)
        report_output.parent.mkdir(parents=True, exist_ok=True)
        report_output.write_text(report + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
