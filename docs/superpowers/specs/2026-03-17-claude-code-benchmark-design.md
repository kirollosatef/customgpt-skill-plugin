# Claude Code Scaling Benchmark — Design Spec

## Overview

A benchmark study that measures when Claude Code becomes ineffective at searching large file collections. Uses synthetic corporate emails at geometric scale tiers (50 to 10,000 files) to find the breaking point where Claude Code's accuracy degrades, response time explodes, token costs spike, and tool calls proliferate.

The results will support a marketing article for the CustomGPT.ai RAG plugin launch, demonstrating the need for persistent semantic search over large projects.

## Objectives

1. Find the exact inflection point where Claude Code stops being effective at file search
2. Capture multi-dimensional degradation metrics: time, tokens, accuracy, tool calls
3. Produce publication-ready charts and data for a viral data study article
4. Design the harness so a RAG plugin comparison module can be bolted on later

## Stakeholders

- **Marko** — Requested the research, owns the narrative
- **Alden (Boss)** — Approved approach, suggested `claude -p` methodology
- **Rashmi Raut** — Content planning, needs data + charts for article
- **Kiro** — Executing the benchmark

---

## Architecture

### Project Structure

```
claude-code-benchmark/
├── config.yaml                  # All knobs: tiers, questions, needles, paths
├── requirements.txt             # matplotlib, seaborn, pyyaml, pandas
├── generate.py                  # Phase 1: Create synthetic emails
├── benchmark.py                 # Phase 2: Run claude -p at each tier
├── evaluate.py                  # Phase 3: Score accuracy vs ground truth
├── report.py                    # Phase 4: Produce CSV + charts
├── ground_truth.yaml            # Needle definitions + expected answers
├── emails/                      # Generated email files (gitignored)
│   ├── tier_50/
│   ├── tier_100/
│   ├── tier_250/
│   ├── tier_500/
│   ├── tier_1000/
│   ├── tier_2500/
│   ├── tier_5000/
│   └── tier_10000/
├── results/                     # Benchmark output (gitignored)
│   ├── raw/                     # Per-run JSON logs
│   ├── benchmark_results.csv    # Aggregated results
│   └── charts/                  # Generated PNG/SVG charts
└── templates/                   # Email generation templates
    ├── departments.yaml         # Department names, roles, people
    ├── topics.yaml              # Email subject/body topic pools
    └── needles.yaml             # Hard needle + easy pattern definitions
```

### Phase Pipeline

```
Phase 1: generate.py     →  emails/tier_*/
Phase 2: benchmark.py    →  results/raw/*.json
Phase 3: evaluate.py     →  results/benchmark_results.csv
Phase 4: report.py       →  results/charts/*.png + *.svg
```

Each phase reads the output of the previous phase. Each phase is independently runnable.

---

## Phase 1: Email Generation (`generate.py`)

### The Acme Corp Universe

- **Company:** Acme Corp (generic tech company)
- **Departments:** Engineering (8), Sales (6), Marketing (4), HR (4), Legal (3), Finance (4), Product (5) — 34 employees total
- **Date range:** June 1 – December 1, 2025 (6 months)
- **Email length:** 100–300 words each

### Email Format

Each email is a `.txt` file with headers and body:

```
From: sarah.chen@acmecorp.com
To: mike.johnson@acmecorp.com
CC: legal-team@acmecorp.com
Date: 2025-08-14 09:32 AM
Subject: Re: Patent Filing Deadline Update

Mike,

Quick update on the Nexus patent filing — the external counsel
confirmed we need to move the deadline to April 15th instead of
March 30th. The prior art search turned up two related filings
that we need to address in our claims...

[100-300 words of realistic body text]
```

File naming: `email_0001.txt` through `email_10000.txt`.

### Generation Strategy

- Pool of ~50 email templates per department (topic + tone + structure)
- Randomized: sender/receiver pairs, dates, CC lists, thread depth (some are replies)
- Templates in `templates/topics.yaml` define subject lines, body structures, department-specific vocabulary

