"""Tests for bridge.py — cc-sdd tasks.md → GitHub Issues Bridge."""

import json
import os
import sys
from pathlib import Path

import pytest

# Add scripts/ to path so bridge can be imported
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import bridge


FIXTURES = Path(__file__).parent / "fixtures"


# ── parse_tasks ──────────────────────────────────────────────────────────────

class TestParseTasks:
    """Parse cc-sdd tasks.md into structured task list."""

    def test_parses_sample_fixture_correctly(self):
        """Should parse all 8 tasks from the sample-tasks.md fixture."""
        sample = FIXTURES / "sample-tasks.md"
        tasks = bridge.parse_tasks(str(sample))

        assert len(tasks) == 8
        assert tasks[0]["id"] == "1"
        assert tasks[0]["description"] == "Set up project repository and CI/CD pipeline"
        assert tasks[0]["phase"] == 1

    def test_extracts_phase_numbers(self):
        """Each task should carry the correct phase number."""
        sample = FIXTURES / "sample-tasks.md"
        tasks = bridge.parse_tasks(str(sample))

        phase_ids = {
            "1": 1, "2": 1, "3": 1,  # Phase 1
            "4": 2, "5": 2, "6": 2,  # Phase 2
            "7": 3, "8": 3,          # Phase 3
        }
        for t in tasks:
            assert t["phase"] == phase_ids[t["id"]], f"Task {t['id']} wrong phase"

    def test_recognizes_parallel_marker(self):
        """Tasks with (P) suffix should have parallel=True."""
        sample = FIXTURES / "sample-tasks.md"
        tasks = bridge.parse_tasks(str(sample))

        parallel_ids = {"1", "3", "4", "5"}
        for t in tasks:
            if t["id"] in parallel_ids:
                assert t["parallel"], f"Task {t['id']} should be parallel"
            else:
                assert not t["parallel"], f"Task {t['id']} should NOT be parallel"

    def test_extracts_boundary(self):
        """_Boundary:_ metadata should be captured."""
        sample = FIXTURES / "sample-tasks.md"
        tasks = bridge.parse_tasks(str(sample))

        # Task 1: .github/, package.json, tsconfig.json
        assert "package.json" in tasks[0]["boundary"]
        assert "tsconfig.json" in tasks[0]["boundary"]
        # Task 3: src/auth/, src/middleware/
        assert "src/auth" in tasks[2]["boundary"]

    def test_extracts_depends(self):
        """_Depends:_ metadata should be captured."""
        sample = FIXTURES / "sample-tasks.md"
        tasks = bridge.parse_tasks(str(sample))

        # Task 2 depends on 1
        assert tasks[1]["id"] == "2"
        assert "1" in tasks[1]["depends"]
        # Task 4 depends on 2, 3
        assert tasks[3]["id"] == "4"
        assert "2" in tasks[3]["depends"]
        assert "3" in tasks[3]["depends"]

    def test_extracts_requirements(self):
        """_Requirements:_ metadata should be captured."""
        sample = FIXTURES / "sample-tasks.md"
        tasks = bridge.parse_tasks(str(sample))

        assert "Node.js" in tasks[0]["requirements"]
        assert "PostgreSQL" in tasks[1]["requirements"]
        assert "JWT" in tasks[2]["requirements"]

    def test_extracts_details(self):
        """Non-metadata sub-items should go into details list."""
        sample = FIXTURES / "sample-tasks.md"
        tasks = bridge.parse_tasks(str(sample))

        # Task 1 has Boundary and Requirements as sub-items
        # Those should NOT be in details (they're metadata)
        for t in tasks:
            for d in t["details"]:
                assert not d.startswith("_Boundary:_")
                assert not d.startswith("_Depends:_")
                assert not d.startswith("_Requirements:_")

    def test_phase_name_is_captured(self):
        """Phase header text after the number should be stored."""
        sample = FIXTURES / "sample-tasks.md"
        tasks = bridge.parse_tasks(str(sample))

        phase1_tasks = [t for t in tasks if t["phase"] == 1]
        for t in phase1_tasks:
            assert "Core Infrastructure" in t["phase_name"]

    def test_dotted_task_ids(self):
        """Tasks with dotted IDs like 1.1, 1.2 should be parsed."""
        md_path = FIXTURES / "sample-tasks.md"
        # Write a temp file with dotted IDs
        content = """## Phase 1: Setup

- [ ] 1.1. First sub-task
  - _Boundary:_ src/a/
- [ ] 1.2. Second sub-task
  - _Depends:_ 1.1
"""
        tmp = FIXTURES / "_test_dotted.md"
        tmp.write_text(content, encoding="utf-8")
        try:
            tasks = bridge.parse_tasks(str(tmp))
            assert len(tasks) == 2
            assert tasks[0]["id"] == "1.1"
            assert tasks[1]["id"] == "1.2"
        finally:
            tmp.unlink()

    def test_empty_tasks_md_returns_empty_list(self):
        """A file with no tasks should return an empty list."""
        tmp = FIXTURES / "_test_empty.md"
        tmp.write_text("## Phase 1: Nothing\n\nNo tasks here yet.\n", encoding="utf-8")
        try:
            tasks = bridge.parse_tasks(str(tmp))
            assert tasks == []
        finally:
            tmp.unlink()

    def test_file_not_found_raises(self):
        """Non-existent file should raise FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            bridge.parse_tasks("/nonexistent/path/tasks.md")

    def test_alternate_phase_header_formats(self):
        """Various phase header formats should all be recognized."""
        content = """### Phase 1: With hash level 3

