"""CPU resource violation analysis."""

from __future__ import annotations

import re
from collections import Counter

from ..constants import APPLE_INTELLIGENCE_PROCESSES
from ..models import CpuAnalysis, CpuViolation, CrashReport


def analyze(reports: list[CrashReport]) -> CpuAnalysis:
    """Analyze CPU resource violations.

    Parameters
    ----------
    reports : list[CrashReport]
        All parsed crash reports.

    Returns
    -------
    CpuAnalysis
        CPU violation findings.
    """
    cpu_reports = [r for r in reports if r.report_type == "cpu_resource"]

    if not cpu_reports:
        return CpuAnalysis()

    violations: list[CpuViolation] = []
    process_counts: Counter[str] = Counter()
    ai_violations: list[CpuViolation] = []

    for report in cpu_reports:
        cpu_pct = None
        duration = None

        if report.exception_subtype:
            pct_match = re.search(r"(\d+)%", report.exception_subtype)
            dur_match = re.search(r"(\d+)s", report.exception_subtype)
            if pct_match:
                cpu_pct = float(pct_match.group(1))
            if dur_match:
                duration = float(dur_match.group(1))

        violation = CpuViolation(
            process=report.process,
            cpu_percent=cpu_pct,
            duration_seconds=duration,
            timestamp=report.timestamp,
        )
        violations.append(violation)
        process_counts[report.process] += 1

        if report.process in APPLE_INTELLIGENCE_PROCESSES:
            ai_violations.append(violation)

    top_offenders = process_counts.most_common(10)

    return CpuAnalysis(
        total_violations=len(violations),
        top_offenders=top_offenders,
        apple_intel_violations=ai_violations,
    )
