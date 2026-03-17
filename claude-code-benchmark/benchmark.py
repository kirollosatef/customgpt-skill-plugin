"""Phase 2: Run claude -p at each tier and capture metrics.

TOKEN TRACKING:
Uses --output-format json to get structured output from Claude Code CLI.
The JSON response contains the result text. Token counts are estimated from
the response length since claude -p does not expose token usage directly.

MODEL CONTROL:
Use --model flag to pin a specific model (e.g., sonnet, opus).
This is critical for benchmark reproducibility.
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


def parse_json_response(stdout):
    """Parse structured JSON output from claude -p --output-format json.

    Returns dict with 'result' (response text) and any other fields.
    Falls back to treating stdout as plain text if JSON parsing fails.
    """
    try:
        data = json.loads(stdout)
        return {
            "response": data.get("result", data.get("content", stdout)),
            "raw_json": data,
        }
    except (json.JSONDecodeError, TypeError):
        return {
            "response": stdout,
            "raw_json": None,
        }


def extract_tool_calls_from_json(raw_json):
    """Extract tool call count from structured JSON if available."""
    if not raw_json:
        return 0

    # Check common fields that might contain tool usage info
    tool_count = 0

    # If the JSON has a 'tool_uses' or 'tools' field
    if isinstance(raw_json, dict):
        tool_count = raw_json.get("num_tool_uses", 0)
        if not tool_count and "tool_uses" in raw_json:
            tool_count = len(raw_json["tool_uses"])
        if not tool_count and "stats" in raw_json:
            stats = raw_json["stats"]
            if isinstance(stats, dict):
                tool_count = stats.get("tool_calls", 0)

    return tool_count


def extract_tokens_from_json(raw_json):
    """Extract token counts from structured JSON if available."""
    if not raw_json or not isinstance(raw_json, dict):
        return None

    # Check for direct token fields
    input_tokens = raw_json.get("input_tokens", 0)
    output_tokens = raw_json.get("output_tokens", 0)
    if input_tokens or output_tokens:
        return input_tokens + output_tokens

    # Check nested usage/stats
    for key in ("usage", "stats", "metadata"):
        nested = raw_json.get(key, {})
        if isinstance(nested, dict):
            inp = nested.get("input_tokens", 0)
            out = nested.get("output_tokens", 0)
            total = nested.get("total_tokens", 0)
            if total:
                return total
            if inp or out:
                return inp + out

    return None


def estimate_tokens(response_text, tool_calls):
    """Fallback token estimation when structured data unavailable.

    Formula: (response_chars / 4) + (tool_calls * 500) + base_overhead
    The base_overhead accounts for the input (file reads, system prompt).
    """
    base_overhead = 2000  # Minimum for system prompt + small context
    return base_overhead + (len(response_text) // 4) + (tool_calls * 500)


def parse_tool_calls_from_text(output_text):
    """Fallback: count tool calls from plain text output."""
    patterns = [r"\bRead\b", r"\bGrep\b", r"\bGlob\b", r"\bBash\b",
                r"Tool:", r"tool_use"]
    count = 0
    for pattern in patterns:
        count += len(re.findall(pattern, output_text))
    return count


def is_retryable_error(error_str):
    """Check if an error is a transient infrastructure issue worth retrying."""
    retryable_patterns = ["rate limit", "429", "connection refused", "connection reset",
                          "ECONNRESET", "EPIPE", "broken pipe", "overloaded"]
    return any(p in error_str.lower() for p in retryable_patterns)


def build_command(question, model=None, output_format="json", max_turns=None):
    """Build the claude CLI command with all flags."""
    cmd = ["claude", "-p", question]

    if model:
        cmd.extend(["--model", model])

    if output_format:
        cmd.extend(["--output-format", output_format])

    if max_turns:
        cmd.extend(["--max-turns", str(max_turns)])

    return cmd


def run_single_benchmark(question, tier, tier_dir, timeout, run_number,
                         model=None, max_turns=None, max_retries=3):
    """Run a single claude -p query with exponential backoff retry on transient errors."""
    result = {
        "tier": tier,
        "question_id": question["id"],
        "question_type": question["type"],
        "run": run_number,
        "question": question["question"],
        "model": model or "default",
        "response": "",
        "time_seconds": 0,
        "tool_calls": 0,
        "tokens_estimated": 0,
        "timed_out": False,
        "error": None,
    }

    cmd = build_command(question["question"], model=model,
                        output_format="json", max_turns=max_turns)

    for attempt in range(max_retries + 1):
        start = time.time()
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(tier_dir),
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            elapsed = time.time() - start
            result["time_seconds"] = round(elapsed, 2)

            # Parse structured JSON output
            parsed = parse_json_response(proc.stdout)
            result["response"] = parsed["response"]

            # Extract metrics from JSON if available
            raw_json = parsed["raw_json"]
            tool_calls = extract_tool_calls_from_json(raw_json)
            if not tool_calls:
                tool_calls = parse_tool_calls_from_text(proc.stdout + (proc.stderr or ""))
            result["tool_calls"] = tool_calls

            tokens = extract_tokens_from_json(raw_json)
            if tokens is None:
                tokens = estimate_tokens(result["response"], tool_calls)
            result["tokens_estimated"] = tokens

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
            stdout = ""
            if e.stdout:
                stdout = e.stdout.decode() if isinstance(e.stdout, bytes) else e.stdout
            result["response"] = stdout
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
    parser.add_argument("--model", default=None,
                        help="Claude model to use (e.g., sonnet, opus). Default: CLI default")
    parser.add_argument("--max-turns", type=int, default=None,
                        help="Max tool-use turns per query (cost safety net)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print commands without executing")
    parser.add_argument("--max-tier", type=int, default=None,
                        help="Stop after this tier size")
    parser.add_argument("--yes", "-y", action="store_true",
                        help="Skip confirmation prompt")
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
    model_str = args.model or "default"
    print(f"Benchmark: {len(tiers)} tiers x {len(questions)} questions x {repetitions} reps = {total_runs} runs")
    print(f"Model: {model_str}")

    if args.dry_run:
        for tier in tiers:
            for q in questions:
                for r in range(1, repetitions + 1):
                    tier_dir = config["benchmark"]["cwd_template"].format(tier=tier)
                    cmd = build_command(q["question"][:50] + "...", model=args.model,
                                        output_format="json", max_turns=args.max_turns)
                    print(f"  [DRY RUN] {' '.join(cmd)} cwd={tier_dir} (run {r})")
        return

    # Confirmation
    if not args.yes:
        print(f"Estimated worst-case runtime: {total_runs * 5 // 60} minutes")
        confirm = input("Proceed? [y/N] ")
        if confirm.lower() != "y":
            print("Aborted.")
            return

    run_count = 0
    for tier in tiers:
        tier_dir = Path(config["benchmark"]["cwd_template"].format(tier=tier))
        timeout = get_timeout(tier, config)
        print(f"\n--- Tier {tier} (timeout: {timeout}s, model: {model_str}) ---")

        if not tier_dir.exists():
            print(f"  WARNING: {tier_dir} does not exist. Run generate.py first. Skipping.")
            continue

        for q in questions:
            for r in range(1, repetitions + 1):
                run_count += 1
                print(f"  [{run_count}/{total_runs}] {q['id']} run {r}...", end=" ", flush=True)
                result = run_single_benchmark(
                    q, tier, tier_dir, timeout, r,
                    model=args.model, max_turns=args.max_turns,
                )
                filename = f"tier_{tier}_{q['id']}_run{r}.json"
                with open(output_dir / filename, "w") as f:
                    json.dump(result, f, indent=2)
                status = "TIMEOUT" if result["timed_out"] else ("ERROR" if result["error"] else "OK")
                print(f"{status} ({result['time_seconds']}s, {result['tool_calls']} calls, ~{result['tokens_estimated']} tokens)")

    print(f"\nDone! {run_count} results saved to {output_dir}")


if __name__ == "__main__":
    main()
