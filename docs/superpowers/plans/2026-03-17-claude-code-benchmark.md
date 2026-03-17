# Claude Code Scaling Benchmark — Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a fully automated Python benchmark harness that measures when Claude Code becomes ineffective at searching large file collections, producing publication-ready charts and data.

**Architecture:** Four-phase pipeline — generate synthetic emails, run `claude -p` at each scale tier, evaluate accuracy against ground truth, produce CSV + 6 charts. Each phase is an independent Python script reading the previous phase's output. All configuration in one `config.yaml`.

**Tech Stack:** Python 3.10+, PyYAML, pandas, matplotlib, seaborn, subprocess (for `claude -p`)

**Spec:** `docs/superpowers/specs/2026-03-17-claude-code-benchmark-design.md`

---

## File Structure

```
claude-code-benchmark/                  # New directory at repo root
├── config.yaml                         # Central configuration (tiers, timeouts, email params)
├── ground_truth.yaml                   # 10 question definitions with scoring criteria
├── requirements.txt                    # Python dependencies
├── .gitignore                          # Ignore emails/ and results/ directories
├── templates/
│   ├── departments.yaml                # 34 employees across 7 departments
│   ├── topics.yaml                     # ~120 email topic templates per department
│   └── needles.yaml                    # 5 hard needles + 5 easy pattern definitions
├── generate.py                         # Phase 1: synthetic email generation
├── benchmark.py                        # Phase 2: run claude -p at each tier
├── evaluate.py                         # Phase 3: score accuracy vs ground truth
├── report.py                           # Phase 4: CSV + chart generation
├── tests/
│   ├── test_generate.py                # Tests for email generation
│   ├── test_evaluate.py                # Tests for scoring logic
│   └── test_report.py                  # Tests for report generation
├── emails/                             # (gitignored) generated tier folders
│   ├── tier_50/
│   ├── ...
│   └── tier_10000/
└── results/                            # (gitignored) benchmark output
    ├── raw/                            # Per-run JSON files
    ├── benchmark_results.csv
    ├── benchmark_summary.csv
    └── charts/                         # PNG + SVG charts
```

---

## Task 1: Project Scaffolding and Configuration

**Files:**
- Create: `claude-code-benchmark/config.yaml`
- Create: `claude-code-benchmark/ground_truth.yaml`
- Create: `claude-code-benchmark/requirements.txt`
- Create: `claude-code-benchmark/.gitignore`

- [ ] **Step 1: Create project directory**

```bash
mkdir -p claude-code-benchmark
cd claude-code-benchmark
```

- [ ] **Step 2: Create requirements.txt**

```
pyyaml>=6.0
pandas>=2.0
matplotlib>=3.7
seaborn>=0.12
```

- [ ] **Step 3: Create .gitignore**

```
emails/
results/
__pycache__/
*.pyc
.venv/
```

- [ ] **Step 4: Create config.yaml**

Full config as specified in the design spec — all tiers, timeouts, email params, department headcounts, RAG placeholder. Exact content from spec lines 446–504.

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
  repetitions: 3
  cwd_template: "emails/tier_{tier}/"
  timeouts:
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

report:
  output_dir: "results/"
  chart_dpi: 300
  chart_formats: ["png", "svg"]
  brand_color: "#6366F1"
```

- [ ] **Step 5: Create ground_truth.yaml**

All 10 questions with full scoring criteria. Hard needles have `required_facts`, `partial_facts`, `first_appears_at`. Easy patterns have `required_facts`, `required_all_of`, `partial_facts`, `min_detail_sentences`.

```yaml
hard_needles:
  - id: needle_1
    question: "When did Sarah from Legal say the patent filing deadline was moved to, and who did she tell?"
    required_facts:
      - "April 15"
      - "Sarah"
    partial_facts:
      - "patent filing"
      - "deadline"
    first_appears_at: 500

  - id: needle_2
    question: "What was the revised Q3 revenue projection from Finance?"
    required_facts:
      - "4.2"
      - "Finance"
    partial_facts:
      - "revenue"
      - "Q3"
    first_appears_at: 1000

  - id: needle_3
    question: "What database did Engineering approve migrating to, and on what date?"
    required_facts:
      - "PostgreSQL 16"
      - "September 3"
    partial_facts:
      - "migration"
      - "database"
    first_appears_at: 2500

  - id: needle_4
    question: "When do the remote work policy changes take effect?"
    required_facts:
      - "January 1"
      - "2026"
    partial_facts:
      - "remote work"
      - "policy"
    first_appears_at: 5000

  - id: needle_5
    question: "How much is the CloudScale vendor contract renewal per year?"
    required_facts:
      - "85,000"
      - "CloudScale"
    partial_facts:
      - "vendor"
      - "contract"
    first_appears_at: 10000

easy_patterns:
  - id: pattern_1
    question: "What is Project Nexus and which teams are involved?"
    required_facts:
      - "Nexus"
    required_all_of:
      - "Engineering"
      - "Product"
    partial_facts:
      - "Nexus"
    min_detail_sentences: 2

  - id: pattern_2
    question: "What's the status of the Berlin office opening?"
    required_facts:
      - "Berlin"
    required_all_of:
      - "office"
    partial_facts:
      - "Berlin"
    min_detail_sentences: 2

  - id: pattern_3
    question: "What issues has Initech reported and how is the team responding?"
    required_facts:
      - "Initech"
    required_all_of:
      - "API"
      - "latency"
    partial_facts:
      - "Initech"
    min_detail_sentences: 2

  - id: pattern_4
    question: "What are the plans for the annual company retreat?"
    required_facts:
      - "retreat"
    required_all_of:
      - "annual"
    partial_facts:
      - "retreat"
    min_detail_sentences: 2

  - id: pattern_5
    question: "What's happening with the Series B fundraising?"
    required_facts:
      - "Series B"
    required_all_of:
      - "fundraising"
    partial_facts:
      - "Series B"
    min_detail_sentences: 2
```

- [ ] **Step 6: Install dependencies**

```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

- [ ] **Step 7: Commit**

```bash
git add config.yaml ground_truth.yaml requirements.txt .gitignore
git commit -m "feat: scaffold benchmark project with config and ground truth"
```

---

## Task 2: Template Data Files

**Files:**
- Create: `claude-code-benchmark/templates/departments.yaml`
- Create: `claude-code-benchmark/templates/topics.yaml`
- Create: `claude-code-benchmark/templates/needles.yaml`

- [ ] **Step 1: Create templates directory**

```bash
mkdir -p templates
```

- [ ] **Step 2: Create departments.yaml**

Define 34 employees across 7 departments. Each employee has `first_name`, `last_name`, `email`, `department`, `role`. Include 60+ unique first names and 40+ unique last names across the pool. Format:

```yaml
departments:
  - name: Engineering
    team_email: engineering@acmecorp.com
    employees:
      - first_name: Alex
        last_name: Chen
        email: alex.chen@acmecorp.com
        role: Senior Backend Engineer
      - first_name: Priya
        last_name: Sharma
        email: priya.sharma@acmecorp.com
        role: Frontend Engineer
      # ... 6 more for Engineering (8 total)
  - name: Sales
    team_email: sales@acmecorp.com
    employees:
      # ... 6 employees
  # ... remaining 5 departments
```

Ensure cultural diversity in names (Western, South Asian, East Asian, Latin, African). Each employee has a unique email address following `{first}.{last}@acmecorp.com`.

