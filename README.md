# Resume Interview Radar

`resume-interview-radar` is a Codex skill and lightweight Python toolkit for turning a resume plus public interview writeups into a personalized mock interview.

It is designed for Chinese big-tech interview prep scenarios such as:
- Xiaohongshu / 小红书 interview notes collected with `redbook`
- Nowcoder / 牛客面经 copied or exported as text
- Public blog/forum interview recaps

The toolkit focuses on one core idea:

> Do not ask random questions. Ask questions that are anchored in the candidate's own resume and sharpened by real interview patterns.

## What It Can Do

- Extract a structured candidate profile from a resume
- Generate collection plans for Xiaohongshu and public interview-note searches
- Normalize multi-source interview notes into a shared corpus
- Build interviewer-style question trees from the resume plus corpus
- Run a live interviewer-mode mock interview in the terminal
- Produce a strict scoring report after the Q&A session

## Repository Structure

```text
resume-interview-radar/
  SKILL.md
  README.md
  agents/openai.yaml
  references/
    question-design.md
    scoring-rubric.md
    source-playbook.md
  scripts/
    build_interview_pack.py
    common.py
    extract_resume_profile.py
    normalize_interview_corpus.py
    plan_collection_queries.py
    run_interviewer_session.py
```

## Install / Use As A Codex Skill

This repository is already structured as a local Codex skill. If it is placed under:

```text
~/.codex/skills/resume-interview-radar
```

you can invoke it in Codex-style conversations with:

```text
用 $resume-interview-radar 根据我的简历和字节后端面经，给我做一轮 mock interview
```

## Python Requirements

- Python 3.10+
- No third-party Python dependencies required

## Typical Workflow

### 1. Extract a resume profile

```bash
python scripts/extract_resume_profile.py ./resume.md -o ./work/resume-profile.json
```

### 2. Generate a collection plan

```bash
python scripts/plan_collection_queries.py ./work/resume-profile.json -o ./work/collection-plan.md --company 字节跳动 --role 后端
```

This creates:
- suggested query strings
- `redbook` commands
- public search fallback queries

### 3. Collect raw interview notes

Example with `redbook`:

```bash
redbook search "字节跳动 后端 面经" --sort popular --json > ./raw-interviews/xhs-search-byte-backend.json
```

You can also drop:
- copied Nowcoder posts as `.md`
- public interview notes as `.txt`
- exported JSON files

into `./raw-interviews/`.

### 4. Normalize the interview corpus

```bash
python scripts/normalize_interview_corpus.py ./raw-interviews -o ./work/interview-corpus.json --company 字节跳动 --role 后端
```

The output includes:
- `documents`
- `question_bank`
- `stats.hot_topics`
- `stats.type_distribution`
- `stats.round_distribution`

### 5. Build an interviewer-style mock interview pack

```bash
python scripts/build_interview_pack.py ./work/resume-profile.json ./work/interview-corpus.json -o ./work/mock-interview.md --company 字节跳动 --role 后端 --mode interviewer --max-questions 12
```

Available modes:
- `candidate`
- `interviewer`
- `gap-report`

## Interactive Interviewer Mode

This is the "面试官版" flow.

It asks questions one by one, records the candidate's answers, then outputs a strict scoring report.

### Run

```bash
python scripts/run_interviewer_session.py ./work/resume-profile.json ./work/interview-corpus.json --company 字节跳动 --role 后端 --question-count 6 --session-output ./work/interview-session.json --report-output ./work/interview-report.md
```

If `--question-count` is omitted, the script prompts the user to choose the number of questions.

### Interaction Rules

- Each question is asked sequentially
- The candidate answers in the terminal
- Enter `END` on a single line to finish the current answer
- Enter `SKIP` on the first line to skip a question

### Outputs

- JSON transcript via `--session-output`
- Markdown strict-scoring report via `--report-output`
- Console summary at the end of the session

## Strict Scoring

The interviewer-mode script uses a deliberately strict heuristic rubric.

It scores answers on:
- specificity
- ownership
- evidence
- technical depth
- tradeoff thinking
- communication

It also applies penalties for:
- empty answers
- vague / evasive phrasing
- answers that are too short
- only saying "we" without clarifying "I"

See [references/scoring-rubric.md](references/scoring-rubric.md) for the detailed rubric.

## Example Use Cases

### Case 1: Resume-driven mock interview

```bash
python scripts/build_interview_pack.py ./work/resume-profile.json ./work/interview-corpus.json -o ./work/mock-interview.md --company 腾讯 --role 后端 --mode interviewer --max-questions 10
```

### Case 2: Live session with scoring

```bash
python scripts/run_interviewer_session.py ./work/resume-profile.json ./work/interview-corpus.json --company 美团 --role 算法 --question-count 8 --session-output ./work/session.json --report-output ./work/report.md
```

### Case 3: Gap analysis before practicing

```bash
python scripts/build_interview_pack.py ./work/resume-profile.json ./work/interview-corpus.json -o ./work/gap-report.md --company 字节跳动 --role 后端 --mode gap-report --max-questions 8
```

## Design Principles

- Prefer public/exported material over brittle scraping
- Prefer resume-anchored follow-up questions over generic question banks
- Prefer small, reviewable scripts over heavyweight dependencies
- Treat interview notes as signals, not absolute truth

## Limitations

- Question classification is heuristic, not embedding-based
- Scoring is strict but still heuristic, not an LLM evaluator
- Xiaohongshu collection depends on `redbook` and a working browser login state
- This repository does not bypass login walls, captchas, or platform restrictions

## Related Files

- [SKILL.md](SKILL.md)
- [references/source-playbook.md](references/source-playbook.md)
- [references/question-design.md](references/question-design.md)
- [references/scoring-rubric.md](references/scoring-rubric.md)