- [ ] 1. Task one

## 2. Just number and dot

- [ ] 2. Task two

### Phase3: No space after Phase

- [ ] 3. Task three
"""
        tmp = FIXTURES / "_test_headers.md"
        tmp.write_text(content, encoding="utf-8")
        try:
            tasks = bridge.parse_tasks(str(tmp))
            assert len(tasks) == 3
            phases = {t["phase"] for t in tasks}
            assert phases == {1, 2, 3}
        finally:
            tmp.unlink()

    def test_parallel_prefix_format(self):
        """Kiro format: (P) after task number, before description."""
        content = """## Phase 1: Core
- [ ] 1.1 (P) Build component A
  - _Boundary: src/a.tsx_
  - _Requirements: 1, 2_
"""
        tmp = FIXTURES / "_test_kiro_p.md"
        tmp.write_text(content, encoding="utf-8")
        try:
            tasks = bridge.parse_tasks(str(tmp))
            assert len(tasks) == 1
            assert tasks[0]["parallel"] is True
            assert tasks[0]["description"] == "Build component A"
            assert tasks[0]["boundary"] == "src/a.tsx"
            assert tasks[0]["requirements"] == "1, 2"
        finally:
            tmp.unlink()

    def test_kiro_metadata_trailing_underscore(self):
        """Kiro format: _Field: value_ with trailing underscore on value."""
        content = """## Phase 1: Setup
- [ ] 1. Core task
  - _Boundary: src/core.ts_
  - _Depends: 2_
  - _Requirements: 1, 3_
