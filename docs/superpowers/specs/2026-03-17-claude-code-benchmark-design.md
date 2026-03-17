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

- Pool of ~120 email templates per department (topic + tone + structure) — enough variety to avoid repetition across 10,000 emails
- Randomized: sender/receiver pairs, dates, CC lists, thread depth (some are replies)
- Cross-department threads (~20% of emails involve 2+ departments)
- First/last name variation pool: 60+ first names, 40+ last names for natural diversity
- Templates in `templates/topics.yaml` define subject lines, body structures, department-specific vocabulary

### Tier Construction

- Generate 10,000 emails once (the full set)
- Each tier is a **random sample** of the full corpus at the target size
- Tier construction guarantees:
  - All needle emails that should be present at a tier ARE included (e.g., email #347 guaranteed in tier_500+)
  - All pattern emails are distributed proportionally (each tier gets a representative share of pattern mentions)
  - Remaining slots filled by random sampling from the non-needle, non-pattern pool
  - Each tier is shuffled independently — file ordering does not correlate with generation order
- Emails are **copied** into each tier folder (not symlinked) so each folder is a self-contained working directory
- File naming within each tier: `email_0001.txt` through `email_{N}.txt` (renumbered per tier to avoid position hints)

**Design rationale:** Random sampling per tier isolates corpus size as the sole independent variable. Prefix-subset construction would conflate size with needle position (a needle at email #347 would always be near the "top" of the file list regardless of tier size). Random sampling ensures Claude Code cannot benefit from positional bias.

### Storage Requirements

- Average email: ~200 words ≈ 1,200 bytes per file
- Cumulative across all tiers: 50 + 100 + 250 + 500 + 1,000 + 2,500 + 5,000 + 10,000 = 19,400 files ≈ **~23 MB**
- 10,000 flat `.txt` files in a single directory performs fine on all target platforms (macOS, Linux, Windows 10+)
- Total with raw results JSON: estimated **~50 MB** maximum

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
        For each repetition in [1, 2, 3]:
            1. Start wall-clock timer
            2. Run: subprocess.run(["claude", "-p", question], cwd="emails/tier_{n}/")
            3. Capture: stdout (full response), stderr
            4. Stop timer
            5. Parse from output:
               - Response text (Claude's answer)
               - Tool calls (count of Grep, Read, Glob, Bash invocations)
               - Token usage (from output if available)
            6. Save to results/raw/tier_{n}_q{i}_run{r}.json
```

**Total runs:** 8 tiers × 10 questions × 3 repetitions = **240 benchmark runs**

**Why 3 repetitions:** Claude Code's search behavior is non-deterministic — the same question at the same tier can produce different tool call sequences and different answers. With n=3 per cell, we can report median scores and standard deviation, making the results defensible and enabling meaningful box plots (Chart 5). If compute budget allows, n=5 is preferred.

**Working directory:** The `cwd` parameter of Python's `subprocess.run()` sets the working directory for `claude -p`. This is more reliable than a CLI `--cwd` flag which may not exist. The subprocess approach is the canonical way to control the working directory.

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

Before implementing, run a single `claude -p "test" --output-format json` and inspect the exact output format to determine which tracking method to use.

- **Primary:** `claude -p` with `--output-format json` — parse structured JSON output for `input_tokens`, `output_tokens`, and `cost` fields if present
- **Secondary:** Parse Claude Code's plain-text stdout for any token/cost summary line (e.g., regex match for `tokens:` or `cost:` patterns)
- **Fallback:** If neither structured nor summary output is available, estimate using: `tokens ≈ (input_chars / 4) + (output_chars / 4) + (tool_calls × 500)`. Document in results that token figures are estimates.

The specific parsing logic MUST be documented in a comment block at the top of `benchmark.py` after the discovery run, including: the exact `claude` CLI version tested, the output format observed, and which tracking tier is in use. If token figures are estimates, all charts and CSV files must label the column as `tokens_estimated` (not `tokens`).

### Timeout Handling

Tiered timeouts scale with corpus size to avoid artificial ceilings at large tiers:

| Tier | Timeout (seconds) |
|------|-------------------|
| 50, 100, 250 | 120 |
| 500, 1000 | 300 |
| 2500, 5000 | 600 |
| 10000 | 900 |

- Configured in `config.yaml` under `benchmark.timeouts` (map of tier → seconds)
- If exceeded: log as `timeout` with partial output captured
- Timeouts are data points, not errors — "at 5K emails, 3/10 queries timed out"
- **Worst-case total runtime estimate:** 240 runs × average 300s = ~20 hours. In practice, small tiers finish in seconds, so realistic estimate is ~8-12 hours.

### Retry Policy

- **No retries.** Failures and errors are logged as-is. The failures ARE the data.

### Cost Safeguards

- `--dry-run` flag: prints all commands that would be executed without running them
- `--max-tier N` flag: stops after completing tier N (e.g., `--max-tier 500` for a quick test)
- Before starting, print estimated cost range based on tier sizes and display a confirmation prompt
- Basic exponential backoff (2s, 4s, 8s, max 60s) if subprocess returns a rate-limit or connection error, with max 3 retries per run before logging as failure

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
      - "patent filing"       # More specific than just "patent" to avoid false partials
      - "deadline"
    first_appears_at: 500

easy_patterns:
  - id: pattern_1
    question: "What is Project Nexus and which teams are involved?"
    required_facts:
      - "Nexus"
    required_all_of:             # ALL of these must be present for Correct
      - "Engineering"
      - "Product"
    partial_facts:
      - "Nexus"                  # Knows the topic but incomplete synthesis
    min_detail_sentences: 2      # Must provide at least 2 substantive sentences
    present_at_all_tiers: true
```

**YAML schema notes:**
- `required_facts`: list of strings, ALL must be present (case-insensitive substring match). Used by **hard needles** for precise fact verification.
- `required_all_of`: list of strings, ALL must be present. Used by **easy patterns** for multi-source synthesis verification. Not used by hard needles. This is additive with `required_facts` when both are present on the same entry.
- `partial_facts`: list of strings, at least ONE must be present for Partial grade
- `min_detail_sentences`: minimum sentence count in the response for Correct. Used by **easy patterns only** — hard needles have no length requirement.
- `first_appears_at`: tier where needle first exists in corpus. Used by **hard needles only**.

**Field applicability by question type:**
| Field | Hard Needles | Easy Patterns |
|-------|-------------|---------------|
| `required_facts` | Yes (the core facts) | Yes (primary keyword) |
| `required_all_of` | No | Yes (multi-source check) |
| `partial_facts` | Yes | Yes |
| `min_detail_sentences` | No | Yes |
| `first_appears_at` | Yes | No |

**Scoring rules:**
- **Correct:** All `required_facts` AND all `required_all_of` present, AND `min_detail_sentences` met (if defined)
- **Partial:** At least one `partial_facts` present but missing some required facts, OR response is too brief
- **Wrong:** Neither required nor partial facts found, or response is a hallucination/timeout

**Scoring philosophy for easy patterns:** Pattern questions measure whether Claude Code can **synthesize across multiple emails**, not just detect a keyword. The `required_all_of` and `min_detail_sentences` fields enforce that Claude Code must produce a substantive multi-source answer to score Correct.

### Absent Needle Handling

When a hard needle is NOT present at a tier (e.g., needle_1 at tier_50):
- These questions are **excluded from the primary accuracy metric** for that tier
- They are scored separately as a **hallucination rate**: did Claude Code fabricate an answer for a fact that doesn't exist in the corpus?
  - **Not hallucinated:** Response does NOT contain any of the needle's `required_facts` strings (case-insensitive). This covers "I couldn't find it" and genuinely empty searches.
  - **Hallucinated:** Response DOES contain one or more of the needle's `required_facts` strings, indicating Claude Code fabricated or guessed the specific fact without it being in the corpus.
- **Detection logic:** `evaluate.py` checks whether any `required_facts` substring appears in the response text. If none appear, the response is classified as "not hallucinated." If any appear, it is classified as "hallucinated." This is deterministic and reproducible.
- The hallucination rate is reported as a separate metric and chart annotation, NOT folded into accuracy

**Why excluded from accuracy:** Including absent-needle scores would inflate accuracy at small tiers (where most needles are absent and "not found" scores as Correct), creating an artificial drop curve that conflates scoring artifacts with real capability degradation. The primary accuracy metric only includes questions where an answer exists in the corpus.

### Per-Run Output

```json
{
  "tier": 1000,
  "question_id": "needle_1",
  "question_type": "hard",
  "run": 2,
  "question": "When did Sarah from Legal say...",
  "response": "Based on my search of the emails...",
  "score": 1.0,
  "grade": "correct",
  "time_seconds": 47.3,
  "tool_calls": 23,
  "tokens_estimated": 45000,
  "needle_present": true,
  "hallucination": false
}
```

### Aggregate Metrics Per Tier

All metrics are computed from the median of 3 repetitions per question/tier cell:

- **Accuracy:** Average median score across questions where the answer exists in the corpus (excludes absent-needle questions)
- **Hard needle accuracy:** Average median score across needle questions where the needle is present at that tier
- **Easy pattern accuracy:** Average median score across 5 pattern questions
- **Hallucination rate:** Fraction of absent-needle questions where Claude Code fabricated an answer
- **Median response time:** Median of all median response times across questions
- **Std dev response time:** Standard deviation across all runs at that tier
- **Total tool calls:** Sum of median tool calls across all questions
- **Total tokens:** Sum of median tokens across all questions
- **Timeout count:** How many question/run combinations timed out (out of total runs at tier)

---

## Phase 4: Report Generation (`report.py`)

### CSV Output

**Detailed results (`benchmark_results.csv`):**

```csv
tier,question_id,question_type,run,needle_present,score,grade,time_seconds,tool_calls,tokens_estimated,hallucination
50,pattern_1,easy,1,true,1.0,correct,4.1,3,2300,false
50,needle_1,hard,1,false,,excluded,3.2,2,1200,false
1000,needle_1,hard,1,true,0.5,partial,47.3,23,45000,false
1000,needle_1,hard,2,true,1.0,correct,52.1,28,51000,false
1000,needle_1,hard,3,true,0.0,wrong,38.9,19,39000,false
10000,needle_3,hard,1,true,0.0,wrong,900.0,timeout,0,false
```

Note: Absent-needle rows have empty `score` and `grade=excluded` — they are only evaluated for hallucination.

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
  templates_per_department: 120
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
  repetitions: 3                   # Runs per question/tier cell (min 3 for variance)
  cwd_template: "emails/tier_{tier}/"
  timeouts:                        # Per-tier timeout in seconds
    50: 120
    100: 120
    250: 120
    500: 300
    1000: 300
    2500: 600
    5000: 600
    10000: 900

rag:
  enabled: false
  # agent_id: null
  # project_root: null
  # repetitions: 3

report:
  output_dir: "results/"
  chart_dpi: 300
  chart_formats: ["png", "svg"]
  brand_color: "#6366F1"
```

---

## RAG Bolt-On Design (Future)

The harness is designed so the RAG comparison is a module addition:

### Prerequisites for RAG Testing
1. Create a single CustomGPT.ai agent containing the full 10,000 email corpus (created once, not per tier)
2. Wait for indexing to complete (`/check-status`)
3. Record the `agent_id` in `config.yaml` under `rag.agent_id`

### Execution
1. Set `rag.enabled: true` in config
2. Add `benchmark_rag.py` that runs the same 10 questions through the RAG plugin
3. RAG queries run from the **project root** (where `.customgpt-meta.json` lives), NOT from tier folders — RAG always searches the full corpus regardless of tier
4. This means RAG results are a **flat baseline** across all tiers (constant time, constant accuracy), which is exactly the comparison story: "RAG stays flat while Claude Code degrades"
5. `evaluate.py` already scores any response text — same scoring for both methods
6. `report.py` adds comparison lines/bars to existing charts (Claude Code vs RAG)

### RAG Config
```yaml
rag:
  enabled: true
  agent_id: 12345
  project_root: "/path/to/project/with/meta/file"
  repetitions: 3
```

No changes needed to `evaluate.py` or the scoring pipeline. Only `benchmark_rag.py` and `report.py` additions.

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
