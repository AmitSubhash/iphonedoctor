"""Tests for Jetsam analyzer."""

from __future__ import annotations

from pathlib import Path

from iphonedoctor.analyzers.jetsam import analyze
from iphonedoctor.crashes import parse_all_reports


def test_analyze_empty() -> None:
    result = analyze([])
    assert result.total_events == 0
    assert result.top_memory_hogs == []


def test_analyze_jetsam_reports(tmp_crash_dir: Path) -> None:
    ips_files = list(tmp_crash_dir.glob("*.ips"))
    reports = parse_all_reports(ips_files)

    result = analyze(reports)
    assert result.total_events == 1  # One Jetsam event in fixtures

    # SpringBoard should be top memory hog
    names = [name for name, _ in result.top_memory_hogs]
    assert "SpringBoard" in names

    # AI process should be detected
    assert result.apple_intel_memory_mb > 0


def test_analyze_top_memory_sorted(tmp_crash_dir: Path) -> None:
    ips_files = list(tmp_crash_dir.glob("*.ips"))
    reports = parse_all_reports(ips_files)

    result = analyze(reports)
    if len(result.top_memory_hogs) >= 2:
        mbs = [mb for _, mb in result.top_memory_hogs]
        assert mbs == sorted(mbs, reverse=True)