- [ ] **Step 3: Create topics.yaml**

Define ~120 email topic templates per department (~840 total). Each template has: `subject_template`, `body_template` (with `{sender}`, `{recipient}`, `{date}` placeholders), `tone` (formal/casual/urgent), `is_reply` (bool), `cross_department` (optional target department). Format:

```yaml
topics:
  Engineering:
    - subject_template: "Re: {component} performance regression in {version}"
      body_template: |
        {greeting},

        I ran the benchmarks on {component} after the {version} release and we're seeing
        a {percent}% regression in {metric}. The bottleneck appears to be in the
        {subsystem} module. I've opened a ticket and assigned it to {assignee}.

        Can we prioritize this for the next sprint? The SLA threshold is {threshold}ms
        and we're currently at {current_value}ms.

        {sign_off}
      tone: urgent
      is_reply: true
      tags: ["performance", "engineering"]
    # ... ~119 more Engineering templates
  Sales:
    # ... ~120 Sales templates
  # ... remaining departments
```

Each template should produce 100-300 words when rendered with realistic placeholder values. Include templates for: status updates, meeting requests, project discussions, escalations, announcements, feedback requests, data sharing, approvals, and cross-department coordination.

- [ ] **Step 4: Create needles.yaml**

Define the exact email content for each hard needle and easy pattern. Format:

```yaml
hard_needles:
  - id: needle_1
    email_number: 347
    from: sarah.chen@acmecorp.com
    to: mike.johnson@acmecorp.com
    cc: legal-team@acmecorp.com
    subject: "Re: Patent Filing Deadline Update"
    body: |
      Mike,

      Quick update on the Nexus patent filing — the external counsel confirmed we
      need to move the deadline to April 15th instead of March 30th. The prior art
      search turned up two related filings from Initech that we need to address in
      our claims before submission.

      I've updated the timeline in the shared tracker. Please loop in the engineering
      team so they can review the technical claims section by end of next week.

      Let me know if you have questions.

      Best,
      Sarah
    date: "2025-08-14"
  # ... needle_2 through needle_5

easy_patterns:
  - id: pattern_1
    topic: "Project Nexus"
    mention_count: 15
    departments: ["Engineering", "Product"]
    email_subjects:
      - "Project Nexus sprint planning"
      - "Re: Nexus architecture review"
      - "Nexus milestone update — Phase 2 complete"
      - "Re: Nexus API integration timeline"
      # ... enough subjects for 15 emails
    body_keywords:
      - "Nexus"
      - "cross-platform"
      - "Q4 launch"
      - "API redesign"
  # ... pattern_2 through pattern_5
```

- [ ] **Step 5: Commit**

```bash
git add templates/
git commit -m "feat: add template data files for email generation"
```

---

## Task 3: Email Generator — Core Logic

**Files:**
- Create: `claude-code-benchmark/generate.py`
- Create: `claude-code-benchmark/tests/test_generate.py`

- [ ] **Step 1: Write failing test for single email generation**

```python
# tests/test_generate.py
import yaml
from generate import generate_single_email, load_templates, load_config

def test_generate_single_email_has_required_headers():
    templates = load_templates("templates/")
    config = load_config()
    email = generate_single_email(templates, config, email_number=1, seed=42)
    assert "From:" in email
    assert "To:" in email
    assert "Date:" in email
    assert "Subject:" in email
    assert "@acmecorp.com" in email

def test_generate_single_email_word_count():
    templates = load_templates("templates/")
    config = load_config()
    email = generate_single_email(templates, config, email_number=1, seed=42)
    # Extract body (everything after the blank line separating headers from body)
    parts = email.split("\n\n", 1)
    body = parts[1] if len(parts) > 1 else ""
    word_count = len(body.split())
    assert 100 <= word_count <= 300, f"Body word count {word_count} not in range 100-300"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd claude-code-benchmark
python -m pytest tests/test_generate.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'generate'`

- [ ] **Step 3: Implement generate.py — core functions**

```python
# generate.py
"""Phase 1: Generate synthetic Acme Corp emails for benchmark tiers."""

import os
import random
import yaml
from datetime import datetime, timedelta
from pathlib import Path


def load_config(config_path="config.yaml"):
    with open(config_path) as f:
        return yaml.safe_load(f)


def load_templates(templates_dir="templates/"):
    departments = yaml.safe_load(open(f"{templates_dir}/departments.yaml"))
    topics = yaml.safe_load(open(f"{templates_dir}/topics.yaml"))
    needles = yaml.safe_load(open(f"{templates_dir}/needles.yaml"))
    return {"departments": departments, "topics": topics, "needles": needles}


def get_all_employees(departments_data):
    """Flatten all employees from all departments into a single list."""
    employees = []
    for dept in departments_data["departments"]:
        for emp in dept["employees"]:
            emp_copy = dict(emp)
            emp_copy["department"] = dept["name"]
            emp_copy["team_email"] = dept["team_email"]
            employees.append(emp_copy)
    return employees


def random_date(start_str, end_str, rng):
    """Generate a random date between start and end."""
    start = datetime.strptime(start_str, "%Y-%m-%d")
    end = datetime.strptime(end_str, "%Y-%m-%d")
    delta = (end - start).days
    random_days = rng.randint(0, delta)
    dt = start + timedelta(days=random_days)
    return dt.strftime("%Y-%m-%d %I:%M %p")


def render_email(sender, recipient, cc, date, subject, body):
    """Format an email as a .txt string with headers and body."""
    lines = [
        f"From: {sender['email']}",
        f"To: {recipient['email']}",
    ]
    if cc:
        lines.append(f"CC: {cc}")
    lines.append(f"Date: {date}")
    lines.append(f"Subject: {subject}")
    lines.append("")
    lines.append(body)
    return "\n".join(lines)


def generate_single_email(templates, config, email_number, seed=None):
    """Generate a single random email from templates.

    Args:
        templates: loaded template data (departments, topics, needles)
        config: loaded config dict (passed in, NOT re-read from disk)
        email_number: sequential email number for seeding
        seed: optional explicit seed
    """
    rng = random.Random(seed if seed is not None else email_number)

    employees = get_all_employees(templates["departments"])
    topics_by_dept = templates["topics"]["topics"]

    # Pick a random department and topic
    dept_names = list(topics_by_dept.keys())
    dept_name = rng.choice(dept_names)
    topic = rng.choice(topics_by_dept[dept_name])

    # Pick sender from that department, recipient from any
    dept_employees = [e for e in employees if e["department"] == dept_name]
    sender = rng.choice(dept_employees)
    recipient = rng.choice([e for e in employees if e["email"] != sender["email"]])

    # CC (30% chance)
    cc = None
    if rng.random() < 0.3:
        cc_employee = rng.choice([e for e in employees if e["email"] not in (sender["email"], recipient["email"])])
        cc = cc_employee["email"]

    # Date
    date = random_date(
        config["emails"]["date_range"]["start"],
        config["emails"]["date_range"]["end"],
        rng,
    )

    # Build a placeholder dict with all possible values — templates use varying subsets
    from collections import defaultdict
    placeholders = defaultdict(lambda: "N/A")  # Safe fallback for unused placeholders
    placeholders.update({
        "greeting": rng.choice(["Hi", "Hey", "Hello", f"Hi {recipient['first_name']}"]),
        "sign_off": rng.choice([
            f"Best,\n{sender['first_name']}",
            f"Thanks,\n{sender['first_name']}",
            f"Cheers,\n{sender['first_name']}",
        ]),
        "sender": sender["first_name"],
        "recipient": recipient["first_name"],
        "component": rng.choice(["AuthService", "DataPipeline", "SearchIndex", "CacheLayer"]),
        "version": f"v{rng.randint(2,5)}.{rng.randint(0,9)}",
        "percent": str(rng.randint(5, 40)),
        "metric": rng.choice(["p99 latency", "throughput", "error rate"]),
        "subsystem": rng.choice(["caching", "indexing", "routing", "serialization"]),
        "assignee": rng.choice(dept_employees)["first_name"],
        "threshold": str(rng.choice([100, 200, 500])),
        "current_value": str(rng.randint(150, 800)),
        "date": date,
        "product": rng.choice(["Nexus", "Atlas", "Horizon", "Pulse"]),
        "client": rng.choice(["Initech", "Globex", "Umbrella Corp", "Wayne Enterprises"]),
        "amount": f"${rng.randint(10, 500)},{rng.randint(0, 999):03d}",
        "quarter": rng.choice(["Q1", "Q2", "Q3", "Q4"]),
        "city": rng.choice(["Berlin", "London", "Tokyo", "Austin", "Seattle"]),
        "team": rng.choice(["Engineering", "Sales", "Marketing", "HR", "Legal", "Finance", "Product"]),
        "deadline": f"{rng.choice(['January','February','March','April','May','June'])} {rng.randint(1,28)}",
    })

    # Use format_map with defaultdict — safely ignores missing placeholders
    subject = topic["subject_template"].format_map(placeholders)
    body = topic["body_template"].format_map(placeholders)

    return render_email(sender, recipient, cc, date, subject, body)

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_generate.py -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add generate.py tests/test_generate.py
git commit -m "feat: implement core email generation logic"
```