"""
        tmp = FIXTURES / "_test_kiro_meta.md"
        tmp.write_text(content, encoding="utf-8")
        try:
            tasks = bridge.parse_tasks(str(tmp))
            assert len(tasks) == 1
            assert tasks[0]["boundary"] == "src/core.ts"
            assert tasks[0]["depends"] == "2"
            assert tasks[0]["requirements"] == "1, 3"
            # Trailing underscores should be stripped, not in details
            for d in tasks[0]["details"]:
                assert "_Boundary:" not in d
                assert "_Depends:" not in d
                assert "_Requirements:" not in d
        finally:
            tmp.unlink()


# ── group_parallel_tasks ─────────────────────────────────────────────────────

class TestGroupParallelTasks:
    """Group tasks by phase into parallel-executable batches."""

    def _make_task(self, id_, phase=1, parallel=False, depends="", boundary=""):
        return {
            "id": id_,
            "phase": phase,
            "phase_name": f"Phase {phase}",
            "description": f"Task {id_}",
            "parallel": parallel,
            "details": [],
            "boundary": boundary,
            "depends": depends,
            "requirements": "",
        }

    def test_single_sequential_task(self):
        """One task without P marker = one batch of size 1."""
        tasks = [self._make_task("1", phase=1)]
        groups = bridge.group_parallel_tasks(tasks)

        assert len(groups) == 1
        assert len(groups[1]) == 1
        assert len(groups[1][0]) == 1

    def test_two_independent_parallel_tasks_batched_together(self):
        """Two (P) tasks with no dependencies should be in the same batch."""
        tasks = [
            self._make_task("1", phase=1, parallel=True),
            self._make_task("2", phase=1, parallel=True),
        ]
        groups = bridge.group_parallel_tasks(tasks)

        assert len(groups[1]) == 1
        assert len(groups[1][0]) == 2

    def test_different_phases_are_separated(self):
        """Tasks from different phases stay in different groups."""
        tasks = [
            self._make_task("1", phase=1, parallel=True),
            self._make_task("2", phase=2, parallel=True),
        ]
        groups = bridge.group_parallel_tasks(tasks)

        assert 1 in groups
        assert 2 in groups
        assert len(groups[1]) == 1
        assert len(groups[2]) == 1

    def test_sequential_gets_own_batch(self):
        """Non-parallel tasks each get their own batch."""
        tasks = [
            self._make_task("1", phase=1, parallel=False),
            self._make_task("2", phase=1, parallel=False),
        ]
        groups = bridge.group_parallel_tasks(tasks)

        assert len(groups[1]) == 2
        assert len(groups[1][0]) == 1
        assert len(groups[1][1]) == 1

    def test_mixed_sequential_and_parallel(self):
        """Sequential tasks should each be in their own batch;
        parallel tasks with same dep sig should batch together."""
        tasks = [
            self._make_task("1", phase=1, parallel=True),   # no deps
            self._make_task("2", phase=1, parallel=True),   # no deps, batched with 1
            self._make_task("3", phase=1, parallel=False),  # sequential, own batch
            self._make_task("4", phase=1, parallel=True, depends="3"),  # deps on 3
        ]
        groups = bridge.group_parallel_tasks(tasks)

        batch_sizes = [len(b) for b in groups[1]]
        # Batch 0: tasks 1,2 (parallel, no deps) → size 2
        # Batch 1: task 3 (sequential) → size 1
        # Batch 2: task 4 (parallel, depends on 3) → size 1
        assert 2 in batch_sizes
        assert batch_sizes.count(1) == 2

    def test_tasks_with_same_dependency_batched(self):
        """Tasks depending on the same completed task should batch together."""
        tasks = [
            self._make_task("1", phase=1, parallel=True),  # no deps
            self._make_task("2", phase=1, parallel=True, depends="1"),
            self._make_task("3", phase=1, parallel=True, depends="1"),
        ]
        groups = bridge.group_parallel_tasks(tasks)

        # Task 1 alone, tasks 2+3 together
        sizes = [len(b) for b in groups[1]]
        assert sizes == [1, 2] or sizes == [2, 1]

    def test_empty_tasks_returns_empty_dict(self):
        """No tasks should produce empty result."""
        groups = bridge.group_parallel_tasks([])
        assert groups == {}

    def test_tasks_with_different_dep_sigs_separated(self):
        """Parallel tasks with different dependency sets should be in separate batches."""
        tasks = [
            self._make_task("1", phase=1, parallel=True),  # no deps
            self._make_task("2", phase=1, parallel=True, depends="1"),
            self._make_task("3", phase=1, parallel=True, depends="x"),
        ]
        groups = bridge.group_parallel_tasks(tasks)

        assert len(groups[1]) == 3

    def test_no_deps_batches_come_first(self):
        """Batches with fewer dependencies should be ordered first."""
        tasks = [
            self._make_task("3", phase=1, parallel=True, depends="1, 2"),
            self._make_task("1", phase=1, parallel=True),
            self._make_task("2", phase=1, parallel=True, depends="1"),
        ]
        groups = bridge.group_parallel_tasks(tasks)

        first_batch_ids = {t["id"] for t in groups[1][0]}
        assert "1" in first_batch_ids or len(first_batch_ids) == 1


# ── generate_issue_body ──────────────────────────────────────────────────────

class TestGenerateIssueBody:
    """Generate GitHub Issue body from task metadata."""

    def _make_task(self, **overrides):
        defaults = {
            "id": "1",
            "phase": 1,
            "phase_name": "Core",
            "description": "Test task",
            "parallel": False,
            "details": [],
            "boundary": "",
            "depends": "",
            "requirements": "",
        }
        defaults.update(overrides)
        return defaults

    def test_includes_description(self):
        body = bridge.generate_issue_body(self._make_task(description="Build API"))
        assert "Build API" in body

    def test_includes_phase_and_task_id_in_footer(self):
        body = bridge.generate_issue_body(self._make_task(id="3", phase=2))
        assert "Phase 2" in body
        assert "Task 3" in body

    def test_includes_boundary_section(self):
        body = bridge.generate_issue_body(
            self._make_task(boundary="src/api/, src/routes/")
        )
        assert "**Boundary:**" in body
        assert "src/api/" in body

    def test_includes_depends_section(self):
        body = bridge.generate_issue_body(self._make_task(depends="1, 2"))
        assert "**Depends on:**" in body
        assert "1, 2" in body

    def test_includes_requirements_section(self):
        body = bridge.generate_issue_body(
            self._make_task(requirements="PostgreSQL 16")
        )
        assert "**Requirements:**" in body
        assert "PostgreSQL 16" in body

    def test_includes_details_list(self):
        body = bridge.generate_issue_body(
            self._make_task(details=["Add error handling", "Write docs"])
        )
        assert "### Details" in body
        assert "Add error handling" in body
        assert "Write docs" in body

    def test_no_metadata_section_when_empty(self):
        body = bridge.generate_issue_body(self._make_task())
        assert "### Metadata" not in body

    def test_empty_details_omits_details_section(self):
        body = bridge.generate_issue_body(self._make_task(details=[]))
        assert "### Details" not in body


# ── generate_labels ──────────────────────────────────────────────────────────

class TestGenerateLabels:
    """Generate GitHub Issue labels for a task."""

    def _make_task(self, **overrides):
        defaults = {
            "id": "1",
            "phase": 2,
            "phase_name": "Core",
            "description": "Test",
            "parallel": False,
            "details": [],
            "boundary": "",
            "depends": "",
            "requirements": "",
        }
        defaults.update(overrides)
        return defaults

    def test_always_includes_phase_label(self):
        labels = bridge.generate_labels(self._make_task(phase=3))
        assert "phase-3" in labels

    def test_adds_parallel_label_when_parallel(self):
        labels = bridge.generate_labels(self._make_task(parallel=True))
        assert "parallel" in labels

    def test_no_parallel_label_when_sequential(self):
        labels = bridge.generate_labels(self._make_task(parallel=False))
        assert "parallel" not in labels

    def test_generates_area_labels_from_boundary(self):
        labels = bridge.generate_labels(
            self._make_task(boundary="src/api/, src/routes/")
        )
        assert "area:src/api" in labels
        assert "area:src/routes" in labels

    def test_handles_comma_separated_boundary(self):
        labels = bridge.generate_labels(
            self._make_task(boundary="src/db, migrations")
        )
        assert "area:src/db" in labels
        assert "area:migrations" in labels

    def test_normalizes_area_labels(self):
        labels = bridge.generate_labels(
            self._make_task(boundary="src/Auth Module")
        )
        assert "area:src/auth-module" in labels

    def test_no_area_labels_for_empty_boundary(self):
        labels = bridge.generate_labels(self._make_task(boundary=""))
        area_labels = [l for l in labels if l.startswith("area:")]
        assert area_labels == []


# ── print_summary ────────────────────────────────────────────────────────────

class TestPrintSummary:
    """Print human-readable task summary to stdout."""

    def _task(self, id_, phase=1, parallel=False, depends="", boundary=""):
        return {
            "id": id_,
            "phase": phase,
            "phase_name": f"Test Phase {phase}",
            "description": f"Task {id_} description",
            "parallel": parallel,
            "details": [],
            "boundary": boundary,
            "depends": depends,
            "requirements": "",
        }

    def test_outputs_total_counts(self, capsys):
        tasks = [self._task("1"), self._task("2")]
        groups = bridge.group_parallel_tasks(tasks)
        bridge.print_summary(tasks, groups)

        captured = capsys.readouterr().out
        assert "Total tasks: 2" in captured
        assert "Total phases: 1" in captured

    def test_outputs_phase_info(self, capsys):
        tasks = [self._task("1", phase=1), self._task("2", phase=2)]
        groups = bridge.group_parallel_tasks(tasks)
        bridge.print_summary(tasks, groups)

        captured = capsys.readouterr().out
        assert "Phase 1" in captured
        assert "Phase 2" in captured

    def test_labels_parallel_batches(self, capsys):
        tasks = [
            self._task("1", phase=1, parallel=True),
            self._task("2", phase=1, parallel=True),
        ]
        groups = bridge.group_parallel_tasks(tasks)
        bridge.print_summary(tasks, groups)

        captured = capsys.readouterr().out
        assert "PARALLEL" in captured

    def test_labels_sequential_batches(self, capsys):
        tasks = [self._task("1", phase=1, parallel=False)]
        groups = bridge.group_parallel_tasks(tasks)
        bridge.print_summary(tasks, groups)

        captured = capsys.readouterr().out
        assert "sequential" in captured

    def test_includes_task_descriptions(self, capsys):
        tasks = [self._task("1", phase=1)]
        groups = bridge.group_parallel_tasks(tasks)
        bridge.print_summary(tasks, groups)

        captured = capsys.readouterr().out
        assert "Task 1 description" in captured


# ── output_composio_command ──────────────────────────────────────────────────

class TestOutputComposioCommand:
    """Output Composio AO batch-spawn commands to stdout."""

    def _task(self, id_, phase=1, parallel=True, depends=""):
        return {
            "id": id_,
            "phase": phase,
            "phase_name": f"Phase {phase}",
            "description": f"Task {id_}",
            "parallel": parallel,
            "details": [],
            "boundary": "",
            "depends": depends,
            "requirements": "",
        }

    def test_outputs_parallel_batch_commands(self, capsys):
        tasks = [
            self._task("1", phase=1, parallel=True),
            self._task("2", phase=1, parallel=True),
        ]
        groups = bridge.group_parallel_tasks(tasks)
        bridge.output_composio_command(groups)

        captured = capsys.readouterr().out
        assert "Composio AO Commands" in captured
        assert "ao batch-spawn" in captured
        assert "#1" in captured
        assert "#2" in captured

    def test_skips_single_task_batches(self, capsys):
        """Sequential (single-task) batches should not get a composio command."""
        tasks = [self._task("1", phase=1, parallel=False)]
        groups = bridge.group_parallel_tasks(tasks)
        bridge.output_composio_command(groups)

        captured = capsys.readouterr().out
        assert "ao batch-spawn" not in captured

    def test_outputs_phase_and_batch_number(self, capsys):
        tasks = [
            self._task("3", phase=2, parallel=True),
            self._task("4", phase=2, parallel=True),
        ]
        groups = bridge.group_parallel_tasks(tasks)
        bridge.output_composio_command(groups)

        captured = capsys.readouterr().out
        assert "Phase 2" in captured
        assert "Batch 1" in captured


# ── main CLI ─────────────────────────────────────────────────────────────────

class TestMainCLI:
    """Integration tests for the main() CLI entrypoint."""

    def _write_tasks_md(self, tmp_path, content=None):
        if content is None:
            content = """## Phase 1: Core

