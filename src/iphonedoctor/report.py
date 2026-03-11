"""Rich terminal report rendering."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from enum import Enum

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .constants import APPLE_INTELLIGENCE_PROCESSES
from .models import (
    AnalysisResult,
    BatteryInfo,
    DeviceInfo,
    Recommendation,
    Severity,
    StorageInfo,
)

console = Console()

SEVERITY_COLORS = {
    Severity.CRITICAL: "red",
    Severity.HIGH: "dark_orange",
    Severity.MEDIUM: "yellow",
    Severity.LOW: "blue",
    Severity.INFO: "dim",
}

SEVERITY_ICONS = {
    Severity.CRITICAL: "[!!!]",
    Severity.HIGH: "[!!]",
    Severity.MEDIUM: "[!]",
    Severity.LOW: "[i]",
    Severity.INFO: "[-]",
}


def _health_color(pct: float) -> str:
    if pct >= 90:
        return "green"
    if pct >= 80:
        return "yellow"
    return "red"


def _render_device(device: DeviceInfo) -> Panel:
    """Render device info panel."""
    lines = [
        f"[bold]{device.name}[/bold]",
        f"{device.model_name} ({device.model_id})",
        f"iOS {device.ios_version} ({device.build_number})",
        f"[dim]UDID: ...{device.udid[-8:]}[/dim]",
    ]
    return Panel("\n".join(lines), title="Device", border_style="blue")


def _render_battery(battery: BatteryInfo) -> Panel:
    """Render battery health panel."""
    health_color = _health_color(battery.health_percent)
    charge_status = "Charging" if battery.is_charging else "Not charging"

    lines = [
        f"Charge:     {battery.current_capacity}% ({charge_status})",
        f"Health:     [{health_color}]{battery.health_percent}%[/{health_color}]",
        f"Cycles:     {battery.cycle_count}",
        f"Design:     {battery.design_capacity} mAh",
    ]
    return Panel("\n".join(lines), title="Battery", border_style="green")


def _render_storage(storage: StorageInfo) -> Panel:
    """Render storage usage panel."""
    bar_width = 30
    filled = int(bar_width * storage.percent_used / 100)
    bar_color = "green" if storage.percent_used < 80 else "yellow" if storage.percent_used < 90 else "red"  # noqa: E501
    bar = f"[{bar_color}]{'#' * filled}[/{bar_color}]{'.' * (bar_width - filled)}"

    lines = [
        f"[{bar}] {storage.percent_used}%",
        f"Used: {storage.used_gb} GB / {storage.total_gb} GB ({storage.free_gb} GB free)",
    ]
    return Panel("\n".join(lines), title="Storage", border_style="cyan")


def _render_analysis_summary(analysis: AnalysisResult) -> Panel:
    """Render analysis summary with key metrics."""
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Metric", style="bold")
    table.add_column("Value", justify="right")

    total_color = "red" if analysis.total_reports_parsed > 50 else "yellow" if analysis.total_reports_parsed > 20 else "green"  # noqa: E501
    table.add_row("Total Reports", f"[{total_color}]{analysis.total_reports_parsed}[/{total_color}]")  # noqa: E501

    jetsam_color = "red" if analysis.jetsam.total_events > 10 else "yellow" if analysis.jetsam.total_events > 3 else "green"  # noqa: E501
    table.add_row("Jetsam Kills", f"[{jetsam_color}]{analysis.jetsam.total_events}[/{jetsam_color}]")  # noqa: E501

    cpu_color = "red" if analysis.cpu.total_violations > 10 else "yellow" if analysis.cpu.total_violations > 3 else "green"  # noqa: E501
    table.add_row("CPU Violations", f"[{cpu_color}]{analysis.cpu.total_violations}[/{cpu_color}]")

    wd_color = "red" if analysis.watchdog.total_timeouts > 5 else "yellow" if analysis.watchdog.total_timeouts > 0 else "green"  # noqa: E501
    table.add_row("Watchdog Timeouts", f"[{wd_color}]{analysis.watchdog.total_timeouts}[/{wd_color}]")  # noqa: E501

    ai_color = "magenta" if analysis.apple_intel.is_significant_drain else "green"
    table.add_row("AI Events", f"[{ai_color}]{analysis.apple_intel.total_events}[/{ai_color}]")

    return Panel(table, title="Analysis Summary", border_style="white")


def _render_top_crashers(analysis: AnalysisResult) -> Panel:
    """Render top crashing apps table."""
    table = Table(show_header=True, header_style="bold")
    table.add_column("App/Process", min_width=30)
    table.add_column("Crashes", justify="right")

    for name, count in analysis.frequency.top_crashing_apps[:12]:
        style = "magenta" if name in APPLE_INTELLIGENCE_PROCESSES else ""
        table.add_row(name, str(count), style=style)

    return Panel(table, title="Top Crashing Processes", border_style="white")


def _render_memory_hogs(analysis: AnalysisResult) -> Panel | None:
    """Render top memory consumers from Jetsam events."""
    if not analysis.jetsam.top_memory_hogs:
        return None

    table = Table(show_header=True, header_style="bold")
    table.add_column("Process", min_width=30)
    table.add_column("Peak MB", justify="right")

    for name, mb in analysis.jetsam.top_memory_hogs[:10]:
        style = "magenta" if name in APPLE_INTELLIGENCE_PROCESSES else ""
        table.add_row(name, f"{mb:.1f}", style=style)

    return Panel(table, title="Top Memory Consumers (at Jetsam kills)", border_style="white")


def _render_ai_drain(analysis: AnalysisResult) -> Panel | None:
    """Render Apple Intelligence drain panel."""
    if not analysis.apple_intel.is_significant_drain:
        return None

    lines = [
        "[bold magenta]Apple Intelligence is a significant resource drain![/bold magenta]",
        "",
        f"Total AI-related events:  {analysis.apple_intel.total_events}",
        f"CPU violations:           {analysis.apple_intel.cpu_violations}",
        f"Crash reports:            {analysis.apple_intel.crash_count}",
        f"Peak memory usage:        {analysis.apple_intel.jetsam_memory_mb:.0f} MB",
        "",
        "[bold]Affected processes:[/bold]",
    ]
    for proc, count in analysis.apple_intel.processes_seen.items():
        lines.append(f"  {proc}: {count} events")

    return Panel("\n".join(lines), title="Apple Intelligence Drain", border_style="magenta")


def _render_recommendations(recs: list[Recommendation]) -> None:
    """Render recommendation panels."""
    if not recs:
        console.print(Panel("[green]No issues found![/green]", title="Recommendations"))
        return

    for i, rec in enumerate(recs, 1):
        color = SEVERITY_COLORS[rec.severity]
        icon = SEVERITY_ICONS[rec.severity]

        lines = [f"[{color}]{rec.description}[/{color}]", ""]
        for j, step in enumerate(rec.steps, 1):
            lines.append(f"  {j}. {step}")

        title = f"{icon} #{i}: {rec.title} [{rec.severity.value.upper()}]"
        console.print(Panel("\n".join(lines), title=title, border_style=color))


def render(
    device: DeviceInfo,
    battery: BatteryInfo,
    storage: StorageInfo,
    analysis: AnalysisResult,
    recommendations: list[Recommendation],
) -> None:
    """Render the full diagnostic report to the terminal.

    Parameters
    ----------
    device : DeviceInfo
        Device metadata.
    battery : BatteryInfo
        Battery stats.
    storage : StorageInfo
        Storage stats.
    analysis : AnalysisResult
        Combined analysis.
    recommendations : list[Recommendation]
        Prioritized fix recommendations.
    """
    console.print()
    console.rule("[bold blue]iPhone Doctor -- Diagnostic Report[/bold blue]")
    console.print()

    console.print(_render_device(device))
    console.print(_render_battery(battery))
    console.print(_render_storage(storage))
    console.print()

    console.print(_render_analysis_summary(analysis))

    ai_panel = _render_ai_drain(analysis)
    if ai_panel:
        console.print(ai_panel)

    console.print(_render_top_crashers(analysis))

    mem_panel = _render_memory_hogs(analysis)
    if mem_panel:
        console.print(mem_panel)

    console.print()
    console.rule("[bold]Recommendations[/bold]")
    console.print()
    _render_recommendations(recommendations)

    console.print()
    console.print(
        f"[dim]Analysis completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
        f"{analysis.total_reports_parsed} reports analyzed | "
        f"[magenta]magenta[/magenta] = Apple Intelligence process[/dim]"
    )
    console.print()


def render_json(
    device: DeviceInfo,
    battery: BatteryInfo,
    storage: StorageInfo,
    analysis: AnalysisResult,
    recommendations: list[Recommendation],
) -> None:
    """Render the diagnostic report as JSON.

    Parameters
    ----------
    device : DeviceInfo
        Device metadata.
    battery : BatteryInfo
        Battery stats.
    storage : StorageInfo
        Storage stats.
    analysis : AnalysisResult
        Combined analysis.
    recommendations : list[Recommendation]
        Prioritized fix recommendations.
    """

    def _serialize(obj: object) -> object:
        if isinstance(obj, Enum):
            return obj.value
        if isinstance(obj, datetime):
            return obj.isoformat()
        if hasattr(obj, "__fspath__"):
            return str(obj)
        raise TypeError(f"Not serializable: {type(obj)}")

    output = {
        "device": asdict(device),
        "battery": asdict(battery),
        "storage": asdict(storage),
        "analysis": {
            "total_reports": analysis.total_reports_parsed,
            "jetsam": asdict(analysis.jetsam),
            "cpu": asdict(analysis.cpu),
            "watchdog": asdict(analysis.watchdog),
            "frequency": asdict(analysis.frequency),
            "apple_intelligence": asdict(analysis.apple_intel),
        },
        "recommendations": [asdict(r) for r in recommendations],
        "timestamp": datetime.now().isoformat(),
    }
    console.print_json(json.dumps(output, default=_serialize))
