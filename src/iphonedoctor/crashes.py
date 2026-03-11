"""Crash report pulling, parsing, and classification."""

from __future__ import annotations

import json
import logging
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.prompt import Confirm

from .constants import WATCHDOG_CODE
from .models import CrashReport

logger = logging.getLogger(__name__)
console = Console()


def pull_crash_reports(dest_dir: Path) -> list[Path]:
    """Pull crash reports from the connected iPhone.

    Parameters
    ----------
    dest_dir : Path
        Local directory to store crash reports.

    Returns
    -------
    list[Path]
        List of .ips file paths pulled from the device.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)

    try:
        result = subprocess.run(
            ["idevicecrashreport", "-e", str(dest_dir)],
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode != 0 and "ERROR" in result.stderr:
            logger.warning("idevicecrashreport error: %s", result.stderr)
    except subprocess.TimeoutExpired:
        logger.warning("Crash report pull timed out after 300s")

    # Collect all .ips files recursively
    ips_files: list[Path] = []
    for pattern in ("**/*.ips", "**/*.ips.synced", "**/*.ips.ca.synced"):
        ips_files.extend(dest_dir.glob(pattern))

    return sorted(set(ips_files))


def _parse_timestamp(raw: str) -> datetime | None:
    """Parse a timestamp string from crash report headers."""
    for fmt in (
        "%Y-%m-%d %H:%M:%S.%f %z",
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S.00 %z",
        "%Y-%m-%d %H:%M:%S",
    ):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


def classify_report_type(header: dict, body: dict | None) -> str:
    """Classify a crash report by its type.

    Parameters
    ----------
    header : dict
        The first-line JSON header of the .ips file.
    body : dict or None
        The parsed body JSON, if available.

    Returns
    -------
    str
        One of: 'jetsam', 'crash', 'cpu_resource', 'watchdog', 'spin', 'unknown'.
    """
    bug_type = header.get("bug_type", "")
    app_name = header.get("app_name", "").lower()

    if bug_type == "298" or (body and "largestProcess" in body):
        return "jetsam"

    if ".cpu_resource" in app_name or "cpu_resource" in header.get("name", "").lower():
        return "cpu_resource"

    if body:
        termination = body.get("termination", {})
        reasons = termination.get("reasons", [])
        reason_str = " ".join(str(r) for r in reasons).lower()
        if WATCHDOG_CODE in reason_str:
            return "watchdog"

        term_code = str(termination.get("code", "")).lower()
        if WATCHDOG_CODE in term_code:
            return "watchdog"

    if body and "exception" in body:
        return "crash"

    if "spindump" in app_name:
        return "spin"

    return "unknown"


def parse_ips_file(path: Path) -> CrashReport | None:
    """Parse a single .ips crash report file.

    Parameters
    ----------
    path : Path
        Path to the .ips file.

    Returns
    -------
    CrashReport or None
        Parsed report, or None if unparseable.
    """
    try:
        text = path.read_text(errors="replace")
    except OSError:
        logger.warning("Cannot read: %s", path)
        return None

    if not text.strip():
        return None

    lines = text.strip().split("\n")

    # Parse the first-line JSON header
    header: dict = {}
    body: dict | None = None
    try:
        header = json.loads(lines[0])
    except (json.JSONDecodeError, IndexError):
        # Some files have no header line -- try parsing as full JSON
        try:
            body = json.loads(text)
            header = body
        except json.JSONDecodeError:
            logger.debug("Unparseable file: %s", path)
            return None

    # Parse the body (everything after the header line)
    if body is None and len(lines) > 1:
        body_text = "\n".join(lines[1:])
        try:
            body = json.loads(body_text)
        except json.JSONDecodeError:
            body = None

    # Extract fields
    process = header.get("app_name", header.get("name", path.stem))
    # Clean process name: remove timestamp suffix and .cpu_resource suffix
    process = re.sub(r"-\d{4}-\d{2}-\d{2}-\d+.*$", "", process)
    process = re.sub(r"\.cpu_resource$", "", process)

    bundle_id = None
    if body and "bundleInfo" in body:
        bundle_id = body["bundleInfo"].get("CFBundleIdentifier")

    timestamp = _parse_timestamp(header.get("timestamp", ""))
    report_type = classify_report_type(header, body)

    exception_type = None
    exception_subtype = None
    termination_namespace = None
    termination_reason = None

    if body:
        exc = body.get("exception", {})
        exception_type = exc.get("type")
        exception_subtype = exc.get("subtype")

        term = body.get("termination", {})
        termination_namespace = term.get("namespace")
        reasons = term.get("reasons", [])
        if reasons:
            termination_reason = " ".join(str(r) for r in reasons)
        elif "reason" in term:
            termination_reason = str(term["reason"])

    # For cpu_resource reports, parse from the text body
    if report_type == "cpu_resource" and body is None:
        cpu_match = re.search(r"CPU:\s+(\d+)\s+seconds.*?(\d+)%", text)
        if cpu_match:
            exception_type = "EXC_RESOURCE"
            exception_subtype = f"CPU {cpu_match.group(2)}% over {cpu_match.group(1)}s"

    return CrashReport(
        path=path,
        process=process,
        bundle_id=bundle_id,
        timestamp=timestamp,
        exception_type=exception_type,
        exception_subtype=exception_subtype,
        termination_namespace=termination_namespace,
        termination_reason=termination_reason,
        report_type=report_type,
        raw_header=body,
    )


def parse_all_reports(paths: list[Path], max_workers: int = 8) -> list[CrashReport]:
    """Parse multiple .ips files in parallel.

    Parameters
    ----------
    paths : list[Path]
        List of .ips file paths.
    max_workers : int
        Thread pool size.

    Returns
    -------
    list[CrashReport]
        Successfully parsed reports, sorted by timestamp (newest first).
    """
    reports: list[CrashReport] = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(parse_ips_file, p): p for p in paths}
        for future in as_completed(futures):
            result = future.result()
            if result is not None:
                reports.append(result)

    # Sort by timestamp, newest first (None timestamps go last)
    reports.sort(key=lambda r: r.timestamp or datetime.min, reverse=True)
    return reports


def cleanup_crash_dir(dest_dir: Path, confirm: bool = True) -> None:
    """Remove the pulled crash report directory.

    Parameters
    ----------
    dest_dir : Path
        Directory to remove.
    confirm : bool
        If True, prompt user for confirmation.
    """
    if not dest_dir.exists():
        return

    if confirm and not Confirm.ask(
        f"Delete crash data at {dest_dir}?", default=True
    ):
        console.print(f"[dim]Crash data kept at: {dest_dir}[/dim]")
        return

    shutil.rmtree(dest_dir)
    console.print("[green]Crash data cleaned up.[/green]")
