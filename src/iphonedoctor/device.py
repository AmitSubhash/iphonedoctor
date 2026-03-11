"""iPhone device detection, info, battery, and storage via libimobiledevice."""

from __future__ import annotations

import subprocess

from .constants import MODEL_MAP
from .models import BatteryInfo, DeviceInfo, StorageInfo


class DeviceError(Exception):
    """Raised when device communication fails."""


def _run_cmd(cmd: list[str], timeout: int = 30) -> str:
    """Run a libimobiledevice command and return stdout.

    Parameters
    ----------
    cmd : list[str]
        Command and arguments.
    timeout : int
        Timeout in seconds.

    Returns
    -------
    str
        Command stdout.

    Raises
    ------
    DeviceError
        If the command fails or the device is not accessible.
    """
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise DeviceError(f"Command not found: {cmd[0]}")
    except subprocess.TimeoutExpired:
        raise DeviceError(f"Command timed out after {timeout}s: {' '.join(cmd)}")

    stderr = result.stderr.strip().lower()
    if "no device found" in stderr or "no device connected" in stderr:
        raise DeviceError(
            "No iPhone detected. Make sure your iPhone is:\n"
            "  1. Connected via USB cable\n"
            "  2. Unlocked\n"
            "  3. Trusted (tap 'Trust This Computer' on the phone)"
        )
    if "please accept" in stderr or "trust" in stderr:
        raise DeviceError(
            "iPhone is not trusted. Please:\n"
            "  1. Unlock your iPhone\n"
            "  2. Tap 'Trust This Computer' on the popup\n"
            "  3. Re-run iphonedoctor"
        )
    if result.returncode != 0 and not result.stdout.strip():
        raise DeviceError(f"Command failed: {' '.join(cmd)}\n{result.stderr}")

    return result.stdout.strip()


def _parse_kv(output: str) -> dict[str, str]:
    """Parse key: value output from ideviceinfo into a dict."""
    data: dict[str, str] = {}
    for line in output.splitlines():
        if ": " in line:
            key, _, value = line.partition(": ")
            data[key.strip()] = value.strip()
    return data


def detect_device() -> DeviceInfo:
    """Detect the connected iPhone and return device info.

    Returns
    -------
    DeviceInfo
        Populated device information.
    """
    output = _run_cmd(["ideviceinfo"])
    info = _parse_kv(output)

    model_id = info.get("ProductType", "Unknown")
    return DeviceInfo(
        name=info.get("DeviceName", "Unknown"),
        model_id=model_id,
        model_name=MODEL_MAP.get(model_id, model_id),
        ios_version=info.get("ProductVersion", "Unknown"),
        build_number=info.get("BuildVersion", "Unknown"),
        udid=info.get("UniqueDeviceID", "Unknown"),
    )


def get_battery_info() -> BatteryInfo:
    """Read battery health from the connected iPhone.

    Returns
    -------
    BatteryInfo
        Battery status and health metrics.
    """
    output = _run_cmd(["ideviceinfo", "-q", "com.apple.mobile.battery"])
    info = _parse_kv(output)

    current = int(info.get("BatteryCurrentCapacity", "0"))
    is_charging = info.get("BatteryIsCharging", "false").lower() == "true"

    # Get detailed battery diagnostics for cycle count and design capacity
    diag_output = _run_cmd(["idevicediagnostics", "diagnostics", "All"])
    cycle_count = 0
    design_capacity = 0

    for line in diag_output.splitlines():
        stripped = line.strip()
        if "<key>CycleCount</key>" in stripped:
            next_idx = diag_output.index(stripped) + len(stripped)
            remaining = diag_output[next_idx:]
            for next_line in remaining.splitlines():
                if "<integer>" in next_line:
                    val = next_line.strip().replace("<integer>", "").replace("</integer>", "")
                    cycle_count = int(val)
                    break
        if "<key>DesignCapacity</key>" in stripped:
            next_idx = diag_output.index(stripped) + len(stripped)
            remaining = diag_output[next_idx:]
            for next_line in remaining.splitlines():
                if "<integer>" in next_line:
                    val = next_line.strip().replace("<integer>", "").replace("</integer>", "")
                    design_capacity = int(val)
                    break

    health = 100.0
    if design_capacity > 0:
        full_charge = int(info.get("FullChargeCapacity", str(design_capacity)))
        if full_charge > 0 and full_charge <= design_capacity:
            health = (full_charge / design_capacity) * 100.0

    return BatteryInfo(
        current_capacity=current,
        design_capacity=design_capacity,
        cycle_count=cycle_count,
        is_charging=is_charging,
        health_percent=round(health, 1),
    )


def get_storage_info() -> StorageInfo:
    """Read storage usage from the connected iPhone.

    Returns
    -------
    StorageInfo
        Storage capacity and usage.
    """
    output = _run_cmd(["ideviceinfo", "-q", "com.apple.disk_usage"])
    info = _parse_kv(output)

    total = int(info.get("TotalDataCapacity", "0"))
    available = int(info.get("TotalDataAvailable", "0"))

    total_gb = total / (1024**3)
    free_gb = available / (1024**3)
    used_gb = total_gb - free_gb
    percent_used = (used_gb / total_gb * 100) if total_gb > 0 else 0

    return StorageInfo(
        total_gb=round(total_gb, 1),
        used_gb=round(used_gb, 1),
        free_gb=round(free_gb, 1),
        percent_used=round(percent_used, 1),
    )
