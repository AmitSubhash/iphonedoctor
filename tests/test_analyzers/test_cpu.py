"""Tests for CPU violation analyzer."""

from __future__ import annotations

from pathlib import Path

from iphonedoctor.analyzers.cpu import analyze
from iphonedoctor.crashes import parse_all_reports


def test_analyze_empty() -> None:
    result = analyze([])
    assert result.total_violations == 0


def test_analyze_cpu_violations(tmp_crash_dir: Path) -> None:
    ips_files = list(tmp_crash_dir.glob("*.ips"))
    reports = parse_all_reports(ips_files)

    result = analyze(reports)
    assert result.total_violations == 1

    # knowledgeconstructiond is an AI process
    assert len(result.apple_intel_violations) == 1
    assert result.apple_intel_violations[0].process == "knowledgeconstructiond"
