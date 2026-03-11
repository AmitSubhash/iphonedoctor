"""Shared test fixtures for iphonedoctor."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from iphonedoctor.models import (
    BatteryInfo,
    DeviceInfo,
    StorageInfo,
)


@pytest.fixture
def device_info() -> DeviceInfo:
    return DeviceInfo(
        name="TestPhone",
        model_id="iPhone17,1",
        model_name="iPhone 16 Pro",
        ios_version="26.2.1",
        build_number="23C71",
        udid="00008140-TESTDEVICE001C",
    )


@pytest.fixture
def battery_info() -> BatteryInfo:
    return BatteryInfo(
        current_capacity=29,
        design_capacity=3544,
        cycle_count=260,
        is_charging=True,
        health_percent=100.0,
    )


@pytest.fixture
def storage_info() -> StorageInfo:
    return StorageInfo(
        total_gb=953.1,
        used_gb=264.2,
        free_gb=688.9,
        percent_used=27.7,
    )


@pytest.fixture
def sample_jetsam_header() -> str:
    header = {
        "bug_type": "298",
        "timestamp": "2026-03-10 09:37:33.00 -0400",
        "os_version": "iPhone OS 26.2.1 (23C71)",
        "name": "JetsamEvent",
    }
    body = {
        "build": "iPhone OS 26.2.1 (23C71)",
        "product": "iPhone17,1",
        "largestProcess": "SpringBoard",
        "memoryStatus": {
            "pageSize": 16384,
            "memoryPages": {"free": 8738},
        },
        "processes": [
            {"name": "SpringBoard", "rpages": 20766, "states": ["active", "frontmost"]},
            {
                "name": "TGOnDeviceInferenceProviderServi",
                "rpages": 19436,
                "states": ["active"],
            },
            {"name": "WhatsApp", "rpages": 11585, "states": ["daemon"]},
            {"name": "Outlook-iOS", "rpages": 9340, "states": ["suspended"]},
        ],
    }
    return json.dumps(header) + "\n" + json.dumps(body)


@pytest.fixture
def sample_watchdog_header() -> str:
    header = {
        "app_name": "WhatsApp",
        "timestamp": "2026-03-10 18:13:59.00 -0400",
        "bug_type": "309",
        "name": "WhatsApp",
    }
    body = {
        "exception": {"type": "EXC_CRASH", "signal": "SIGKILL"},
        "termination": {
            "namespace": "FRONTBOARD",
            "code": 2343432205,
            "reasons": [
                "code:0x8BADF00D Failed to terminate gracefully after 5.0s",
            ],
        },
    }
    return json.dumps(header) + "\n" + json.dumps(body)


@pytest.fixture
def sample_cpu_resource_text() -> str:
    header = {
        "app_name": "knowledgeconstructiond.cpu_resource",
        "timestamp": "2026-03-09 20:30:03.00 -0400",
        "name": "knowledgeconstructiond.cpu_resource",
        "bug_type": "202",
    }
    body_text = (
        "Date/Time:        2026-03-09 20:28:03.179 -0400\n"
        "Command:          knowledgeconstructiond\n"
        "Event:            cpu usage\n"
        "CPU:              90 seconds cpu time over 117 seconds (77% cpu average)\n"
    )
    return json.dumps(header) + "\n" + body_text


@pytest.fixture
def sample_crash_header() -> str:
    header = {
        "app_name": "MobileSafari",
        "timestamp": "2026-03-10 18:54:50.00 -0400",
        "bug_type": "308",
        "name": "MobileSafari",
    }
    body = {
        "exception": {
            "type": "EXC_GUARD",
            "subtype": "GUARD_TYPE_USER",
        },
        "termination": {"namespace": "WEBKIT", "code": 0},
        "bundleInfo": {"CFBundleIdentifier": "com.apple.mobilesafari"},
    }
    return json.dumps(header) + "\n" + json.dumps(body)


@pytest.fixture
def tmp_crash_dir(
    tmp_path: Path,
    sample_jetsam_header: str,
    sample_watchdog_header: str,
    sample_cpu_resource_text: str,
    sample_crash_header: str,
) -> Path:
    crash_dir = tmp_path / "crashes"
    crash_dir.mkdir()

    (crash_dir / "JetsamEvent-2026-03-10-093733.ips").write_text(sample_jetsam_header)
    (crash_dir / "WhatsApp-2026-03-10-181359.ips").write_text(sample_watchdog_header)
    (crash_dir / "knowledgeconstructiond.cpu_resource-2026-03-09-203003.ips").write_text(
        sample_cpu_resource_text
    )
    (crash_dir / "ExcUserFault_MobileSafari-2026-03-10-185450.ips").write_text(
        sample_crash_header
    )

    # Add some SiriSearchFeedback reports
    for i in range(25):
        siri_header = {
            "bug_type": "313",
            "timestamp": f"2026-03-10 {10 + i % 12}:{i:02d}:00.00 -0400",
            "name": "SiriSearchFeedback",
        }
        siri_body = {"session_start": 1772547539}
        (crash_dir / f"SiriSearchFeedback-2026-03-10-{10+i%12}{i:02d}00.ips").write_text(
            json.dumps(siri_header) + "\n" + json.dumps(siri_body)
        )

    return crash_dir
