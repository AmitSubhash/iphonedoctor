"""Jetsam memory kill analysis."""

from __future__ import annotations

from ..constants import APPLE_INTELLIGENCE_PROCESSES
from ..models import CrashReport, JetsamAnalysis


def analyze(reports: list[CrashReport]) -> JetsamAnalysis:
    """Analyze Jetsam memory kill events.

    Parameters
    ----------
    reports : list[CrashReport]
        All parsed crash reports.

    Returns
    -------
    JetsamAnalysis
        Jetsam-specific findings.
    """
    jetsam_reports = [r for r in reports if r.report_type == "jetsam"]

    if not jetsam_reports:
        return JetsamAnalysis()

    total_events = len(jetsam_reports)
    ai_memory_total = 0.0
    memory_by_process: dict[str, float] = {}

    for report in jetsam_reports:
        body = report.raw_header
        if not body or "processes" not in body:
            continue

        page_size = body.get("memoryStatus", {}).get("pageSize", 16384)
        processes = body.get("processes", [])

        for proc in processes:
            name = proc.get("name", "unknown")
            rpages = proc.get("rpages", 0)
            mb = (rpages * page_size) / (1024 * 1024)

            if name in memory_by_process:
                memory_by_process[name] = max(memory_by_process[name], mb)
            else:
                memory_by_process[name] = mb

            if name in APPLE_INTELLIGENCE_PROCESSES:
                ai_memory_total += mb

    # Top 15 memory consumers
    sorted_procs = sorted(memory_by_process.items(), key=lambda x: x[1], reverse=True)
    top_memory = sorted_procs[:15]

    return JetsamAnalysis(
        total_events=total_events,
        top_memory_hogs=top_memory,
        apple_intel_memory_mb=round(ai_memory_total, 1),
    )
