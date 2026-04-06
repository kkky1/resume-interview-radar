# Strict Scoring Rubric

This rubric is used by `scripts/run_interviewer_session.py`.

The goal is not to be "nice". The goal is to be useful.

## Overall Philosophy

Strict scoring should reward answers that are:
- specific
- owned by the candidate
- supported by evidence
- technically grounded
- thoughtful about tradeoffs
- clearly communicated

It should penalize answers that are:
- vague
- evasive
- purely conceptual
- team-only with no personal boundary
- too short to be credible

## Dimensions

### 1. Specificity — 20 points

Strong signals:
- gives concrete background and context
- describes what happened in sequence
- includes enough detail to be believable

Weak signals:
- abstract summary only
- "做了很多优化" with no details
- no concrete scenario

### 2. Ownership — 15 points

Strong signals:
- explains what "I" did
- makes personal responsibility explicit
- distinguishes self from team

Weak signals:
- only says "we"
- cannot explain role boundary
- cannot identify a personal contribution

### 3. Evidence — 15 points

Strong signals:
- includes metrics, latency, throughput, success rate, percentage, or user impact
- provides a before/after comparison

Weak signals:
- claims impact without proof
- no measurable outcome

### 4. Technical Depth — 20 points

Strong signals:
- names the real technical mechanism
- explains root cause or system behavior
- connects the answer back to the actual stack

Weak signals:
- only repeats buzzwords
- cannot explain why the design works
- cannot discuss failure modes

### 5. Tradeoff Thinking — 15 points

Strong signals:
- compares alternatives
- mentions costs, risk, fallback, or constraints
- explains why one choice was made over another

Weak signals:
- frames everything as obvious
- no mention of constraints
- no "why this over that"

### 6. Communication — 15 points

Strong signals:
- answer is structured
- easy to follow
- has a clear beginning, middle, and end

Weak signals:
- disorganized
- jumps between unrelated points
- does not answer the actual question

## Penalties

The script applies strict penalties for:

- no answer
- answer too short
- obvious "I don't know / I forgot / not sure" evasion
- only talking about team work without clarifying personal responsibility

## Verdict Bands

| Score | Verdict |
| --- | --- |
| 85-100 | 强通过 |
| 75-84 | 通过 |
| 65-74 | 临界 |
| 0-64 | 不通过 |

## How To Use The Report

After the session:
- review the lowest-scoring answers first
- rewrite those answers into stronger STAR-style stories
- add missing metrics, technical details, and tradeoff language
- run another session with the same or similar questions