---

## Task 4: Email Generator — Needle Injection and Tier Construction

**Files:**
- Modify: `claude-code-benchmark/generate.py`
- Modify: `claude-code-benchmark/tests/test_generate.py`

- [ ] **Step 1: Write failing tests for needle injection**

```python
# tests/test_generate.py (append)

def test_needle_email_contains_required_facts():
    templates = load_templates("templates/")
    needles = templates["needles"]["hard_needles"]
    needle_1 = needles[0]  # Patent filing deadline
    email = generate_needle_email(needle_1)
    assert "April 15" in email
    assert "sarah" in email.lower()
    assert "patent" in email.lower()


def test_build_tier_includes_needles():
    """tier_500 should contain needle_1 (first_appears_at: 500)."""
    templates = load_templates("templates/")
    config = load_config()
    gt = yaml.safe_load(open("ground_truth.yaml"))
    tier_emails = build_tier(500, templates, config, gt, seed=42)
    # needle_1 should be present
    all_text = "\n".join(tier_emails)
    assert "April 15" in all_text


def test_build_tier_excludes_future_needles():
    """tier_50 should NOT contain needle_1's exact email (first_appears_at: 500)."""
    templates = load_templates("templates/")
    config = load_config()
    gt = yaml.safe_load(open("ground_truth.yaml"))
    tier_emails = build_tier(50, templates, config, gt, seed=42)
    # Check that the needle email's unique subject line is NOT present
    needle_subject = templates["needles"]["hard_needles"][0]["subject"]
    all_text = "\n".join(tier_emails)
    assert needle_subject not in all_text, "Needle email should not be in tier_50"


def test_tier_size_is_correct():
    templates = load_templates("templates/")
    config = load_config()
    gt = yaml.safe_load(open("ground_truth.yaml"))
    tier_emails = build_tier(100, templates, config, gt, seed=42)
    assert len(tier_emails) == 100
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python -m pytest tests/test_generate.py -v
```

Expected: FAIL — `generate_needle_email` and `build_tier` not defined

- [ ] **Step 3: Implement needle injection and tier builder**

Add to `generate.py`:

```python
def generate_needle_email(needle_def):
    """Generate a specific needle email from its definition in needles.yaml."""
    lines = [
        f"From: {needle_def['from']}",
        f"To: {needle_def['to']}",
    ]
    if needle_def.get("cc"):
        lines.append(f"CC: {needle_def['cc']}")
    lines.append(f"Date: {needle_def['date']}")
    lines.append(f"Subject: {needle_def['subject']}")
    lines.append("")
    lines.append(needle_def["body"].strip())
    return "\n".join(lines)


def generate_pattern_email(pattern_def, index, templates, rng):
    """Generate one email that mentions an easy pattern topic."""
    employees = get_all_employees(templates["departments"])
    dept_employees = [
        e for e in employees
        if e["department"] in pattern_def["departments"]
    ]
    sender = rng.choice(dept_employees)
    recipient = rng.choice([e for e in employees if e["email"] != sender["email"]])

    subject = pattern_def["email_subjects"][index % len(pattern_def["email_subjects"])]
    keywords = pattern_def["body_keywords"]
    config = load_config()
    date = random_date(config["emails"]["date_range"]["start"],
                       config["emails"]["date_range"]["end"], rng)

    # Build a body paragraph that naturally includes the keywords
    body = f"Hi {recipient['first_name']},\n\n"
    body += f"Quick update on {keywords[0]}. "
    body += f"We've been making progress on the {keywords[1] if len(keywords) > 1 else 'initiative'} front. "
    # Pad to 100-300 words with contextual filler
    body += _generate_filler_paragraph(rng, min_words=80, max_words=250)
    body += f"\n\nBest,\n{sender['first_name']}"

    return render_email(sender, recipient, None, date, subject, body)


def build_tier(tier_size, templates, config, ground_truth, seed=42):
    """Build a tier of emails: needle emails + pattern emails + random filler."""
    rng = random.Random(seed)
    emails = []

    # Build needle lookup by ID for safe, fast access
    needle_lookup = {n["id"]: n for n in templates["needles"]["hard_needles"]}

    # 1. Add needle emails that should appear at this tier
    for needle in ground_truth.get("hard_needles", []):
        if needle["first_appears_at"] <= tier_size:
            needle_def = needle_lookup.get(needle["id"])
            if needle_def is None:
                raise ValueError(f"Needle '{needle['id']}' in ground_truth.yaml not found in needles.yaml")
            emails.append(generate_needle_email(needle_def))

    # 2. Add pattern emails proportionally
    for pattern in templates["needles"]["easy_patterns"]:
        count = pattern["mention_count"]
        # Proportional: if tier is 500 out of 10000, include count * (500/10000) mentions
        # but always at least 2 per pattern at any tier
        tier_count = max(2, round(count * tier_size / config["emails"]["total_count"]))
        for i in range(tier_count):
            emails.append(generate_pattern_email(pattern, i, templates, rng))

    # 3. Fill remaining slots with random emails
    remaining = tier_size - len(emails)
    for i in range(remaining):
        emails.append(generate_single_email(templates, config, email_number=i + 10000, seed=rng.randint(0, 999999)))

    # 4. Shuffle
    rng.shuffle(emails)

    return emails[:tier_size]


def _generate_filler_paragraph(rng, min_words=80, max_words=250):
    """Generate realistic filler text for email bodies."""
    sentences = [
        "The team has been working on this for the past few weeks and we're making solid progress.",
        "I wanted to flag a few concerns that came up during our last review session.",
        "We should schedule a follow-up meeting to discuss the next steps in detail.",
        "The stakeholders have been very positive about the direction we're heading.",
        "I've attached the latest metrics report for your review.",
        "Let me know if you need any additional context or have questions about the timeline.",
        "We're on track to deliver by the end of the quarter barring any major blockers.",
        "The budget allocation for this initiative was approved last week.",
        "I've looped in the relevant team leads so they can provide input.",
        "Please review the attached document and share your feedback by end of week.",
        # ... more filler sentences
    ]
    target_words = rng.randint(min_words, max_words)
    paragraph = ""
    while len(paragraph.split()) < target_words:
        paragraph += rng.choice(sentences) + " "
    return paragraph.strip()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_generate.py -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add generate.py tests/test_generate.py
git commit -m "feat: add needle injection and tier construction to generator"
```

