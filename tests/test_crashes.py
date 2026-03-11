"""Tests for crash report parsing and classification."""

from __future__ import annotations

from pathlib import Path

from iphonedoctor.crashes import classify_report_type, parse_all_reports, parse_ips_file


def test_parse_jetsam_report(tmp_crash_dir: Path) -> None:
    ips = tmp_crash_dir / "JetsamEvent-2026-03-10-093733.ips"
    report = parse_ips_file(ips)

    assert report is not None
    assert report.report_type == "jetsam"
    assert report.timestamp is not None


def test_parse_watchdog_report(tmp_crash_dir: Path) -> None:
    ips = tmp_crash_dir / "WhatsApp-2026-03-10-181359.ips"
    report = parse_ips_file(ips)

    assert report is not None
    assert report.report_type == "watchdog"
    assert "WhatsApp" in report.process


def test_parse_cpu_resource_report(tmp_crash_dir: Path) -> None:
    ips = tmp_crash_dir / "knowledgeconstructiond.cpu_resource-2026-03-09-203003.ips"
    report = parse_ips_file(ips)

    assert report is not None
    assert report.report_type == "cpu_resource"
    assert "knowledgeconstructiond" in report.process


def test_parse_crash_report(tmp_crash_dir: Path) -> None:
    ips = tmp_crash_dir / "ExcUserFault_MobileSafari-2026-03-10-185450.ips"
    report = parse_ips_file(ips)

    assert report is not None
    assert report.report_type == "crash"
    assert report.exception_type == "EXC_GUARD"
    assert report.bundle_id == "com.apple.mobilesafari"


def test_parse_empty_file(tmp_path: Path) -> None:
    empty = tmp_path / "empty.ips"
    empty.write_text("")
    assert parse_ips_file(empty) is None


def test_parse_invalid_json(tmp_path: Path) -> None:
    bad = tmp_path / "bad.ips"
    bad.write_text("not valid json at all")
    assert parse_ips_file(bad) is None


def test_parse_all_reports(tmp_crash_dir: Path) -> None:
    ips_files = list(tmp_crash_dir.glob("*.ips"))
    reports = parse_all_reports(ips_files)

    assert len(reports) > 0
    # Should have parsed all valid files
    assert len(reports) == len(ips_files)


def test_classify_jetsam() -> None:
    header = {"bug_type": "298"}
    assert classify_report_type(header, None) == "jetsam"


def test_classify_jetsam_by_body() -> None:
    header = {"bug_type": "999"}
    body = {"largestProcess": "SpringBoard"}
    assert classify_report_type(header, body) == "jetsam"


def test_classify_cpu_resource() -> None:
    header = {"app_name": "foo.cpu_resource", "name": ""}
    assert classify_report_type(header, None) == "cpu_resource"


def test_classify_watchdog() -> None:
    header = {"app_name": "test", "name": ""}
    body = {"termination": {"reasons": ["code:0x8BADF00D blah"]}}
    assert classify_report_type(header, body) == "watchdog"


def test_classify_crash() -> None:
    header = {"app_name": "test", "name": ""}
    body = {"exception": {"type": "EXC_BAD_ACCESS"}}
    assert classify_report_type(header, body) == "crash"


def test_classify_unknown() -> None:
    header = {"app_name": "test", "name": ""}
    body = {}
    assert classify_report_type(header, body) == "unknown"
