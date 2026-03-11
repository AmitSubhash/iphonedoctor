"""Tests for Apple Intelligence drain analyzer."""

from __future__ import annotations

from pathlib import Path

from iphonedoctor.analyzers import run_all
from iphonedoctor.crashes import parse_all_reports


def test_apple_intel_detection(tmp_crash_dir: Path) -> None:
    ips_files = list(tmp_crash_dir.glob("*.ips"))
    reports = parse_all_reports(ips_files)

    result = run_all(reports)

    # SiriSearchFeedback (25) + knowledgeconstructiond (1) are AI processes
    assert result.apple_intel.total_events > 0
    assert "SiriSearchFeedback" in result.apple_intel.processes_seen
    assert result.apple_intel.is_significant_drain is True


def test_no_ai_drain_when_absent() -> None:
    result = run_all([])
    assert result.apple_intel.total_events == 0
    assert result.apple_intel.is_significant_drain is False