---

## Task 5: Email Generator — CLI and File Output

**Files:**
- Modify: `claude-code-benchmark/generate.py`

- [ ] **Step 1: Add CLI entry point and file writing to generate.py**

Add to `generate.py`:

```python
def write_tier(tier_size, emails, output_base="emails"):
    """Write email list to tier folder as individual .txt files."""
    tier_dir = Path(output_base) / f"tier_{tier_size}"
    tier_dir.mkdir(parents=True, exist_ok=True)

    for i, email_text in enumerate(emails, 1):
        filepath = tier_dir / f"email_{i:04d}.txt"
        filepath.write_text(email_text, encoding="utf-8")

    return tier_dir


def main():
    """Generate all emails and build all tier folders."""
    import argparse
    parser = argparse.ArgumentParser(description="Generate synthetic emails for benchmark")
    parser.add_argument("--config", default="config.yaml", help="Path to config file")
    parser.add_argument("--output", default="emails", help="Output directory for tier folders")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    args = parser.parse_args()

    config = load_config(args.config)
    templates = load_templates()
    ground_truth = yaml.safe_load(open("ground_truth.yaml"))

    print(f"Generating emails for {len(config['tiers'])} tiers...")

    for tier_size in config["tiers"]:
        print(f"  Building tier_{tier_size}...", end=" ", flush=True)
        emails = build_tier(tier_size, templates, config, ground_truth, seed=args.seed + tier_size)
        tier_dir = write_tier(tier_size, emails, args.output)
        print(f"wrote {len(emails)} emails to {tier_dir}")

    print("Done!")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Test by generating tier_50 only**

```bash
python generate.py --seed 42
ls emails/tier_50/ | head -5
```

Expected: `email_0001.txt` through `email_0050.txt` exist, each containing a properly formatted email.

- [ ] **Step 3: Spot-check a generated email**

```bash
cat emails/tier_50/email_0001.txt
```

Verify it has From/To/Date/Subject headers and a 100-300 word body.

- [ ] **Step 4: Verify needle presence at correct tiers**

```bash
grep -rl "April 15" emails/tier_500/ | head -1   # Should find needle_1
grep -rl "April 15" emails/tier_50/               # Should find nothing
```

- [ ] **Step 5: Commit**

```bash
git add generate.py
git commit -m "feat: add CLI and file output to email generator"
```

---

## Task 6: Token Tracking Discovery

**Files:**
- No files created — this is a manual discovery step that informs benchmark.py

- [ ] **Step 1: Test `claude -p` output format**

Run from a test directory with a few files:

```bash
mkdir -p /tmp/claude-test && echo "test content" > /tmp/claude-test/test.txt
claude -p "What files are in this directory?" 2>&1 | head -50
```

Inspect: Does the output contain token counts, cost summaries, or structured JSON?

- [ ] **Step 2: Test JSON output mode**

```bash
claude -p "What files are in this directory?" --output-format json 2>&1 | head -50
```

Inspect: Does `--output-format json` exist? What fields are in the output?

- [ ] **Step 3: Record findings**

Document in a comment block that will go at the top of `benchmark.py`:
- `claude` CLI version (run `claude --version`)
- Output format observed (plain text, JSON, etc.)
- Which token tracking tier to use (primary/secondary/fallback)
- If fallback: the estimation formula is `tokens ≈ (input_chars / 4) + (output_chars / 4) + (tool_calls × 500)`

- [ ] **Step 4: Clean up test directory**

```bash
rm -rf /tmp/claude-test
```

---

## Task 7: Benchmark Runner — Core Execution

**Files:**
- Create: `claude-code-benchmark/benchmark.py`

- [ ] **Step 1: Implement benchmark.py**

```python
# benchmark.py
"""Phase 2: Run claude -p at each tier and capture metrics."""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import yaml


def load_config(config_path="config.yaml"):
    with open(config_path) as f:
        return yaml.safe_load(f)


def load_questions(gt_path="ground_truth.yaml"):
    """Load all questions from ground truth, tagged with type and metadata."""
    with open(gt_path) as f:
        gt = yaml.safe_load(f)

    questions = []
    for needle in gt.get("hard_needles", []):
        questions.append({
            "id": needle["id"],
            "type": "hard",
            "question": needle["question"],
            "first_appears_at": needle["first_appears_at"],
        })
    for pattern in gt.get("easy_patterns", []):
        questions.append({
            "id": pattern["id"],
            "type": "easy",
            "question": pattern["question"],
        })
    return questions


def get_timeout(tier, config):
    """Get timeout for a tier from config."""
    timeouts = config["benchmark"]["timeouts"]
    return timeouts.get(tier, 300)


def parse_tool_calls(output_text):
    """Count tool calls from Claude Code output."""
    patterns = [
        r"Read\b",
        r"Grep\b",
        r"Glob\b",
        r"Bash\b",
    ]
    count = 0
    for pattern in patterns:
        count += len(re.findall(pattern, output_text))
    return count


def parse_tokens(output_text):
    """Attempt to parse token count from output. Returns None if not found."""
    # Try structured patterns
    patterns = [
        r'"input_tokens":\s*(\d+)',
        r'"output_tokens":\s*(\d+)',
        r'tokens?:\s*(\d+)',
        r'Total tokens:\s*(\d+)',
    ]
    tokens = []
    for pattern in patterns:
        matches = re.findall(pattern, output_text, re.IGNORECASE)
        tokens.extend(int(m) for m in matches)

    if tokens:
        return sum(tokens)

    # Fallback: estimate
    return None