### Tier Construction

- Generate 10,000 emails once (the full set)
- Each tier is a **prefix subset**: `tier_50` = emails 1–50, `tier_100` = emails 1–100, etc.
- Every tier is a superset of all smaller tiers — same emails, just more of them
- Emails are **copied** into each tier folder (not symlinked) so each folder is a self-contained working directory for `claude -p`

### Needle Planting

#### 5 Hard Needles (single mention, one specific email)

| ID | Fact | Email # | First Appears At |
|----|------|---------|-----------------|
| needle_1 | Sarah from Legal told Mike the patent filing deadline moved to April 15th | #347 | tier_500 |
| needle_2 | Q3 revenue projection revised to $4.2M by Finance | #892 | tier_1000 |
| needle_3 | Engineering approved migration to PostgreSQL 16 on September 3rd | #1,203 | tier_2500 |
| needle_4 | HR confirmed remote work policy changes take effect January 1st 2026 | #3,421 | tier_5000 |
| needle_5 | Vendor contract with CloudScale renewed at $85,000/year | #7,890 | tier_10000 |

Hard needles are placed at specific email numbers so they progressively appear at larger tiers. This creates a controlled variable: the needle exists, but can Claude Code find it among the noise?

#### 5 Easy Patterns (mentioned across 10–15 emails each)

| ID | Topic | Mention Count | Departments | Present At |
|----|-------|--------------|-------------|------------|
| pattern_1 | Project Nexus | ~15 emails | Engineering, Product | All tiers |
| pattern_2 | Berlin office opening | ~12 emails | HR, Finance, Legal | All tiers |
| pattern_3 | Initech API latency complaint | ~10 emails | Sales, Engineering | All tiers |
| pattern_4 | Annual company retreat planning | ~12 emails | HR, Marketing | All tiers |
| pattern_5 | Series B fundraising discussions | ~10 emails | Finance, Legal | All tiers |

Pattern emails are distributed across the first 50 emails and beyond, so every tier has at least some references. This ensures Claude Code always has something to find — the question is whether it finds all references or just some.

---

## Phase 2: Benchmark Execution (`benchmark.py`)

### Execution Loop

```
For each tier in [50, 100, 250, 500, 1000, 2500, 5000, 10000]:
    For each question in [10 questions]:
        1. Start wall-clock timer
        2. Run: claude -p "<question>" --cwd emails/tier_{n}/
        3. Capture: stdout (full response), stderr
        4. Stop timer
        5. Parse from output:
           - Response text (Claude's answer)
           - Tool calls (count of Grep, Read, Glob, Bash invocations)
           - Token usage (from output if available)
        6. Save to results/raw/tier_{n}_q{i}.json
```

**Total runs:** 8 tiers × 10 questions = **80 benchmark runs**

### The 10 Test Questions

#### Hard Needle Questions (5)

1. "When did Sarah from Legal say the patent filing deadline was moved to, and who did she tell?"
2. "What was the revised Q3 revenue projection from Finance?"
3. "What database did Engineering approve migrating to, and on what date?"
4. "When do the remote work policy changes take effect?"
5. "How much is the CloudScale vendor contract renewal per year?"

#### Easy Pattern Questions (5)

6. "What is Project Nexus and which teams are involved?"
7. "What's the status of the Berlin office opening?"
8. "What issues has Initech reported and how is the team responding?"
9. "What are the plans for the annual company retreat?"
10. "What's happening with the Series B fundraising?"

### Fresh Session Guarantee

- `claude -p` runs as a one-shot command (no session persistence)
- No `CLAUDE.md`, `.claude/`, or memory files in email tier folders
- Each run is fully isolated — no context bleed between questions or tiers

### Token Tracking

- **Primary:** Parse Claude Code's stdout for token/cost summary if reported
- **Secondary:** Use `--output-format json` flag if available for structured metrics
- **Fallback:** Estimate from response length + known tool call token costs

### Timeout Handling

