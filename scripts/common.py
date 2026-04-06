#!/usr/bin/env python3

from __future__ import annotations

import re
from collections import Counter

COMPANIES = [
    "字节跳动",
    "抖音",
    "腾讯",
    "阿里",
    "阿里巴巴",
    "淘宝",
    "天猫",
    "美团",
    "拼多多",
    "PDD",
    "京东",
    "百度",
    "小红书",
    "快手",
    "华为",
    "荣耀",
    "米哈游",
    "滴滴",
    "网易",
    "携程",
    "哔哩哔哩",
    "B站",
    "Shopee",
    "微软",
    "Google",
    "Amazon",
    "Meta",
    "OpenAI",
]

ROLES = [
    "后端",
    "前端",
    "客户端",
    "安卓",
    "Android",
    "iOS",
    "测试",
    "算法",
    "机器学习",
    "AI",
    "大模型",
    "数据",
    "数据分析",
    "数据开发",
    "产品",
    "运营",
    "SRE",
    "DevOps",
    "全栈",
    "研发",
]

TOPICS = [
    "RAG",
    "LLM",
    "Transformer",
    "Python",
    "Java",
    "Go",
    "C++",
    "Rust",
    "JavaScript",
    "TypeScript",
    "SQL",
    "MySQL",
    "PostgreSQL",
    "Redis",
    "Kafka",
    "RocketMQ",
    "Flink",
    "Spark",
    "Hadoop",
    "Docker",
    "Kubernetes",
    "Linux",
    "网络",
    "操作系统",
    "数据库",
    "缓存",
    "消息队列",
    "微服务",
    "分布式",
    "一致性",
    "高并发",
    "检索",
    "推荐系统",
    "召回",
    "排序",
    "向量数据库",
    "Embedding",
    "LangChain",
    "FastAPI",
    "Spring",
    "React",
    "Vue",
    "PyTorch",
    "TensorFlow",
    "监控",
    "降级",
    "限流",
    "幂等",
    "容灾",
    "故障",
    "评测",
]

SECTION_KEYWORDS = {
    "education": ["教育", "education", "学历", "school"],
    "internships": ["实习", "internship", "工作经历", "experience", "经历"],
    "projects": ["项目", "project", "projects"],
    "skills": ["技能", "skill", "skills", "技术栈", "stack"],
    "strengths": ["特长", "优势", "亮点", "strength", "strengths"],
}

QUESTION_TYPE_HINTS = {
    "pressure": ["如果我问", "真的吗", "凭什么", "最关键", "证明", "到底负责", "边界", "批评", "同事"],
    "behavioral": ["冲突", "合作", "协作", "复盘", "失败", "成长", "推进", "沟通", "最有价值", "判断错"],
    "coding": ["手撕", "代码", "链表", "二叉树", "排序", "复杂度", "动态规划", "dfs", "bfs", "算法题"],
    "system-design": ["架构", "系统", "高可用", "降级", "扩容", "限流", "监控", "容灾", "分库分表", "一致性", "并发"],
    "fundamental": ["redis", "mysql", "sql", "kafka", "操作系统", "网络", "数据库", "缓存", "消息队列", "事务", "索引", "tcp", "http"],
    "project": ["项目", "设计", "优化", "链路", "性能", "召回", "重排", "评测", "服务", "检索"],
}

ROUND_HINTS = [
    ("hr面", "HR面"),
    ("hr", "HR面"),
    ("一面", "一面"),
    ("二面", "二面"),
    ("三面", "三面"),
    ("四面", "四面"),
    ("终面", "终面"),
    ("主管面", "主管面"),
    ("交叉面", "交叉面"),
    ("leader面", "Leader面"),
]


