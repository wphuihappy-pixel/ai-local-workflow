#!/usr/bin/env python3
"""
cc-sdd tasks.md → GitHub Issues / Composio AO Bridge

Parses cc-sdd tasks.md format and:
  1. Outputs structured JSON for review
  2. Creates GitHub Issues (if GITHUB_TOKEN and GITHUB_REPO are set)
  3. Outputs Composio AO batch-spawn compatible command

Usage:
  python bridge.py <tasks.md> [--dry-run] [--create-issues]

Environment:
  GITHUB_TOKEN  - GitHub personal access token
  GITHUB_REPO   - owner/repo (e.g. "username/my-project")
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Optional


def parse_tasks(md_path: str) -> list[dict]:
    """Parse cc-sdd tasks.md into structured task list."""
    with open(md_path, "r", encoding="utf-8") as f:
        content = f.read()

    tasks = []
    current_phase = 0
    phase_name = ""

    lines = content.split("\n")
    i = 0
    current_task = None

    while i < len(lines):
        line = lines[i].rstrip()

        # Detect phase headers: ## Phase N: Name or ### Phase N
        phase_match = re.match(r"^#{2,4}\s*(?:Phase\s*)?(\d+)[:.\s-]*(.*)", line, re.IGNORECASE)
        if phase_match:
            current_phase = int(phase_match.group(1))
            phase_name = phase_match.group(2).strip()
            i += 1
            continue

        # Detect task: - [ ] N. Description (P)
        task_match = re.match(
            r"^[-*]\s*\[ \]\s*(\d+(?:\.\d+)?)\.?\s+(.+)$", line
        )
        if task_match:
            # Save previous task
            if current_task:
                tasks.append(current_task)

            task_id = task_match.group(1)
            desc = task_match.group(2).strip()

            # Check for parallel marker — supports both "(P)" suffix and "(P) " prefix
            is_parallel = bool(re.search(r"^\s*\(P\)\s+", desc)) or bool(re.search(r"\(P\)\s*$", desc))
            desc = re.sub(r"^\s*\(P\)\s+", "", desc)
            desc = re.sub(r"\s*\(P\)\s*$", "", desc)

            current_task = {
                "id": task_id,
                "phase": current_phase,
                "phase_name": phase_name,
                "description": desc,
                "parallel": is_parallel,
                "details": [],
                "boundary": "",
                "depends": "",
                "requirements": "",
            }
            i += 1
            continue

        # Collect details for current task
        if current_task and line.strip().startswith("-"):
            detail = line.strip().lstrip("-").strip()

            # Parse metadata fields. Supports both "_FieldName:_ value" and "_FieldName: value_"
            boundary_match = re.match(r"_Boundary:_{0,1}\s*(.+?)\s*$", detail)
            depends_match = re.match(r"_Depends:_{0,1}\s*(.+?)\s*$", detail)
            reqs_match = re.match(r"_Requirements:_{0,1}\s*(.+?)\s*$", detail)

            if boundary_match:
                current_task["boundary"] = boundary_match.group(1).strip().strip("_")
            elif depends_match:
                current_task["depends"] = depends_match.group(1).strip().strip("_")
            elif reqs_match:
                current_task["requirements"] = reqs_match.group(1).strip().strip("_")
            else:
                current_task["details"].append(detail)

        i += 1

    # Save last task
    if current_task:
        tasks.append(current_task)

    return tasks


def group_parallel_tasks(tasks: list[dict]) -> dict[int, list[list[dict]]]:
    """
    Group tasks by phase, then into parallel-executable batches.
    Tasks in the same batch have no cross-dependencies.
    """
    # Group by phase
    phases: dict[int, list[dict]] = {}
    for t in tasks:
        phase = t["phase"]
        if phase not in phases:
            phases[phase] = []
        phases[phase].append(t)

    # Within each phase, group tasks that can run in parallel.
    # Two tasks can run in parallel if:
    #   1. Both are marked (P)
    #   2. Neither depends on any uncompleted task in the same batch
    # Tasks with identical dependency sets can be batched together.
    result = {}
    for phase_num, phase_tasks in sorted(phases.items()):
        batches = []

        # Separate sequential (non-P) tasks and parallel tasks
        remaining = list(phase_tasks)

        while remaining:
            # Find all sequential tasks (no P marker): each gets its own batch
            seq = [t for t in remaining if not t["parallel"]]
            if seq:
                # Take the first sequential task, but first flush any parallel group
                # Actually, sequential tasks just get their own batch
                for s in seq:
                    batches.append([s])
                    remaining.remove(s)
                continue

            # All remaining tasks are parallel-tagged.
            # Group by dependency signature: tasks with same depends can run together
            dep_groups: dict[str, list[dict]] = {}
            for t in remaining:
                sig = t["depends"] or "__none__"
                if sig not in dep_groups:
                    dep_groups[sig] = []
                dep_groups[sig].append(t)

            for tasks_in_group in dep_groups.values():
                batches.append(tasks_in_group)

            remaining = []

        result[phase_num] = batches

    # Topological sort: batches with fewer deps come first
    for phase_num in result:
        batches = result[phase_num]
        # Collect all task IDs in the phase for dep resolution
        all_ids = set()
        for b in batches:
            for t in b:
                all_ids.add(t["id"])

        def batch_dep_count(batch):
            """Count how many incomplete task IDs this batch depends on."""
            deps = set()
            for t in batch:
                if t["depends"]:
                    for d in re.split(r"[, ]+", t["depends"]):
                        d = d.strip()
                        if d and d in all_ids:
                            deps.add(d)
            # Don't count deps that are within the same batch
            own_ids = {t["id"] for t in batch}
            return len(deps - own_ids)

        # Sort batches: no-deps first, then by dep count
        result[phase_num] = sorted(batches, key=batch_dep_count)

    return result


def generate_issue_body(task: dict) -> str:
    """Generate GitHub Issue body from task metadata."""
    parts = [f"## {task['description']}\n"]

    if task["details"]:
        parts.append("### Details")
        for d in task["details"]:
            parts.append(f"- {d}")
        parts.append("")

    meta_parts = []
    if task["boundary"]:
        meta_parts.append(f"**Boundary:** `{task['boundary']}`")
    if task["depends"]:
        meta_parts.append(f"**Depends on:** {task['depends']}")
    if task["requirements"]:
        meta_parts.append(f"**Requirements:** {task['requirements']}")

    if meta_parts:
        parts.append("### Metadata")
        parts.extend(meta_parts)
        parts.append("")

    parts.append(
        "---\n"
        f"*Generated from cc-sdd tasks.md | Phase {task['phase']} | Task {task['id']}*"
    )

    return "\n".join(parts)


def generate_labels(task: dict) -> list[str]:
    """Generate GitHub Issue labels for a task."""
    labels = [f"phase-{task['phase']}"]
    if task["parallel"]:
        labels.append("parallel")
    if task["boundary"]:
        # Create labels from boundary components
        for comp in re.split(r",\s*", task["boundary"]):
            comp = comp.strip().rstrip("/").lower().replace(" ", "-")
            if comp:
                labels.append(f"area:{comp}")
    return labels


def print_summary(tasks: list[dict], groups: dict):
    """Print human-readable task summary."""
    print("=" * 60)
    print("  cc-sdd tasks.md → GitHub Issues Bridge")
    print("=" * 60)
    print(f"\nTotal tasks: {len(tasks)}")
    print(f"Total phases: {len(groups)}")
    print()

    for phase_num in sorted(groups.keys()):
        batches = groups[phase_num]
        total_in_phase = sum(len(b) for b in batches)
        parallel_batches = sum(1 for b in batches if len(b) > 1)
        print(f"Phase {phase_num} ({total_in_phase} tasks, {len(batches)} batches, {parallel_batches} parallel):")
        for bi, batch in enumerate(batches):
            batch_label = "PARALLEL" if len(batch) > 1 else "sequential"
            task_ids = [t["id"] for t in batch]
            descs = [t["description"][:60] for t in batch]
            print(f"  Batch {bi+1} [{batch_label}]: {task_ids}")
            for d in descs:
                print(f"    - {d}")
        print()


def output_composio_command(groups: dict):
    """Output Composio AO batch-spawn commands."""
    print("\n--- Composio AO Commands ---\n")
    for phase_num in sorted(groups.keys()):
        batches = groups[phase_num]
        for bi, batch in enumerate(batches):
            if len(batch) > 1:
                issue_ids = " ".join([f"#{t['id']}" for t in batch])
                print(f"# Phase {phase_num} Batch {bi+1} (PARALLEL)")
                print(f"ao batch-spawn {issue_ids}")
                print()


def create_github_issues(tasks: list[dict], repo: str) -> list[str]:
    """Create GitHub Issues via gh CLI or API."""
    issue_urls = []
    labels_cache: dict[str, bool] = {}

    for task in tasks:
        title = f"[P{task['phase']}] {task['description']}"
        body = generate_issue_body(task)
        labels = generate_labels(task)

        print(f"\nCreating issue: {title}")
        print(f"  Labels: {', '.join(labels)}")

        # Try gh CLI first, then GitHub API
        try:
            label_args = [f"--label={l}" for l in labels]
            result = subprocess.run(
                ["gh", "issue", "create", "--repo", repo, "--title", title,
                 "--body", body] + label_args,
                capture_output=True, text=True, timeout=30,
            )
            if result.returncode == 0:
                url = result.stdout.strip()
                issue_urls.append(url)
                print(f"  ✓ {url}")
            else:
                print(f"  ✗ gh CLI failed: {result.stderr}")
                # Fallback to API
                url = _create_via_api(title, body, labels, repo)
                if url:
                    issue_urls.append(url)
        except FileNotFoundError:
            # gh not installed, try API
            url = _create_via_api(title, body, labels, repo)
            if url:
                issue_urls.append(url)

    return issue_urls


def _create_via_api(title: str, body: str, labels: list[str], repo: str) -> Optional[str]:
    """Create GitHub Issue via REST API."""
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("  ✗ GITHUB_TOKEN not set. Skipping API creation.")
        return None

    import urllib.request
    import urllib.error

    api_url = f"https://api.github.com/repos/{repo}/issues"
    data = json.dumps({"title": title, "body": body, "labels": labels}).encode()

    req = urllib.request.Request(api_url, data=data, method="POST")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Content-Type", "application/json")

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            result = json.loads(resp.read())
            url = result.get("html_url", "")
            print(f"  ✓ {url}")
            return url
    except urllib.error.HTTPError as e:
        print(f"  ✗ API error: {e.code} {e.reason}")
        return None


def main():
    parser = argparse.ArgumentParser(
        description="Bridge cc-sdd tasks.md to GitHub Issues / Composio AO"
    )
    parser.add_argument("tasks_md", nargs="?", default="tasks.md",
                        help="Path to cc-sdd tasks.md (default: tasks.md)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Parse and print summary only, no issues created")
    parser.add_argument("--create-issues", action="store_true",
                        help="Create GitHub Issues (requires GITHUB_TOKEN & GITHUB_REPO)")
    parser.add_argument("--composio", action="store_true",
                        help="Output Composio AO batch-spawn commands")
    parser.add_argument("--json", action="store_true",
                        help="Output parsed tasks as JSON")
    args = parser.parse_args()

    if not Path(args.tasks_md).exists():
        print(f"Error: {args.tasks_md} not found.")
        print("Run cc-sdd /kiro-spec-tasks first to generate tasks.md")
        sys.exit(1)

    tasks = parse_tasks(args.tasks_md)
    if not tasks:
        print("No tasks found in the file.")
        sys.exit(1)

    groups = group_parallel_tasks(tasks)
    print_summary(tasks, groups)

    if args.json:
        print("\n--- JSON Output ---")
        print(json.dumps(tasks, indent=2, ensure_ascii=False))

    if args.composio:
        output_composio_command(groups)

    if args.create_issues:
        repo = os.environ.get("GITHUB_REPO")
        if not repo:
            print("\nError: GITHUB_REPO not set. Set it to 'owner/repo'.")
            sys.exit(1)
        urls = create_github_issues(tasks, repo)
        print(f"\nCreated {len(urls)} issues.")

    if args.dry_run or (not args.create_issues and not args.json and not args.composio):
        print("\nTip: Use --create-issues to create GitHub Issues")
        print("     Use --composio to get Composio AO commands")
        print("     Use --json for structured JSON output")


if __name__ == "__main__":
    main()
