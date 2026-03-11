"""Tests for recommendation engine."""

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
    Severity,
    StorageInfo,
    WatchdogAnalysis,
)
from iphonedoctor.recommendations import generate


def test_healthy_phone_no_recommendations(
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
        total_reports_parsed=0,
    )
    recs = generate(device_info, battery_info, storage_info, analysis)
    assert len(recs) == 0


def test_bad_battery_recommendation(
    device_info: DeviceInfo,
    storage_info: StorageInfo,
) -> None:
    battery = BatteryInfo(
        current_capacity=45,
        design_capacity=3544,
        cycle_count=600,
        is_charging=False,
        health_percent=75.0,
    )
    analysis = AnalysisResult(
        jetsam=JetsamAnalysis(),
        cpu=CpuAnalysis(),
        watchdog=WatchdogAnalysis(),
        frequency=FrequencyAnalysis(),
        apple_intel=AppleIntelAnalysis(),
    )
    recs = generate(device_info, battery, storage_info, analysis)
    assert any(r.severity == Severity.CRITICAL for r in recs)
    assert any("Battery" in r.title for r in recs)


def test_ai_drain_recommendation(
    device_info: DeviceInfo,
    battery_info: BatteryInfo,
    storage_info: StorageInfo,
) -> None:
    analysis = AnalysisResult(
        jetsam=JetsamAnalysis(),
        cpu=CpuAnalysis(),
        watchdog=WatchdogAnalysis(),
        frequency=FrequencyAnalysis(),
        apple_intel=AppleIntelAnalysis(
            total_events=20,
            is_significant_drain=True,
            processes_seen={"knowledgeconstructiond": 5, "SiriSearchFeedback": 15},
            cpu_violations=5,
            jetsam_memory_mb=300,
        ),
    )
    recs = generate(device_info, battery_info, storage_info, analysis)
    assert any("Apple Intelligence" in r.title for r in recs)


def test_severity_ordering(
    device_info: DeviceInfo,
    storage_info: StorageInfo,
) -> None:
    battery = BatteryInfo(0, 3544, 600, False, 75.0)
    analysis = AnalysisResult(
        jetsam=JetsamAnalysis(total_events=60),
        cpu=CpuAnalysis(),
        watchdog=WatchdogAnalysis(total_timeouts=10, by_process={"App": 10}),
        frequency=FrequencyAnalysis(),
        apple_intel=AppleIntelAnalysis(
            is_significant_drain=True,
            processes_seen={"foo": 1},
            total_events=20,
            cpu_violations=5,
            jetsam_memory_mb=300,
        ),
    )
    recs = generate(device_info, battery, storage_info, analysis)
    assert len(recs) >= 3
    # First should be critical
    assert recs[0].severity == Severity.CRITICAL


def test_full_integration(
    device_info: DeviceInfo,
    battery_info: BatteryInfo,
    storage_info: StorageInfo,
    tmp_crash_dir: Path,
) -> None:
    ips_files = list(tmp_crash_dir.glob("*.ips"))
    reports = parse_all_reports(ips_files)
    analysis = run_all(reports)
    recs = generate(device_info, battery_info, storage_info, analysis)

    # Should detect AI drain from SiriSearchFeedback + knowledgeconstructiond
    assert any("Apple Intelligence" in r.title for r in recs)