def clean_line(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^\s*#+\s*", "", text)
    text = re.sub(r"^\s*[-*+•]\s*", "", text)
    text = re.sub(r"^\s*\d+[.)、]\s*", "", text)
    return text.strip()


def looks_like_heading(text: str) -> str | None:
    raw = text.strip()
    normalized = clean_line(text).strip(":：").lower()
    if not normalized:
        return None
    heading_like = raw.startswith("#") or len(normalized) <= 18
    if not heading_like:
        return None
    for section, aliases in SECTION_KEYWORDS.items():
        if any(alias in normalized for alias in aliases):
            return section
    return None


def tokenize(text: str) -> list[str]:
    latin_tokens = re.findall(r"[A-Za-z][A-Za-z0-9.+#/_-]{1,}", text)
    cjk_tokens = re.findall(r"[\u4e00-\u9fff]{2,12}", text)
    return latin_tokens + cjk_tokens


def extract_keywords(text: str, limit: int = 20) -> list[str]:
    found = []
    lower = text.lower()
    for item in COMPANIES + ROLES + TOPICS:
        if item.lower() in lower:
            found.append(item)

    tokens = []
    for token in tokenize(text):
        if len(token) < 2:
            continue
        if token in found:
            continue
        if re.fullmatch(r"\d+", token):
            continue
        tokens.append(token)

    counter = Counter(found + tokens)
    keywords = []
    for word, _count in counter.most_common():
        if word not in keywords:
            keywords.append(word)
        if len(keywords) >= limit:
            break
    return keywords


def detect_company(text: str, fallback: str = "") -> str:
    lower = text.lower()
    for company in COMPANIES:
        if company.lower() in lower:
            return company
    return fallback


def detect_role(text: str, fallback: str = "") -> str:
    lower = text.lower()
    for role in ROLES:
        if role.lower() in lower:
            return role
    return fallback


def split_sentences(text: str) -> list[str]:
    chunks = re.split(r"[\n\r]+|(?<=[。！？?!])", text)
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def dedupe_keep_order(items: list[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        normalized = re.sub(r"\s+", " ", item).strip().lower()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        result.append(item.strip())
    return result


def normalize_for_dedupe(text: str) -> str:
    text = clean_line(text).lower()
    text = re.sub(r"[^\w\u4e00-\u9fff]+", "", text)
    return text


def extract_metrics(text: str) -> list[str]:
    patterns = [
        r"P\d+",
        r"\d+(?:\.\d+)?%",
        r"\d+(?:\.\d+)?\s*(?:ms|s|分钟|小时|天)",
        r"\d+(?:\.\d+)?\s*倍",
        r"\d+(?:\.\d+)?\s*(?:万|亿|k|K|m|M|g|G)(?![A-Za-z])",
    ]
    hits = []
    for pattern in patterns:
        hits.extend(re.findall(pattern, text))
    return dedupe_keep_order(hits)


def extract_technologies(text: str, limit: int = 12) -> list[str]:
    technologies = [keyword for keyword in extract_keywords(text, limit=limit * 2) if keyword in TOPICS]
    return technologies[:limit]


def extract_name_and_summary(text: str) -> tuple[str, str]:
    cleaned = clean_line(text)
    for delimiter in ("：", ":"):
        if delimiter in cleaned:
            head, tail = cleaned.split(delimiter, 1)
            head = head.strip()
            tail = tail.strip()
            if head and tail:
                return head, tail
    return cleaned[:24], cleaned


def detect_round(text: str) -> str:
    lower = text.lower()
    for raw, label in ROUND_HINTS:
        if raw in lower:
            return label
    return "未知轮次"


def detect_question_type(text: str) -> str:
    lower = text.lower()
    for question_type in ("pressure", "behavioral", "coding", "system-design", "fundamental", "project"):
        if any(hint in lower for hint in QUESTION_TYPE_HINTS[question_type]):
            return question_type
    return "project"


def summarize_keywords(items: list[str], limit: int = 10) -> list[str]:
    counter = Counter(items)
    return [keyword for keyword, _count in counter.most_common(limit)]