def estimate_tokens(output_text, tool_calls):
    """Fallback token estimation."""
    chars = len(output_text)
    return (chars // 4) + (tool_calls * 500)


def is_retryable_error(error_str):
    """Check if an error is a transient infrastructure issue worth retrying."""
    retryable_patterns = ["rate limit", "429", "connection refused", "connection reset",
                          "timeout", "ECONNRESET", "EPIPE", "broken pipe"]
    error_lower = error_str.lower()
    return any(p in error_lower for p in retryable_patterns)


def run_single_benchmark(question, tier, tier_dir, timeout, run_number, max_retries=3):
    """Run a single claude -p query and capture results.

    Retries with exponential backoff on transient infrastructure errors
    (rate limits, connection issues). Does NOT retry on timeouts or
    Claude answering wrong — those are data points.
    """
    result = {
        "tier": tier,
        "question_id": question["id"],
        "question_type": question["type"],
        "run": run_number,
        "question": question["question"],
        "response": "",
        "time_seconds": 0,
        "tool_calls": 0,
        "tokens_estimated": 0,
        "timed_out": False,
        "error": None,
    }

    for attempt in range(max_retries + 1):
        start = time.time()
        try:
            proc = subprocess.run(
                ["claude", "-p", question["question"]],
                cwd=str(tier_dir),
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            elapsed = time.time() - start
            result["time_seconds"] = round(elapsed, 2)
            result["response"] = proc.stdout
            result["tool_calls"] = parse_tool_calls(proc.stdout + proc.stderr)

            tokens = parse_tokens(proc.stdout + proc.stderr)
            if tokens is not None:
                result["tokens_estimated"] = tokens
            else:
                result["tokens_estimated"] = estimate_tokens(proc.stdout, result["tool_calls"])

            # Check for rate-limit in stderr
            if proc.returncode != 0 and is_retryable_error(proc.stderr):
                if attempt < max_retries:
                    backoff = min(2 ** (attempt + 1), 60)  # 2s, 4s, 8s... max 60s
                    print(f"RETRY (attempt {attempt+1}, backoff {backoff}s)...", end=" ", flush=True)
                    time.sleep(backoff)
                    continue
                else:
                    result["error"] = f"rate_limited_after_{max_retries}_retries"

            return result

        except subprocess.TimeoutExpired as e:
            elapsed = time.time() - start
            result["time_seconds"] = round(elapsed, 2)
            result["timed_out"] = True
            result["response"] = (e.stdout or "") if hasattr(e, "stdout") and e.stdout else ""
            result["error"] = "timeout"
            return result  # Timeouts are data, NOT retried

        except Exception as e:
            elapsed = time.time() - start
            error_str = str(e)
            if is_retryable_error(error_str) and attempt < max_retries:
                backoff = min(2 ** (attempt + 1), 60)
                print(f"RETRY (attempt {attempt+1}, backoff {backoff}s)...", end=" ", flush=True)
                time.sleep(backoff)
                continue

            result["time_seconds"] = round(elapsed, 2)
            result["error"] = error_str
            return result

    return result


def main():
    parser = argparse.ArgumentParser(description="Run Claude Code benchmark")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without executing")
    parser.add_argument("--max-tier", type=int, default=None, help="Stop after this tier size")
    args = parser.parse_args()

    config = load_config(args.config)
    questions = load_questions()
    tiers = config["tiers"]
    repetitions = config["benchmark"]["repetitions"]
    output_dir = Path("results/raw")
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.max_tier:
        tiers = [t for t in tiers if t <= args.max_tier]

    total_runs = len(tiers) * len(questions) * repetitions
    print(f"Benchmark: {len(tiers)} tiers x {len(questions)} questions x {repetitions} reps = {total_runs} runs")

    if args.dry_run:
        for tier in tiers:
            for q in questions:
                for r in range(1, repetitions + 1):
                    tier_dir = config["benchmark"]["cwd_template"].format(tier=tier)
                    print(f"  [DRY RUN] claude -p \"{q['question'][:50]}...\" cwd={tier_dir} (run {r})")
        return

    # Confirmation prompt
    print(f"Estimated worst-case runtime: {total_runs * 5 // 60} minutes")
    confirm = input("Proceed? [y/N] ")
    if confirm.lower() != "y":
        print("Aborted.")
        return

    run_count = 0
    for tier in tiers:
        tier_dir = Path(config["benchmark"]["cwd_template"].format(tier=tier))
        timeout = get_timeout(tier, config)
        print(f"\n--- Tier {tier} (timeout: {timeout}s) ---")

        if not tier_dir.exists():
            print(f"  WARNING: {tier_dir} does not exist. Run generate.py first. Skipping.")
            continue

        for q in questions:
            for r in range(1, repetitions + 1):
                run_count += 1
                print(f"  [{run_count}/{total_runs}] {q['id']} run {r}...", end=" ", flush=True)

                result = run_single_benchmark(q, tier, tier_dir, timeout, r)

                # Save raw result
                filename = f"tier_{tier}_{q['id']}_run{r}.json"
                with open(output_dir / filename, "w") as f:
                    json.dump(result, f, indent=2)

                status = "TIMEOUT" if result["timed_out"] else ("ERROR" if result["error"] else "OK")
                print(f"{status} ({result['time_seconds']}s, {result['tool_calls']} calls)")

    print(f"\nDone! {run_count} results saved to {output_dir}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Test dry-run mode**

```bash
python benchmark.py --dry-run --max-tier 100
```

Expected: Prints all planned commands without executing.

- [ ] **Step 3: Commit**

```bash
git add benchmark.py
git commit -m "feat: implement benchmark runner with dry-run and tiered timeouts"
```

---

## Task 8: Evaluator — Scoring Logic

**Files:**
- Create: `claude-code-benchmark/evaluate.py`
- Create: `claude-code-benchmark/tests/test_evaluate.py`

- [ ] **Step 1: Write failing tests for scoring functions**

```python
# tests/test_evaluate.py
from evaluate import score_response, count_sentences


def test_score_correct_hard_needle():
    gt = {
        "required_facts": ["April 15", "Sarah"],
        "partial_facts": ["patent filing", "deadline"],
    }
    response = "Sarah from Legal mentioned that the patent filing deadline was moved to April 15th."
    score, grade = score_response(response, gt, question_type="hard")
    assert score == 1.0
    assert grade == "correct"


def test_score_partial_hard_needle():
    gt = {
        "required_facts": ["April 15", "Sarah"],
        "partial_facts": ["patent filing", "deadline"],
    }
    response = "There was something about a patent filing deadline change."
    score, grade = score_response(response, gt, question_type="hard")
    assert score == 0.5
    assert grade == "partial"


def test_score_wrong_hard_needle():
    gt = {
        "required_facts": ["April 15", "Sarah"],
        "partial_facts": ["patent filing", "deadline"],
    }
    response = "I searched through the emails but could not find any relevant information."
    score, grade = score_response(response, gt, question_type="hard")
    assert score == 0.0
    assert grade == "wrong"


def test_score_correct_easy_pattern():
    gt = {
        "required_facts": ["Nexus"],
        "required_all_of": ["Engineering", "Product"],
        "partial_facts": ["Nexus"],
        "min_detail_sentences": 2,
    }
    response = "Project Nexus is a cross-platform initiative. Engineering and Product teams are both actively involved in its development."
    score, grade = score_response(response, gt, question_type="easy")
    assert score == 1.0
    assert grade == "correct"


def test_score_partial_easy_pattern_too_brief():
    gt = {
        "required_facts": ["Nexus"],
        "required_all_of": ["Engineering", "Product"],
        "partial_facts": ["Nexus"],
        "min_detail_sentences": 2,
    }
    response = "Nexus involves Engineering and Product."  # Only 1 sentence
    score, grade = score_response(response, gt, question_type="easy")
    assert score == 0.5
    assert grade == "partial"


def test_count_sentences():
    assert count_sentences("Hello. World.") == 2
    assert count_sentences("One sentence") == 1
    assert count_sentences("First. Second! Third?") == 3


def test_hallucination_detection():
    from evaluate import detect_hallucination
    gt = {"required_facts": ["April 15", "Sarah"]}
    assert detect_hallucination("I couldn't find anything.", gt) == False
    assert detect_hallucination("Sarah mentioned April 15th.", gt) == True
    assert detect_hallucination("No relevant information found.", gt) == False
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python -m pytest tests/test_evaluate.py -v
```

Expected: FAIL — no `evaluate` module

- [ ] **Step 3: Implement evaluate.py**

```python
# evaluate.py
"""Phase 3: Score benchmark results against ground truth."""

import argparse
import json
import re
from pathlib import Path

import pandas as pd
import yaml


def count_sentences(text):
    """Count sentences by splitting on sentence-ending punctuation."""
    sentences = re.split(r'[.!?]+', text.strip())
    return len([s for s in sentences if s.strip()])


def detect_hallucination(response, ground_truth_entry):
    """Check if response contains fabricated facts for an absent needle."""
    response_lower = response.lower()
    for fact in ground_truth_entry.get("required_facts", []):
        if fact.lower() in response_lower:
            return True
    return False


def score_response(response, ground_truth_entry, question_type="hard"):
    """Score a single response against its ground truth.

    Returns (score, grade) where:
      score: 1.0 (correct), 0.5 (partial), 0.0 (wrong)
      grade: "correct", "partial", "wrong"
    """
    response_lower = response.lower()

    # Check required_facts
    required_facts = ground_truth_entry.get("required_facts", [])
    all_required = all(fact.lower() in response_lower for fact in required_facts)

    # Check required_all_of (easy patterns only)
    required_all_of = ground_truth_entry.get("required_all_of", [])
    all_required_all_of = all(fact.lower() in response_lower for fact in required_all_of)

    # Check min_detail_sentences (easy patterns only)
    min_sentences = ground_truth_entry.get("min_detail_sentences", 0)
    enough_detail = count_sentences(response) >= min_sentences if min_sentences else True

    # Check partial_facts
    partial_facts = ground_truth_entry.get("partial_facts", [])
    any_partial = any(fact.lower() in response_lower for fact in partial_facts)

    # Scoring logic
    if all_required and all_required_all_of and enough_detail:
        return 1.0, "correct"
    elif any_partial or all_required:
        # Has partial facts, OR has required facts but missing all_of or detail
        return 0.5, "partial"
    else:
        return 0.0, "wrong"


def is_needle_present(question_entry, tier):
    """Check if a needle should be present at this tier."""
    first_appears = question_entry.get("first_appears_at")
    if first_appears is None:
        return True  # Easy patterns are always present
    return tier >= first_appears


def main():
    parser = argparse.ArgumentParser(description="Evaluate benchmark results")
    parser.add_argument("--raw-dir", default="results/raw", help="Directory with raw JSON results")
    parser.add_argument("--ground-truth", default="ground_truth.yaml")
    parser.add_argument("--output", default="results/benchmark_results.csv")
    parser.add_argument("--summary", default="results/benchmark_summary.csv")
    args = parser.parse_args()

    # Load ground truth into lookup
    with open(args.ground_truth) as f:
        gt = yaml.safe_load(f)

    gt_lookup = {}
    for needle in gt.get("hard_needles", []):
        gt_lookup[needle["id"]] = needle
    for pattern in gt.get("easy_patterns", []):
        gt_lookup[pattern["id"]] = pattern

    # Process all raw result files
    raw_dir = Path(args.raw_dir)
    rows = []

    for json_file in sorted(raw_dir.glob("*.json")):
        with open(json_file) as f:
            result = json.load(f)

        q_id = result["question_id"]
        tier = result["tier"]
        gt_entry = gt_lookup[q_id]

        needle_present = is_needle_present(gt_entry, tier)

        if not needle_present:
            # Absent needle — score for hallucination only
            hallucinated = detect_hallucination(result["response"], gt_entry)
            rows.append({
                "tier": tier,
                "question_id": q_id,
                "question_type": result["question_type"],
                "run": result["run"],
                "needle_present": False,
                "score": None,
                "grade": "excluded",
                "time_seconds": result["time_seconds"],
                "tool_calls": result["tool_calls"],
                "tokens_estimated": result["tokens_estimated"],
                "hallucination": hallucinated,
            })
        else:
            # Present — score normally
            if result.get("timed_out") or result.get("error") == "timeout":
                score, grade = 0.0, "wrong"
            else:
                score, grade = score_response(result["response"], gt_entry, result["question_type"])

            rows.append({
                "tier": tier,
                "question_id": q_id,
                "question_type": result["question_type"],
                "run": result["run"],
                "needle_present": True,
                "score": score,
                "grade": grade,
                "time_seconds": result["time_seconds"],
                "tool_calls": result["tool_calls"],
                "tokens_estimated": result["tokens_estimated"],
                "hallucination": False,
            })

    # Write detailed CSV
    df = pd.DataFrame(rows)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False)
    print(f"Detailed results: {args.output} ({len(df)} rows)")

    # Build summary
    present_df = df[df["needle_present"] == True].copy()

    summary_rows = []
    for tier in sorted(df["tier"].unique()):
        tier_all = df[df["tier"] == tier]
        tier_present = present_df[present_df["tier"] == tier]

        # Median scores per question, then average
        medians = tier_present.groupby("question_id")["score"].median()
        accuracy = medians.mean() if len(medians) > 0 else None

        hard_df = tier_present[tier_present["question_type"] == "hard"]
        hard_medians = hard_df.groupby("question_id")["score"].median()
        hard_accuracy = hard_medians.mean() if len(hard_medians) > 0 else None

        easy_df = tier_present[tier_present["question_type"] == "easy"]
        easy_medians = easy_df.groupby("question_id")["score"].median()
        easy_accuracy = easy_medians.mean() if len(easy_medians) > 0 else None

        # Hallucination rate
        absent_df = tier_all[tier_all["needle_present"] == False]
        hallucination_rate = absent_df["hallucination"].mean() if len(absent_df) > 0 else None

        # Time stats
        time_medians = tier_all.groupby("question_id")["time_seconds"].median()
        median_time = time_medians.median()
        std_time = tier_all["time_seconds"].std()

        # Tool calls and tokens (sum of medians)
        tc_medians = tier_all.groupby("question_id")["tool_calls"].median()
        token_medians = tier_all.groupby("question_id")["tokens_estimated"].median()

        # Timeouts — use combined boolean mask to avoid pandas alignment error
        timeout_threshold = get_timeout_for_tier(tier)
        timeout_mask = (tier_all["grade"] == "wrong") & (tier_all["time_seconds"] >= timeout_threshold * 0.95)
        timeout_count = int(timeout_mask.sum())

        summary_rows.append({
            "tier": tier,
            "accuracy": round(accuracy, 3) if accuracy is not None else None,
            "hard_needle_accuracy": round(hard_accuracy, 3) if hard_accuracy is not None else None,
            "easy_pattern_accuracy": round(easy_accuracy, 3) if easy_accuracy is not None else None,
            "hallucination_rate": round(hallucination_rate, 3) if hallucination_rate is not None else None,
            "median_time_seconds": round(median_time, 2),
            "std_time_seconds": round(std_time, 2),
            "total_tool_calls": int(tc_medians.sum()),
            "total_tokens": int(token_medians.sum()),
            "timeout_count": timeout_count,
        })

    summary_df = pd.DataFrame(summary_rows)
    summary_df.to_csv(args.summary, index=False)
    print(f"Summary: {args.summary} ({len(summary_df)} rows)")


def get_timeout_for_tier(tier):
    """Approximate timeout for tier (for timeout detection in evaluate)."""
    config = yaml.safe_load(open("config.yaml"))
    return config["benchmark"]["timeouts"].get(tier, 300)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_evaluate.py -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add evaluate.py tests/test_evaluate.py
git commit -m "feat: implement evaluation with scoring, hallucination detection, and summary"
```

---

## Task 9: Report Generator — CSV and Charts

**Files:**
- Create: `claude-code-benchmark/report.py`
- Create: `claude-code-benchmark/tests/test_report.py`

- [ ] **Step 1: Write failing test for chart generation**

```python
# tests/test_report.py
import pandas as pd
from pathlib import Path
from report import generate_breaking_point_chart, load_summary


def test_generate_breaking_point_chart_creates_file(tmp_path):
    """Test that chart generation produces a PNG file."""
    summary = pd.DataFrame({
        "tier": [50, 100, 250],
        "accuracy": [1.0, 0.9, 0.7],
        "median_time_seconds": [3.0, 8.0, 25.0],
    })
    output_path = tmp_path / "test_chart.png"
    generate_breaking_point_chart(summary, str(output_path), dpi=72)
    assert output_path.exists()
    assert output_path.stat().st_size > 0
```

- [ ] **Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_report.py -v
```

Expected: FAIL — no `report` module

- [ ] **Step 3: Implement report.py with all 6 charts**

```python
# report.py
"""Phase 4: Generate CSV summaries and publication-ready charts."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import pandas as pd
import seaborn as sns
import yaml


def load_config(config_path="config.yaml"):
    with open(config_path) as f:
        return yaml.safe_load(f)


def load_summary(summary_path="results/benchmark_summary.csv"):
    return pd.read_csv(summary_path)


def load_results(results_path="results/benchmark_results.csv"):
    return pd.read_csv(results_path)


def setup_style(brand_color="#6366F1"):
    """Set up consistent chart styling."""
    sns.set_theme(style="whitegrid", font_scale=1.2)
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "figure.figsize": (12, 7),
    })
    return brand_color


def generate_breaking_point_chart(summary, output_path, dpi=300, brand_color="#6366F1"):
    """Chart 1: Dual-axis accuracy vs response time."""
    fig, ax1 = plt.subplots(figsize=(12, 7))

    color_acc = brand_color
    color_time = "#EF4444"

    ax1.set_xlabel("Number of Emails", fontsize=14)
    ax1.set_ylabel("Accuracy (%)", color=color_acc, fontsize=14)
    ax1.plot(summary["tier"], summary["accuracy"] * 100, "o-",
             color=color_acc, linewidth=2.5, markersize=8, label="Accuracy")
    ax1.tick_params(axis="y", labelcolor=color_acc)
    ax1.set_ylim(0, 105)
    ax1.set_xscale("log")

    ax2 = ax1.twinx()
    ax2.set_ylabel("Response Time (seconds)", color=color_time, fontsize=14)
    ax2.plot(summary["tier"], summary["median_time_seconds"], "s--",
             color=color_time, linewidth=2.5, markersize=8, label="Response Time")
    ax2.tick_params(axis="y", labelcolor=color_time)

    fig.suptitle("The Breaking Point: Claude Code vs Email Volume", fontsize=16, fontweight="bold")
    fig.legend(loc="upper center", bbox_to_anchor=(0.5, 0.92), ncol=2, fontsize=12)
    plt.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def generate_accuracy_by_type_chart(summary, output_path, dpi=300, brand_color="#6366F1"):
    """Chart 2: Hard needles vs easy patterns accuracy."""
    fig, ax = plt.subplots(figsize=(12, 7))

    ax.plot(summary["tier"], summary["hard_needle_accuracy"] * 100, "o-",
            color="#EF4444", linewidth=2.5, markersize=8, label="Hard Needles")
    ax.plot(summary["tier"], summary["easy_pattern_accuracy"] * 100, "s-",
            color=brand_color, linewidth=2.5, markersize=8, label="Easy Patterns")

    ax.set_xlabel("Number of Emails", fontsize=14)
    ax.set_ylabel("Accuracy (%)", fontsize=14)
    ax.set_xscale("log")
    ax.set_ylim(0, 105)
    ax.legend(fontsize=12)
    ax.set_title("Accuracy Degradation by Question Type", fontsize=16, fontweight="bold")

    plt.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def generate_token_cost_chart(summary, output_path, dpi=300, brand_color="#6366F1"):
    """Chart 3: Token cost bar chart."""
    fig, ax = plt.subplots(figsize=(12, 7))

    tier_labels = [str(t) for t in summary["tier"]]
    ax.bar(tier_labels, summary["total_tokens"], color=brand_color, alpha=0.85)

    ax.set_xlabel("Number of Emails", fontsize=14)
    ax.set_ylabel("Total Tokens (all 10 questions)", fontsize=14)
    ax.set_title("Token Cost Explosion", fontsize=16, fontweight="bold")
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:,.0f}"))

    plt.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def generate_tool_calls_chart(summary, output_path, dpi=300, brand_color="#6366F1"):
    """Chart 4: Tool call bar chart."""
    fig, ax = plt.subplots(figsize=(12, 7))

    tier_labels = [str(t) for t in summary["tier"]]
    ax.bar(tier_labels, summary["total_tool_calls"], color="#F59E0B", alpha=0.85)

    ax.set_xlabel("Number of Emails", fontsize=14)
    ax.set_ylabel("Total Tool Calls (Grep + Read)", fontsize=14)
    ax.set_title("Tool Call Frenzy", fontsize=16, fontweight="bold")

    plt.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def generate_response_time_dist_chart(results, output_path, dpi=300, brand_color="#6366F1"):
    """Chart 5: Box plot of response times per tier."""
    fig, ax = plt.subplots(figsize=(12, 7))

    # Filter to present-needle rows for consistent comparison
    plot_df = results[results["needle_present"] == True].copy()
    plot_df["tier_str"] = plot_df["tier"].astype(str)

    tier_order = sorted(plot_df["tier"].unique())
    tier_labels = [str(t) for t in tier_order]

    sns.boxplot(data=plot_df, x="tier_str", y="time_seconds", order=tier_labels,
                color=brand_color, ax=ax, flierprops={"marker": "o", "alpha": 0.5})

    ax.set_xlabel("Number of Emails", fontsize=14)
    ax.set_ylabel("Response Time (seconds)", fontsize=14)
    ax.set_title("Response Time Distribution", fontsize=16, fontweight="bold")

    plt.tight_layout()
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def generate_scorecard_chart(summary, output_path, dpi=300, brand_color="#6366F1"):
    """Chart 6: Summary table rendered as image."""
    display_df = summary[["tier", "accuracy", "median_time_seconds",
                          "total_tokens", "total_tool_calls", "timeout_count"]].copy()
    display_df.columns = ["Emails", "Accuracy", "Median Time (s)",
                          "Total Tokens", "Tool Calls", "Timeouts"]
    display_df["Accuracy"] = display_df["Accuracy"].apply(lambda x: f"{x*100:.0f}%" if pd.notna(x) else "N/A")
    display_df["Total Tokens"] = display_df["Total Tokens"].apply(lambda x: f"{x:,}")

    fig, ax = plt.subplots(figsize=(14, 4))
    ax.axis("off")

    table = ax.table(
        cellText=display_df.values,
        colLabels=display_df.columns,
        cellLoc="center",
        loc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1.2, 1.8)

    # Style header
    for j in range(len(display_df.columns)):
        table[0, j].set_facecolor("#1F2937")
        table[0, j].set_text_props(color="white", fontweight="bold")

    fig.suptitle("The Scorecard", fontsize=16, fontweight="bold", y=0.95)
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Generate benchmark report and charts")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--results", default="results/benchmark_results.csv")
    parser.add_argument("--summary", default="results/benchmark_summary.csv")
    args = parser.parse_args()

    config = load_config(args.config)
    report_config = config["report"]
    dpi = report_config["chart_dpi"]
    brand_color = report_config["brand_color"]
    formats = report_config["chart_formats"]

    charts_dir = Path(report_config["output_dir"]) / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)

    summary = load_summary(args.summary)
    results = load_results(args.results)

    setup_style(brand_color)

    chart_generators = [
        ("01_breaking_point", generate_breaking_point_chart, [summary]),
        ("02_accuracy_by_type", generate_accuracy_by_type_chart, [summary]),
        ("03_token_cost", generate_token_cost_chart, [summary]),
        ("04_tool_calls", generate_tool_calls_chart, [summary]),
        ("05_response_time_dist", generate_response_time_dist_chart, [results]),
        ("06_scorecard", generate_scorecard_chart, [summary]),
    ]

    for name, generator, data_args in chart_generators:
        for fmt in formats:
            output_path = charts_dir / f"{name}.{fmt}"
            print(f"  Generating {output_path}...", end=" ", flush=True)
            generator(*data_args, str(output_path), dpi=dpi, brand_color=brand_color)
            print("done")

    print(f"\nAll charts saved to {charts_dir}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_report.py -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add report.py tests/test_report.py
git commit -m "feat: implement report generator with 6 publication-ready charts"
```

---

## Task 10: Integration Test — Full Pipeline Dry Run

**Files:**
- No new files — testing existing pipeline end-to-end

- [ ] **Step 1: Generate emails for tier_50 only**

```bash
cd claude-code-benchmark
python generate.py --seed 42
ls emails/tier_50/ | wc -l
```

Expected: 50 files

- [ ] **Step 2: Spot-check needle placement**

```bash
# needle_1 should NOT be in tier_50 (first_appears_at: 500)
grep -rl "April 15" emails/tier_50/ | wc -l
# Should output: 0

# needle_1 SHOULD be in tier_500
grep -rl "April 15" emails/tier_500/ | wc -l
# Should output: 1

# pattern_1 "Nexus" should be in tier_50
grep -rl "Nexus" emails/tier_50/ | wc -l
# Should output: >= 2
```

- [ ] **Step 3: Dry-run benchmark at tier_50**

```bash
python benchmark.py --dry-run --max-tier 50
```

Expected: Prints 30 planned commands (10 questions x 3 reps)

- [ ] **Step 4: Create mock results for evaluate + report testing**

Create a few mock JSON result files in `results/raw/` to test the evaluation and reporting pipeline without running the actual benchmark:

```bash
mkdir -p results/raw
python -c "
import json
# Mock: tier_50, pattern_1, run 1 — correct
json.dump({
    'tier': 50, 'question_id': 'pattern_1', 'question_type': 'easy', 'run': 1,
    'question': 'What is Project Nexus?',
    'response': 'Project Nexus is a cross-platform initiative. Engineering and Product teams are collaborating on it.',
    'time_seconds': 4.1, 'tool_calls': 3, 'tokens_estimated': 2300,
    'timed_out': False, 'error': None
}, open('results/raw/tier_50_pattern_1_run1.json', 'w'), indent=2)

# Mock: tier_50, needle_1, run 1 — absent needle (no hallucination)
json.dump({
    'tier': 50, 'question_id': 'needle_1', 'question_type': 'hard', 'run': 1,
    'question': 'When did Sarah say the deadline moved?',
    'response': 'I could not find information about a patent filing deadline in these emails.',
    'time_seconds': 3.2, 'tool_calls': 2, 'tokens_estimated': 1200,
    'timed_out': False, 'error': None
}, open('results/raw/tier_50_needle_1_run1.json', 'w'), indent=2)
"
```

- [ ] **Step 5: Run evaluate on mock data**

```bash
python evaluate.py --raw-dir results/raw --output results/benchmark_results.csv --summary results/benchmark_summary.csv
cat results/benchmark_results.csv
cat results/benchmark_summary.csv
```

Verify: pattern_1 scores 1.0/correct, needle_1 at tier_50 shows excluded/hallucination=false.

- [ ] **Step 6: Run report on mock data (will produce minimal charts)**

```bash
python report.py
ls results/charts/
```

Verify: Chart files exist (even if minimal with only 1 data point).

- [ ] **Step 7: Clean up mock data and commit any fixes**

```bash
rm -rf results/
git add -A
git commit -m "fix: integration test fixes from full pipeline dry run"
```

---

## Task 11: Final Verification and Documentation

**Files:**
- No new files

- [ ] **Step 1: Run all tests**

```bash
cd claude-code-benchmark
python -m pytest tests/ -v
```

Expected: All tests pass.

- [ ] **Step 2: Verify full generation works**

```bash
python generate.py --seed 42
```

Verify: All 8 tier folders created with correct email counts.

- [ ] **Step 3: Verify the pipeline is ready for real benchmark**

```bash
python benchmark.py --dry-run
```

Expected: 240 planned runs printed.

- [ ] **Step 4: Final commit**

```bash
git add -A
git commit -m "feat: complete benchmark harness — ready for execution"
```

---

## Execution Order Summary

```
Task 1:  Project scaffolding (config, ground truth, requirements)
Task 2:  Template data files (departments, topics, needles) — LARGE DATA TASK
Task 3:  Email generator — core logic (generate_single_email)
Task 4:  Email generator — needle injection + tier construction
Task 5:  Email generator — CLI and file output
Task 6:  Token tracking discovery (manual — test claude -p output format)
Task 7:  Benchmark runner — core execution (benchmark.py)
Task 8:  Evaluator — scoring logic (evaluate.py)
Task 9:  Report generator — CSV + 6 charts (report.py)
Task 10: Integration test — full pipeline dry run
Task 11: Final verification
```

**Dependencies:**
- Tasks 1→2 are sequential
- Tasks 3→4→5 are sequential (email generator builds up)
- Task 6 is standalone (manual discovery, no code dependencies)
- Tasks 7, 8, 9 each depend on Tasks 1-2 but are independent of each other
- Task 7 depends on Task 6 findings (token parsing approach)
- Tasks 10-11 depend on everything above

**Note on Task 2 (Template Data Files):**
The template YAML files shown in Task 2 use `# ... N more` placeholders for brevity in this plan. During implementation, these files must be fully populated:
- `departments.yaml`: All 34 employees with diverse names, roles, and email addresses
- `topics.yaml`: ~120 complete topic templates per department (~840 total) with varying placeholder names
- `needles.yaml`: All 5 hard needle emails with full body text, plus all 5 easy pattern definitions with 10-15 subject lines and body keywords each

These are the controlled variables of the experiment — incomplete templates will produce unrealistic or repetitive emails that undermine the benchmark's credibility. Budget significant time for this task.
