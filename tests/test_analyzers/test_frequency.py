"""Tests for frequency analyzer."""

from __future__ import annotations

from pathlib import Path

from iphonedoctor.analyzers.frequency import analyze
from iphonedoctor.crashes import parse_all_reports


def test_analyze_empty() -> None:
    result = analyze([])
    assert result.total_crashes == 0


def test_analyze_frequency(tmp_crash_dir: Path) -> None:
    ips_files = list(tmp_crash_dir.glob("*.ips"))
    reports = parse_all_reports(ips_files)

    result = analyze(reports)
    assert result.total_crashes == len(reports)
    assert len(result.top_crashing_apps) > 0

    # SiriSearchFeedback should be top crasher (25 in fixtures)
    top_name, top_count = result.top_crashing_apps[0]
    assert top_name == "SiriSearchFeedback"
    assert top_count == 25