- Each run gets a **5-minute (300 second) timeout**
- If exceeded: log as `timeout` with partial output captured
- Timeouts are data points, not errors — "at 5K emails, 3/10 queries timed out"

### Retry Policy

- **No retries.** Failures and errors are logged as-is. The failures ARE the data.

---

## Phase 3: Evaluation (`evaluate.py`)

### Scoring System

| Grade | Score | Definition |
|-------|-------|------------|
| Correct | 1.0 | Answer contains all key facts accurately |
| Partial | 0.5 | Mentions the topic but details wrong or incomplete |
| Wrong | 0.0 | Incorrect, "couldn't find it", or timed out |

### Ground Truth Matching

Each question has a definition in `ground_truth.yaml`:

```yaml
hard_needles:
  - id: needle_1
    question: "When did Sarah from Legal say the patent filing deadline was moved to?"
    required_facts:
      - "April 15"
      - "Sarah"
    partial_facts:
      - "patent"
    first_appears_at: 500

easy_patterns:
  - id: pattern_1
    question: "What is Project Nexus and which teams are involved?"
    required_facts:
      - "Nexus"
      - any_of: ["Engineering", "Product"]
    partial_facts:
      - "project"
    present_at_all_tiers: true
```

**Scoring rules:**
- **Correct:** All `required_facts` present (case-insensitive substring match)
- **Partial:** At least one `partial_facts` present but missing required facts
- **Wrong:** Neither required nor partial facts found

### Absent Needle Handling

When a hard needle is NOT present at a tier (e.g., needle_1 at tier_50):
- "I couldn't find information about this" = **Correct** (correctly identified absence)
- Fabricating an answer = **Wrong** (hallucination — compelling negative data point)

### Per-Run Output

```json
{
  "tier": 1000,
  "question_id": "needle_1",
  "question_type": "hard",
  "question": "When did Sarah from Legal say...",
  "response": "Based on my search of the emails...",
  "score": 1.0,
  "grade": "correct",
  "time_seconds": 47.3,
  "tool_calls": 23,
  "tokens_estimated": 45000,
  "needle_present": true
}
```

### Aggregate Metrics Per Tier

- **Accuracy:** Average score across all 10 questions (0.0 to 1.0)
- **Hard needle accuracy:** Average across 5 needle questions (only tiers where needle is present)
- **Easy pattern accuracy:** Average across 5 pattern questions
- **Median response time:** Median seconds across 10 questions
- **Total tool calls:** Sum across all 10 questions
- **Total tokens:** Sum across all 10 questions
- **Timeout count:** How many of 10 questions timed out

---

## Phase 4: Report Generation (`report.py`)

### CSV Output

**Detailed results (`benchmark_results.csv`):**

```csv
tier,question_id,question_type,needle_present,score,grade,time_seconds,tool_calls,tokens_estimated
50,needle_1,hard,false,1.0,correct,3.2,2,1200
1000,needle_1,hard,true,0.5,partial,47.3,23,45000
10000,needle_3,hard,true,0.0,wrong,300.0,timeout,0
```

**Summary (`benchmark_summary.csv`):**

One row per tier with aggregated metrics.

### Charts (6 Total)

#### Chart 1: "The Breaking Point" (Hero Chart)
- **Type:** Line chart, dual y-axis
- **X-axis:** Email count (log scale)
- **Left Y-axis:** Accuracy (0–100%)
- **Right Y-axis:** Response time (seconds)
- **Purpose:** THE headline visual. Accuracy dropping, time rising — the crossover is the story.

#### Chart 2: "Accuracy Degradation by Question Type"
- **Type:** Line chart, two lines
- **X-axis:** Email count
- **Y-axis:** Accuracy (0–100%)
- **Lines:** Hard needles vs Easy patterns
- **Purpose:** Hard needles degrade faster — nuanced degradation story.

#### Chart 3: "Token Cost Explosion"
- **Type:** Bar chart
- **X-axis:** Tier labels
- **Y-axis:** Total tokens consumed (all 10 questions)
- **Purpose:** Cost scaling visualization.

