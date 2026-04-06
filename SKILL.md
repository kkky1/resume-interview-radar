---
name: resume-interview-radar
description: Build personalized mock interviews by combining a candidate resume with real interview-experience material from Xiaohongshu via redbook, Nowcoder, and other public interview writeups. Use when Codex needs to ingest a resume, collect or normalize interview notes, generate project- and internship-specific follow-up questions, create a company- or role-targeted mock interview, or pressure-test a candidate using real big-tech interview patterns.
---

# Resume Interview Radar

## Overview

这个 skill 用来把“你的简历”变成“针对你这个人的模拟面试”。

它把两类信息合起来：
- 候选人画像：项目、实习、技术栈、特长、量化成果、失败与取舍。
- 外部信号：小红书、牛客、公开面经里的公司偏好、追问方式、轮次题型、热点知识点。

目标不是堆题库，而是把面经变成更像真实面试官的追问链。

## Quick Start

如果用户已经给了简历文本，并且只想要一套模拟面试，走最短路径：

```bash
python /path/to/resume-interview-radar/scripts/extract_resume_profile.py ./resume.md -o ./work/resume-profile.json
python /path/to/resume-interview-radar/scripts/plan_collection_queries.py ./work/resume-profile.json -o ./work/collection-plan.md --company 字节跳动 --role 后端
python /path/to/resume-interview-radar/scripts/normalize_interview_corpus.py ./raw-interviews -o ./work/interview-corpus.json --company 字节跳动 --role 后端
python /path/to/resume-interview-radar/scripts/build_interview_pack.py ./work/resume-profile.json ./work/interview-corpus.json -o ./work/mock-interview.md --company 字节跳动 --role 后端 --mode interviewer
python /path/to/resume-interview-radar/scripts/run_interviewer_session.py ./work/resume-profile.json ./work/interview-corpus.json --company 字节跳动 --role 后端 --question-count 6 --session-output ./work/interview-session.json --report-output ./work/interview-report.md
```

然后读取 `./work/mock-interview.md`，再人工补强成最终输出。

如果用户还没有面经素材，先去看 [references/source-playbook.md](references/source-playbook.md)。

如果你需要控制题型比例、追问深度、打分方式，去看 [references/question-design.md](references/question-design.md)。

## Workflow

### 1. Build the resume profile

优先让用户提供以下任一格式：
- Markdown 简历
- 纯文本简历
- 从 PDF 复制出来的文本

如果拿到的是 PDF 或图片：
- 优先先把内容转成文本，再运行本 skill 的脚本。
- 不要为了这个 skill 引入新的 OCR 依赖。

运行：

```bash
python /path/to/resume-interview-radar/scripts/extract_resume_profile.py ./resume.md -o ./work/resume-profile.json
```

脚本会提取：
- `projects`
- `internships`
- `skills`
- `strengths`
- `education`
- `keywords`

如果脚本漏掉了关键信息，直接手工修正 JSON，不要反复重写解析器。

### 2. Plan and collect interview material

v2 里优先先生成采集计划：

```bash
python /path/to/resume-interview-radar/scripts/plan_collection_queries.py ./work/resume-profile.json -o ./work/collection-plan.md --company 字节跳动 --role 后端
```

这个脚本会根据简历里的项目、实习、技术点自动给出：
- 推荐检索词
- `redbook` 命令
- 公开搜索兜底词

然后再真正去采集。

先按目标公司和岗位缩小范围，例如：
- `字节跳动 后端 面经`
- `腾讯 客户端 面经`
- `美团 算法实习 面经`

素材来源优先级：
1. 小红书：优先用 `redbook`
2. 牛客：优先用公开页面或用户导出的文本
3. 其他公开面经：博客、知乎、公众号、论坛整理帖

小红书工作流：

```bash
redbook search "字节跳动 后端 面经" --sort popular --json > ./raw-interviews/xhs-search-byte-backend.json
```

对有价值的结果继续抓取正文：
- 优先使用 `search` 返回的 `id + xsec_token` 生成新鲜 URL
- 再用 `redbook read <fresh-url> --json`
- 如果需要追问风格或评论区高频问题，再加 `redbook comments <fresh-url> --json`

牛客和其他来源工作流：
- 优先抓公开页面。
- 如果遇到登录、反爬、验证码、权限墙，不要绕过；改为让用户导出或粘贴内容。
- 把原始内容保存成 `.md`、`.txt` 或 `.json`，统一放到用户工作目录，例如 `./raw-interviews/`。

