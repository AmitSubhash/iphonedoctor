"""CLI entry point for iphonedoctor."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import click
from rich.console import Console

from . import __version__
from .analyzers import run_all
from .crashes import cleanup_crash_dir, parse_all_reports, pull_crash_reports
from .dependencies import DependencyError, ensure_dependencies
from .device import DeviceError, detect_device, get_battery_info, get_storage_info
from .recommendations import generate
from .report import render, render_json

console = Console()


@click.command()
@click.option("--no-install", is_flag=True, help="Skip auto-install of dependencies")
@click.option("--keep-crashes", is_flag=True, help="Keep pulled crash data after analysis")
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
@click.option("--verbose", "-v", is_flag=True, help="Show debug output")
@click.version_option(version=__version__, prog_name="iphonedoctor")
def main(
    no_install: bool,
    keep_crashes: bool,
    output_json: bool,
    verbose: bool,
) -> None:
    """Diagnose iPhone performance issues via USB.

    Connects to your iPhone, pulls crash reports, analyzes them for
    battery drain, memory pressure, CPU violations, and UI freezes,
    then provides actionable fix recommendations.
    """
    if not output_json:
        console.print()
        console.print(
            f"[bold blue]iPhone Doctor[/bold blue] v{__version__}",
            highlight=False,
        )
        console.print()

    # 1. Check dependencies
    try:
        ensure_dependencies(auto_install=not no_install)
    except DependencyError as e:
        console.print(f"[red]{e}[/red]")
        sys.exit(1)

    # 2. Detect device
    try:
        with console.status("[bold]Detecting iPhone..."):
            device = detect_device()
        if not output_json:
            console.print(f"  Found: [green]{device.model_name}[/green] ({device.name})")
    except DeviceError as e:
        console.print(f"[red]{e}[/red]")
        sys.exit(1)

    # 3. Read device info
    try:
        with console.status("[bold]Reading device info..."):
            battery = get_battery_info()
            storage = get_storage_info()
    except DeviceError as e:
        console.print(f"[yellow]Warning: Could not read device info: {e}[/yellow]")
        # Use defaults so we can still analyze crash reports
        from .models import BatteryInfo, StorageInfo

        battery = BatteryInfo(0, 0, 0, False, 100.0)
        storage = StorageInfo(0, 0, 0, 0)

    # 4. Pull crash reports
    crash_dir = Path(tempfile.mkdtemp(prefix="iphonedoctor_"))
    try:
        with console.status("[bold]Pulling crash reports from iPhone..."):
            ips_files = pull_crash_reports(crash_dir)
            if not output_json:
                console.print(f"  Pulled [green]{len(ips_files)}[/green] crash reports")

        if not ips_files:
            if not output_json:
                console.print("[green]No crash reports found. Your iPhone looks healthy![/green]")
            cleanup_crash_dir(crash_dir, confirm=False)
            return

        # 5. Parse crash reports
        with console.status(f"[bold]Parsing {len(ips_files)} reports..."):
            reports = parse_all_reports(ips_files)
        if not output_json:
            console.print(f"  Parsed [green]{len(reports)}[/green] reports successfully")

        # 6. Analyze
        with console.status("[bold]Analyzing patterns..."):
            analysis = run_all(reports)

        # 7. Generate recommendations
        recommendations = generate(device, battery, storage, analysis)

        # 8. Render report
        if output_json:
            render_json(device, battery, storage, analysis, recommendations)
        else:
            render(device, battery, storage, analysis, recommendations)

    except KeyboardInterrupt:
        console.print("\n[yellow]Aborted.[/yellow]")
        sys.exit(130)
    finally:
        # 9. Cleanup
        if not keep_crashes:
            if output_json:
                cleanup_crash_dir(crash_dir, confirm=False)
            else:
                cleanup_crash_dir(crash_dir)
        elif not output_json:
            console.print(f"[dim]Crash data saved at: {crash_dir}[/dim]")


if __name__ == "__main__":
    main()