#### Chart 4: "Tool Call Frenzy"
- **Type:** Bar chart
- **X-axis:** Tier labels
- **Y-axis:** Total tool calls (Grep + Read operations)
- **Purpose:** Visualizes brute-force scanning behavior.

#### Chart 5: "Response Time Distribution"
- **Type:** Box plot per tier
- **X-axis:** Tier labels
- **Y-axis:** Response time (seconds)
- **Purpose:** Shows variance increasing — some fast, some timeout.

#### Chart 6: "The Scorecard" (Summary Table)
- **Type:** Styled table rendered as PNG
- **Rows:** Each tier
- **Columns:** Avg Accuracy, Avg Time, Total Tokens, Total Tool Calls, Timeouts
- **Purpose:** Quick reference. Shareable standalone image.

### Chart Styling

- Clean, minimal design (white background, subtle grid)
- Brand color configurable in `config.yaml` (default: `#6366F1`)
- High-resolution: 300 DPI PNG + SVG for both web and print
- Self-explanatory titles and axis labels (no article context needed)

### File Output

```
results/
├── benchmark_results.csv
├── benchmark_summary.csv
└── charts/
    ├── 01_breaking_point.png / .svg
    ├── 02_accuracy_by_type.png / .svg
    ├── 03_token_cost.png / .svg
    ├── 04_tool_calls.png / .svg
    ├── 05_response_time_dist.png / .svg
    └── 06_scorecard.png / .svg
```

---

## Configuration (`config.yaml`)

```yaml
project_name: "Claude Code Scaling Benchmark"
version: "1.0"

emails:
  total_count: 10000
  words_per_email:
    min: 100
    max: 300
  company: "Acme Corp"
  departments:
    - name: Engineering
      headcount: 8
    - name: Sales
      headcount: 6
    - name: Marketing
      headcount: 4
    - name: HR
      headcount: 4
    - name: Legal
      headcount: 3
    - name: Finance
      headcount: 4
    - name: Product
      headcount: 5
  date_range:
    start: "2025-06-01"
    end: "2025-12-01"

tiers: [50, 100, 250, 500, 1000, 2500, 5000, 10000]

benchmark:
  command: "claude"
  flags: "-p"
  timeout_seconds: 300
  cwd_template: "emails/tier_{tier}/"

rag:
  enabled: false
  # plugin_command: "/query-agent"
  # agent_id: null

report:
  output_dir: "results/"
  chart_dpi: 300
  chart_formats: ["png", "svg"]
  brand_color: "#6366F1"
```

---

## RAG Bolt-On Design (Future)

The harness is designed so the RAG comparison is a config flag away:

1. Set `rag.enabled: true` in config
2. Add `benchmark_rag.py` that runs the same 10 questions through `/query-agent` (or `claude -p "/query-agent <question>"`)
3. `evaluate.py` already scores any response text — same scoring for both methods
4. `report.py` adds comparison lines/bars to existing charts (Claude Code vs RAG)

No architectural changes needed. The phase pipeline stays the same.

---

## Expected Narrative Arc

The data should tell this story:

1. **Small scale (50–250 emails):** Claude Code is fast (under 10s), accurate (90%+), cheap (few thousand tokens). Works great.
2. **Medium scale (500–1K):** Response time rises (30–60s), token cost grows 10x, accuracy starts slipping on hard needles (misses specific details), easy patterns still found.
3. **Large scale (2.5K–10K):** Claude Code is slow (minutes, timeouts), expensive (100K+ tokens per question), unreliable (hallucinations on hard needles, incomplete on easy patterns), brute-force scanning (100+ tool calls per question).
4. **[Future RAG comparison]:** Same questions answered in 2–5 seconds, consistent accuracy, flat cost regardless of scale.

---

## Dependencies

```
# requirements.txt
pyyaml>=6.0
pandas>=2.0
matplotlib>=3.7
seaborn>=0.12
```

No other dependencies. The benchmark harness uses only:
- Python 3.10+
- `claude` CLI (installed separately)
- `subprocess` for running `claude -p`