### 3. Normalize the corpus

把不同来源整理成统一语料：

```bash
python /path/to/resume-interview-radar/scripts/normalize_interview_corpus.py ./raw-interviews -o ./work/interview-corpus.json --company 字节跳动 --role 后端
```

这个脚本会：
- 读取目录中的 `.json`、`.md`、`.txt`
- 尝试识别平台、公司、岗位、关键词
- 提取问题句、轮次、题型线索、证据片段
- 去重重复语料
- 输出统一的 `documents[]`、`question_bank[]` 和统计摘要

不要把归一化语料写回 skill 目录；始终写到用户项目目录。

### 4. Generate the mock interview

运行：

```bash
python /path/to/resume-interview-radar/scripts/build_interview_pack.py ./work/resume-profile.json ./work/interview-corpus.json -o ./work/mock-interview.md --company 字节跳动 --role 后端 --max-questions 18 --mode interviewer
```

生成结果会包含：
- 候选人画像摘要
- 优先问题树
- 每道题的 `resume_anchor`
- 每道题的 `why`
- 每道题的 `source_signal`
- 每道题的 `follow_up_if_vague`
- 每道题的 `pressure_follow_up`
- 每道题的 `strong_answer_should_cover`

把脚本结果当成第一版草稿，不是最终成品。最终输出时要：
- 去重
- 合并同类问题
- 补齐追问链
- 调整顺序，让面试节奏更像真实轮次

### 5. Finalize the interviewer output

最终问题集默认按这个顺序组织：
1. 破冰与背景确认
2. 项目事实核验
3. 项目深挖
4. 实习追责与协作
5. 八股/基础知识
6. 场景设计题
7. 行为题
8. 压力追问

每道题尽量包含：
- `Question`
- `Why this is being asked`
- `What a strong answer should cover`
- `Follow-up if the answer is vague`

## Recommended Output Modes

### Mode A: Candidate-facing mock interview

适合直接练习。输出：
- 问题
- 追问
- 参考考察点

### Mode B: Interviewer playbook

适合导师或陪练。输出：
- 问题
- 出题依据
- 期待命中点
- 红旗回答
- 加压追问

### Mode D: Live interviewer session

适合真正的一问一答 mock。输出：
- 用户可选题目数量
- 连续提问
- 每题作答记录
- 整场严格评分
- 会话 JSON 和 Markdown 报告

### Mode C: Gap report

适合找短板。输出：
- 高频考点
- 简历覆盖度
- 缺失知识点
- 建议补强顺序

## v2 Notes

v2 比 v1 多了三个能力：
- 采集计划自动生成，不用手工想检索词。
- 归一化时生成 `question_bank`，把高频问题、轮次、题型聚合出来。
- 出题器支持 `candidate`、`interviewer`、`gap-report` 三种模式。

这次新增的“面试官版”能力：
- 新增 `run_interviewer_session.py`
- 用户可选题数
- 终端里一问一答
- 结束后给严格评分
- 可输出 JSON transcript 和 Markdown report

## Guardrails

- 不要声称抓到了付费、私有或登录后内容，除非用户明确提供。
- 不要绕过验证码、鉴权、权限墙或平台限制。
- `redbook` 依赖浏览器 Cookie 和非官方 API；如果不可用，退化为用户导出内容，不要卡住。
- 面经只能作为“信号”，不要把单条经验当作公司标准流程。
- 如果发现简历表述和外部问题完全不匹配，先生成“高风险追问清单”，再给完整 mock interview。

## Files In This Skill

- `scripts/extract_resume_profile.py`: 从简历文本提取结构化画像和 anchor cards
- `scripts/plan_collection_queries.py`: 根据简历生成 redbook / 公开搜索采集计划
- `scripts/normalize_interview_corpus.py`: 把多平台面经整理成统一 JSON，并构建 `question_bank`
- `scripts/build_interview_pack.py`: 结合画像和语料生成 interviewer-style 问题树
- `scripts/run_interviewer_session.py`: 连续提问、收集回答并输出严格评分报告
- `references/source-playbook.md`: 小红书 / 牛客 / 公开面经采集说明
- `references/question-design.md`: 题型分配、追问模板、打分建议
- `references/scoring-rubric.md`: 严格评分规则
