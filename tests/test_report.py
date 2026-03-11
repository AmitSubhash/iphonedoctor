"""Tests for report rendering."""

from __future__ import annotations

from pathlib import Path

from iphonedoctor.analyzers import run_all
from iphonedoctor.crashes import parse_all_reports
from iphonedoctor.models import (
    AnalysisResult,
    AppleIntelAnalysis,
    BatteryInfo,
    CpuAnalysis,
    DeviceInfo,
    FrequencyAnalysis,
    JetsamAnalysis,
    Recommendation,
    Severity,
    StorageInfo,
    WatchdogAnalysis,
)
from iphonedoctor.report import render, render_json


def test_render_no_crash(
    device_info: DeviceInfo,
    battery_info: BatteryInfo,
    storage_info: StorageInfo,
) -> None:
    analysis = AnalysisResult(
        jetsam=JetsamAnalysis(),
        cpu=CpuAnalysis(),
        watchdog=WatchdogAnalysis(),
        frequency=FrequencyAnalysis(),
        apple_intel=AppleIntelAnalysis(),
    )
    # Should not raise
    render(device_info, battery_info, storage_info, analysis, [])


def test_render_with_data(
    device_info: DeviceInfo,
    battery_info: BatteryInfo,
    storage_info: StorageInfo,
    tmp_crash_dir: Path,
) -> None:
    ips_files = list(tmp_crash_dir.glob("*.ips"))
    reports = parse_all_reports(ips_files)
    analysis = run_all(reports)
    recs = [
        Recommendation(
            title="Test Rec",
            severity=Severity.HIGH,
            description="A test recommendation",
            steps=["Step 1", "Step 2"],
        )
    ]
    # Should not raise
    render(device_info, battery_info, storage_info, analysis, recs)


def test_render_json(
    device_info: DeviceInfo,
    battery_info: BatteryInfo,
    storage_info: StorageInfo,
) -> None:
    analysis = AnalysisResult(
        jetsam=JetsamAnalysis(),
        cpu=CpuAnalysis(),
        watchdog=WatchdogAnalysis(),
        frequency=FrequencyAnalysis(),
        apple_intel=AppleIntelAnalysis(),
    )
    # Should not raise
    render_json(device_info, battery_info, storage_info, analysis, [])
