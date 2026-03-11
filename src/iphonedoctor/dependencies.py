"""Dependency checking and auto-installation."""

from __future__ import annotations

import shutil
import subprocess
import sys

from rich.console import Console
from rich.prompt import Confirm

console = Console()


class DependencyError(Exception):
    """Raised when a required dependency is missing and cannot be installed."""


def check_brew_installed() -> bool:
    """Check if Homebrew is installed."""
    return shutil.which("brew") is not None


def check_libimobiledevice_installed() -> bool:
    """Check if libimobiledevice CLI tools are available."""
    return shutil.which("ideviceinfo") is not None


def install_libimobiledevice() -> bool:
    """Install libimobiledevice via Homebrew.

    Returns
    -------
    bool
        True if installation succeeded.
    """
    console.print("[yellow]libimobiledevice is not installed.[/yellow]")

    if not Confirm.ask("Install libimobiledevice via Homebrew?", default=True):
        return False

    console.print("[dim]Running: brew install libimobiledevice ideviceinstaller[/dim]")
    try:
        result = subprocess.run(
            ["brew", "install", "libimobiledevice", "ideviceinstaller"],
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            console.print("[green]libimobiledevice installed successfully.[/green]")
            return True
        console.print(f"[red]Installation failed:[/red]\n{result.stderr}")
        return False
    except subprocess.TimeoutExpired:
        console.print("[red]Installation timed out after 5 minutes.[/red]")
        return False


def ensure_dependencies(auto_install: bool = True) -> None:
    """Verify all dependencies are available, optionally installing missing ones.

    Parameters
    ----------
    auto_install : bool
        If True, prompt to install missing dependencies.

    Raises
    ------
    DependencyError
        If dependencies are missing and cannot be installed.
    """
    if sys.platform != "darwin":
        raise DependencyError(
            "iphonedoctor requires macOS. "
            "On Linux, install libimobiledevice via your package manager."
        )

    if check_libimobiledevice_installed():
        return

    if not check_brew_installed():
        raise DependencyError(
            "Homebrew is required to install libimobiledevice.\n"
            "Install Homebrew: https://brew.sh"
        )

    if not auto_install:
        raise DependencyError(
            "libimobiledevice is not installed.\n"
            "Run: brew install libimobiledevice ideviceinstaller"
        )

    if not install_libimobiledevice():
        raise DependencyError(
            "Failed to install libimobiledevice.\n"
            "Try manually: brew install libimobiledevice ideviceinstaller"
        )
