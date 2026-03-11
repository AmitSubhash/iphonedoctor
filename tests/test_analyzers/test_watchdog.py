"""Tests for watchdog timeout analyzer."""

from __future__ import annotations

from pathlib import Path

from iphonedoctor.analyzers.watchdog import analyze
from iphonedoctor.crashes import parse_all_reports


def test_analyze_empty() -> None:
    result = analyze([])
    assert result.total_timeouts == 0


def test_analyze_watchdog(tmp_crash_dir: Path) -> None:
    ips_files = list(tmp_crash_dir.glob("*.ips"))
    reports = parse_all_reports(ips_files)

    result = analyze(reports)
    assert result.total_timeouts == 1
    assert "WhatsApp" in result.by_process