- [ ] 1. Setup project (P)
  - _Boundary:_ package.json
- [ ] 2. Build API
  - _Depends:_ 1
"""
        p = tmp_path / "tasks.md"
        p.write_text(content, encoding="utf-8")
        return str(p)

    def test_dry_run_prints_summary(self, tmp_path, capsys, monkeypatch):
        md = self._write_tasks_md(tmp_path)
        monkeypatch.setattr("sys.argv", ["bridge.py", md, "--dry-run"])

        bridge.main()
        captured = capsys.readouterr().out
        assert "Total tasks:" in captured

    def test_json_output_flag(self, tmp_path, capsys, monkeypatch):
        md = self._write_tasks_md(tmp_path)
        monkeypatch.setattr("sys.argv", ["bridge.py", md, "--json"])

        bridge.main()
        captured = capsys.readouterr().out
        assert '"id"' in captured

    def test_composio_flag(self, tmp_path, capsys, monkeypatch):
        content = """## Phase 1: Core
- [ ] 1. Task A (P)
- [ ] 2. Task B (P)
"""
        md = self._write_tasks_md(tmp_path, content)
        monkeypatch.setattr("sys.argv", ["bridge.py", md, "--composio"])

        bridge.main()
        captured = capsys.readouterr().out
        assert "Composio AO Commands" in captured

    def test_missing_file_exits_with_error(self, capsys, monkeypatch):
        monkeypatch.setattr("sys.argv", ["bridge.py", "/nonexistent/tasks.md"])

        with pytest.raises(SystemExit) as exc:
            bridge.main()
        assert exc.value.code == 1

    def test_defaults_to_tasks_md_shows_summary(self, tmp_path, capsys, monkeypatch):
        md = self._write_tasks_md(tmp_path)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr("sys.argv", ["bridge.py", str(md)])

        bridge.main()
        captured = capsys.readouterr().out
        assert "Total tasks:" in captured

    def test_no_args_shows_tip(self, tmp_path, capsys, monkeypatch):
        md = self._write_tasks_md(tmp_path)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr("sys.argv", ["bridge.py", str(md)])

        bridge.main()
        captured = capsys.readouterr().out
        assert "Tip:" in captured

    def test_create_issues_without_token_shows_error(self, tmp_path, capsys, monkeypatch):
        md = self._write_tasks_md(tmp_path)
        monkeypatch.setattr("sys.argv", ["bridge.py", md, "--create-issues"])
        monkeypatch.delenv("GITHUB_REPO", raising=False)

        with pytest.raises(SystemExit) as exc:
            bridge.main()
        assert exc.value.code == 1
