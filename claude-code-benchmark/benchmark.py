"""Phase 2: Run claude -p at each tier and capture metrics.

TOKEN TRACKING NOTE:
Before running the actual benchmark, test the claude CLI output format with:
  claude -p "test" --output-format json
The token parsing approach below uses regex fallbacks. After discovery,
update this comment with the actual CLI version and parsing tier in use.
"""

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
    timeouts = config["benchmark"]["timeouts"]
    return timeouts.get(tier, timeouts.get(str(tier), 300))


def parse_tool_calls(output_text):
    """Count tool calls from Claude Code output."""
    patterns = [r"\bRead\b", r"\bGrep\b", r"\bGlob\b", r"\bBash\b"]
    count = 0
    for pattern in patterns:
        count += len(re.findall(pattern, output_text))
    return count


def parse_tokens(output_text):
    """Attempt to parse token count from output. Returns None if not found."""
    patterns = [
        r'"input_tokens":\s*(\d+)',
        r'"output_tokens":\s*(\d+)',
        r'[Tt]okens?:\s*(\d+)',
        r'Total tokens:\s*(\d+)',
    ]
    tokens = []
    for pattern in patterns:
        matches = re.findall(pattern, output_text, re.IGNORECASE)
        tokens.extend(int(m) for m in matches)
    return sum(tokens) if tokens else None


def estimate_tokens(output_text, tool_calls):
    """Fallback token estimation: chars/4 + tool_calls*500."""
    return (len(output_text) // 4) + (tool_calls * 500)


def is_retryable_error(error_str):
    """Check if an error is a transient infrastructure issue worth retrying."""
    retryable_patterns = ["rate limit", "429", "connection refused", "connection reset",
                          "timeout", "ECONNRESET", "EPIPE", "broken pipe"]
    return any(p in error_str.lower() for p in retryable_patterns)


def run_single_benchmark(question, tier, tier_dir, timeout, run_number, max_retries=3):
    """Run a single claude -p query with exponential backoff retry on transient errors."""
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
            result["tool_calls"] = parse_tool_calls(proc.stdout + (proc.stderr or ""))

            combined = proc.stdout + (proc.stderr or "")
            tokens = parse_tokens(combined)
            result["tokens_estimated"] = tokens if tokens else estimate_tokens(proc.stdout, result["tool_calls"])

            # Check for rate-limit in stderr
            if proc.returncode != 0 and is_retryable_error(proc.stderr or ""):
                if attempt < max_retries:
                    backoff = min(2 ** (attempt + 1), 60)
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
            result["response"] = (e.stdout.decode() if e.stdout else "")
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

    # Confirmation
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
                filename = f"tier_{tier}_{q['id']}_run{r}.json"
                with open(output_dir / filename, "w") as f:
                    json.dump(result, f, indent=2)
                status = "TIMEOUT" if result["timed_out"] else ("ERROR" if result["error"] else "OK")
                print(f"{status} ({result['time_seconds']}s, {result['tool_calls']} calls)")

    print(f"\nDone! {run_count} results saved to {output_dir}")


if __name__ == "__main__":
    main()
