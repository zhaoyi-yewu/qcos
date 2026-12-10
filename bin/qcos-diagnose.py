#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ----------------------------------------------------------------------
# Copyright© 2024-2026 China Mobile (SuZhou) Software Technology Co.,Ltd.
#
# qcos is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions
# of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#         http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS,
#     WITHOUT WARRANTIES OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
# ----------------------------------------------------------------------

"""Run read-only QCOS host checks and report potential problems."""

import argparse
import asyncio
import http.client
import json
import os
import platform
import re
import shutil
import socket
import ssl
import subprocess
import sys
import time
import tomllib
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit, urlunsplit

DEFAULT_CONFIG_FILE = Path("/etc/qcos/qcos.toml")
DEFAULT_CONFIG_DIR = Path("/etc/qcos/conf.d")
DEFAULT_LOG_DIR = Path("/var/log/qcos")
DEFAULT_COMMAND_TIMEOUT = 10
DEFAULT_NETWORK_TIMEOUT = 3
DEFAULT_LOG_HOURS = 24
DEFAULT_LOG_TAIL_BYTES = 2 * 1024 * 1024
DEFAULT_DISK_WARNING = 85
DEFAULT_DISK_CRITICAL = 95
ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")
ERROR_PATTERN = re.compile(
    r"\b(?:ERROR|CRITICAL|FATAL)\b|Traceback \(most recent call last\)"
)
DEBUG_PATTERN = re.compile(r"\b(?:DEBUG|TRACE|NOTSET)\b")
OOM_PATTERN = re.compile(
    r"out of memory|oom[- ]killed|cannot allocate memory", re.IGNORECASE
)
DISK_FULL_PATTERN = re.compile(
    r"no space left on device|disk full", re.IGNORECASE
)
QCOS_PROCESS_PATTERN = re.compile(r"qcos-api(?:\.py)?|wy_qcos\.server")
SENSITIVE_KEY_PATTERN = re.compile(
    r"token|password|passwd|secret|api[_-]?key|credential", re.IGNORECASE
)
WILDCARD_LISTEN_ADDRESSES = {"0.0.0.0", "::", "*"}
MIN_SECRET_LENGTH = 8
SEVERITY_LABELS = {
    "OK": "OK",
    "INFO": "Info",
    "WARNING": "Warning",
    "CRITICAL": "Critical",
}


@dataclass(frozen=True)
class Finding:
    """One safe-to-display diagnostic result."""

    severity: str
    category: str
    message: str
    suggestion: str = ""


async def execute_command(command, timeout):
    """Capture a fixed command and terminate it if it exceeds timeout."""
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(
            process.communicate(), timeout=timeout
        )
    except TimeoutError:
        process.kill()
        await process.communicate()
        return subprocess.CompletedProcess(
            command, -1, "", f"command timed out after {timeout} seconds"
        )
    return subprocess.CompletedProcess(
        command,
        process.returncode,
        stdout.decode("utf-8", errors="replace"),
        stderr.decode("utf-8", errors="replace"),
    )


class Diagnostics:
    """Run commands and collect findings without changing the host."""

    def __init__(self, command_timeout):
        self.command_timeout = command_timeout
        self.findings = []

    def add(self, severity, category, message, suggestion=""):
        """Add a finding."""
        self.findings.append(Finding(severity, category, message, suggestion))

    def command(self, arguments):
        """Run a fixed argument vector with a timeout."""
        executable = shutil.which(arguments[0])
        if executable is None:
            return None
        command = [executable, *arguments[1:]]
        try:
            return asyncio.run(execute_command(command, self.command_timeout))
        except OSError as exc:
            return subprocess.CompletedProcess(command, -1, "", str(exc))


def config_value(config, section, key, default=None):
    """Read a setting directly from the selected QCOS config file."""
    return config.get(section, {}).get(key, default)


def iter_config_fields(config, prefix=""):
    """Yield scalar TOML fields as (path, key, value) tuples."""
    for key, value in config.items():
        key = str(key)
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            yield from iter_config_fields(value, path)
        elif isinstance(value, list):
            for index, item in enumerate(value):
                item_path = f"{path}[{index}]"
                if isinstance(item, dict):
                    yield from iter_config_fields(item, item_path)
                else:
                    yield item_path, key, item
        else:
            yield path, key, value


def as_bool(value):
    """Convert common configuration values to boolean."""
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    return bool(value)


def expand_environment(value):
    """Expand braced environment variables without logging their values."""
    missing = []

    def replace(match):
        name, default = match.groups()
        environment_value = os.environ.get(name)
        if environment_value is not None:
            return environment_value
        if default is not None:
            return default
        missing.append(name)
        return ""

    expanded = ENV_PATTERN.sub(replace, str(value))
    return expanded, sorted(set(missing))


def one_line(value, limit=240):
    """Make command errors safe and compact for terminal output."""
    text = re.sub(r"\s+", " ", str(value)).strip()
    text = re.sub(r"(://[^:/\s]+:)[^@\s/]+(@)", r"\1***\2", text)
    text = re.sub(
        r"(?i)(password|passwd|token|secret|api[_-]?key)"
        r"(\s*[=:]\s*)\S+",
        r"\1\2***",
        text,
    )
    if len(text) > limit:
        return text[: limit - 3] + "..."
    return text


def load_config(diagnostics, config_file):
    """Load the main QCOS configuration."""
    if not config_file.is_file():
        diagnostics.add(
            "CRITICAL",
            "Configuration",
            f"Main configuration file does not exist: {config_file}",
            "Specify the actual file with --config-file or restore the "
            "missing file.",
        )
        return {}
    try:
        with config_file.open("rb") as stream:
            config = tomllib.load(stream)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        diagnostics.add(
            "CRITICAL",
            "Configuration",
            f"Failed to read main configuration file: {one_line(exc)}",
            "Check file permissions and TOML syntax.",
        )
        return {}
    diagnostics.add(
        "OK",
        "Configuration",
        f"Main configuration file parsed successfully: {config_file}",
    )
    return config


def check_config(diagnostics, config, config_dir):
    """Check debug switches, devices, security files, and port settings."""
    if not config:
        return
    debug_switches = [
        ("QCOS API", as_bool(config_value(config, "DEFAULT", "DEBUG", False))),
        (
            "QCOS Transpiler",
            as_bool(config_value(config, "TRANSPILER", "DEBUG", False)),
        ),
    ]
    prefect_level = str(
        config_value(config, "PREFECT", "PREFECT_LOGGING_LEVEL", "INFO")
    ).upper()
    if prefect_level in {"DEBUG", "TRACE", "NOTSET"}:
        debug_switches.append(("Prefect", True))
    for component, enabled in debug_switches:
        if enabled:
            diagnostics.add(
                "WARNING",
                "Configuration",
                f"{component} has DEBUG or lower logging enabled.",
                "Disable DEBUG/TRACE in production and check the "
                "corresponding logs for continuous growth.",
            )

    origins = config_value(config, "API_SERVER", "CORS_ALLOWED_ORIGINS", [])
    if isinstance(origins, list) and "*" in origins:
        diagnostics.add(
            "WARNING",
            "Configuration",
            "CORS allows any origin (*).",
            "Restrict CORS_ALLOWED_ORIGINS to the actual WebUI addresses "
            "in production.",
        )

    ports = []
    for section, key, default in [
        ("API_SERVER", "API_SERVER_LISTEN_PORT", 18400),
        ("METRICS_SERVER", "METRICS_SERVER_LISTEN_PORT", 19400),
    ]:
        try:
            port = int(config_value(config, section, key, default))
            if not 1 <= port <= 65535:
                raise ValueError("port outside valid range")
            ports.append((key, port))
        except (TypeError, ValueError):
            diagnostics.add(
                "CRITICAL",
                "Configuration",
                f"{key} is not a valid TCP port.",
                "Set the port to an integer between 1 and 65535.",
            )
    if len(ports) == 2 and ports[0][1] == ports[1][1]:
        diagnostics.add(
            "CRITICAL",
            "Configuration",
            "API and Metrics are configured with the same listen port.",
            "Assign different ports to the two services.",
        )

    auth_mode = str(config_value(config, "DEFAULT", "AUTH_MODE", "no"))
    if auth_mode.lower() != "no":
        for key in [
            "ACCESS_CONTROL_MODEL_FILE",
            "ACCESS_CONTROL_POLICY_FILE",
        ]:
            path = Path(config_value(config, "USERS", key, ""))
            if not path.is_file():
                diagnostics.add(
                    "CRITICAL",
                    "Configuration",
                    f"Access control file does not exist: {path}",
                    f"Restore the file referenced by {key} and check "
                    "service read permissions.",
                )

    if as_bool(config_value(config, "SSL", "USE_SSL", False)):
        for key in ["CERT_FILE", "KEY_FILE"]:
            path = Path(config_value(config, "SSL", key, ""))
            if not path.is_file():
                diagnostics.add(
                    "CRITICAL",
                    "Configuration",
                    f"SSL file does not exist: {path}",
                    f"Check the {key} configuration, mounts, and file "
                    "permissions.",
                )

    devices = config_value(config, "DEVICES", "DEVICE_LIST", [])
    if not isinstance(devices, list) or not devices:
        diagnostics.add(
            "CRITICAL",
            "Configuration",
            "DEVICE_LIST is empty or is not a list.",
            "Configure at least one enabled device with a corresponding "
            "TOML file.",
        )
        devices = []
    duplicates = sorted({name for name in devices if devices.count(name) > 1})
    if duplicates:
        diagnostics.add(
            "WARNING",
            "Configuration",
            "Duplicate device entries: " + ", ".join(duplicates),
            "Remove duplicate device names from DEVICE_LIST.",
        )
    if not config_dir.is_dir():
        diagnostics.add(
            "WARNING",
            "Configuration",
            f"Device configuration directory does not exist: {config_dir}",
            "Specify the actual directory with --config-dir or check "
            "configuration mounts.",
        )
        return
    for name in devices:
        device_file = config_dir / f"{name}.toml"
        if not device_file.is_file():
            diagnostics.add(
                "CRITICAL",
                "Configuration",
                f"Device {name} has no configuration file.",
                f"Check whether {device_file} exists or remove the device "
                "from DEVICE_LIST.",
            )
    try:
        device_files = list(config_dir.rglob("*.toml"))
    except OSError as exc:
        diagnostics.add(
            "WARNING",
            "Configuration",
            f"Failed to read device configuration directory: {one_line(exc)}",
            "Check directory permissions.",
        )
        return
    invalid_files = []
    for device_file in device_files:
        try:
            with device_file.open("rb") as stream:
                tomllib.load(stream)
        except (OSError, tomllib.TOMLDecodeError):
            invalid_files.append(str(device_file.relative_to(config_dir)))
    if invalid_files:
        diagnostics.add(
            "CRITICAL",
            "Configuration",
            "Failed to parse device TOML files: " + ", ".join(invalid_files),
            "Fix TOML syntax and file read permissions.",
        )
    else:
        diagnostics.add(
            "OK",
            "Configuration",
            f"{len(device_files)} device TOML files parsed successfully.",
        )


def secret_strength_problems(value):
    """Return password-strength problems without exposing the value."""
    problems = []
    if len(value) < MIN_SECRET_LENGTH:
        problems.append(f"fewer than {MIN_SECRET_LENGTH} characters")
    character_classes = [
        any(char.islower() for char in value),
        any(char.isupper() for char in value),
        any(char.isdigit() for char in value),
        any(not char.isalnum() and not char.isspace() for char in value),
    ]
    if sum(character_classes) < 3:
        problems.append("fewer than 3 character classes")
    return problems


def check_sensitive_value(diagnostics, location, value):
    """Check one sensitive string and return its storage classification."""
    if not value.strip():
        return "empty"
    if value.startswith("++"):
        return "encrypted"
    if ENV_PATTERN.fullmatch(value):
        return "environment"
    diagnostics.add(
        "WARNING",
        "Security",
        f"{location} contains an unencrypted sensitive value.",
        "Encrypt the value with QCOS encryption tooling so that the "
        "stored value starts with '++'.",
    )
    problems = secret_strength_problems(value)
    if problems:
        diagnostics.add(
            "WARNING",
            "Security",
            f"{location} has a weak plaintext sensitive value: "
            + "; ".join(problems)
            + ".",
            f"Use at least {MIN_SECRET_LENGTH} characters and at least 3 "
            "of these classes: uppercase, lowercase, digits, and symbols; "
            "then encrypt the value.",
        )
    return "plaintext"


def check_sensitive_fields(diagnostics, config, config_file, config_dir):
    """Check sensitive fields in the main and device TOML files."""
    configurations = []
    if config:
        configurations.append((config_file, config))
    if config_dir.is_dir():
        try:
            paths = sorted(config_dir.rglob("*.toml"))
        except OSError as exc:
            diagnostics.add(
                "WARNING",
                "Security",
                f"Sensitive field scan cannot read {config_dir}: "
                f"{one_line(exc)}",
                "Check directory permissions and rerun the scan.",
            )
            paths = []
        for path in paths:
            if path == config_file:
                continue
            try:
                with path.open("rb") as stream:
                    device_config = tomllib.load(stream)
            except (OSError, tomllib.TOMLDecodeError) as exc:
                diagnostics.add(
                    "WARNING",
                    "Security",
                    f"Sensitive field scan failed for {path}: {one_line(exc)}",
                    "Fix TOML syntax and file permissions before rerunning "
                    "the security scan.",
                )
                continue
            configurations.append((path, device_config))

    counts = {"empty": 0, "encrypted": 0, "environment": 0, "plaintext": 0}
    for path, file_config in configurations:
        for field_path, key, value in iter_config_fields(file_config):
            if not SENSITIVE_KEY_PATTERN.search(key):
                continue
            if not isinstance(value, str):
                continue
            location = f"{path}: {field_path}"
            classification = check_sensitive_value(
                diagnostics, location, value
            )
            counts[classification] += 1
    checked = counts["encrypted"] + counts["environment"] + counts["plaintext"]
    if not checked:
        if configurations:
            diagnostics.add(
                "INFO",
                "Security",
                "No non-empty sensitive string fields found in "
                f"{len(configurations)} configuration files.",
            )
        return
    if not counts["plaintext"]:
        diagnostics.add(
            "OK",
            "Security",
            f"Checked {checked} non-empty sensitive fields: "
            f"{counts['encrypted']} encrypted and "
            f"{counts['environment']} environment references; no plaintext "
            "values found.",
        )
    else:
        diagnostics.add(
            "INFO",
            "Security",
            f"Checked {checked} non-empty sensitive fields and found "
            f"{counts['plaintext']} plaintext values; sensitive values were "
            "not displayed.",
        )


def check_cpu_and_memory(diagnostics):
    """Check sustained load and currently available memory."""
    if hasattr(os, "getloadavg"):
        try:
            load_1, load_5, load_15 = os.getloadavg()
            cpu_count = os.cpu_count() or 1
            load_ratio = load_5 / cpu_count
            severity = "OK"
            if load_ratio >= 2:
                severity = "CRITICAL"
            elif load_ratio >= 1:
                severity = "WARNING"
            diagnostics.add(
                severity,
                "Resources",
                f"CPU cores: {cpu_count}; 1/5/15-minute load averages: "
                f"{load_1:.2f}/{load_5:.2f}/{load_15:.2f}.",
                "Use mpstat, top, and ps output in the support bundle to "
                "identify high-load processes."
                if severity != "OK"
                else "",
            )
        except OSError as exc:
            diagnostics.add(
                "INFO",
                "Resources",
                f"Unable to read system load: {one_line(exc)}",
            )

    meminfo_path = Path("/proc/meminfo")
    try:
        values = {}
        for line in meminfo_path.read_text(encoding="utf-8").splitlines():
            key, value = line.split(":", 1)
            values[key] = int(value.strip().split()[0])
        total = values["MemTotal"]
        available = values["MemAvailable"]
        used_percent = (total - available) * 100 / total
        severity = "OK"
        if used_percent >= 95:
            severity = "CRITICAL"
        elif used_percent >= 90:
            severity = "WARNING"
        diagnostics.add(
            severity,
            "Resources",
            f"Memory usage is approximately {used_percent:.1f}% "
            "(based on MemAvailable).",
            "Check the highest-memory processes and OOM logs; avoid "
            "clearing application caches directly."
            if severity != "OK"
            else "",
        )
    except (OSError, KeyError, ValueError, ZeroDivisionError):
        diagnostics.add(
            "INFO",
            "Resources",
            "Unable to calculate memory usage from /proc/meminfo.",
        )


def parse_df_percent(output):
    """Parse POSIX df output as (mount point, usage percent) pairs."""
    results = []
    for line in output.splitlines()[1:]:
        fields = line.split(None, 5)
        if len(fields) != 6 or not fields[4].endswith("%"):
            continue
        try:
            percent = int(fields[4].rstrip("%"))
        except ValueError:
            continue
        if percent >= 0:
            results.append((fields[5], percent))
    return results


def check_disks(diagnostics, warning, critical):
    """Check filesystem space and inode usage."""
    for name, arguments in [
        ("disk space", ["df", "-P", "-k"]),
        ("inode", ["df", "-P", "-i"]),
    ]:
        result = diagnostics.command(arguments)
        if result is None:
            diagnostics.add(
                "INFO", "Disk", f"df not found; skipping {name} check."
            )
            continue
        if result.returncode != 0:
            diagnostics.add(
                "WARNING",
                "Disk",
                f"{name} check failed: {one_line(result.stderr)}",
                "Check the df command and mount point status.",
            )
            continue
        filesystems = parse_df_percent(result.stdout)
        if not filesystems:
            diagnostics.add("INFO", "Disk", f"No {name} data parsed.")
            continue
        unhealthy = 0
        for mount, percent in filesystems:
            severity = None
            if percent >= critical:
                severity = "CRITICAL"
            elif percent >= warning:
                severity = "WARNING"
            if severity:
                unhealthy += 1
                diagnostics.add(
                    severity,
                    "Disk",
                    f"{mount} {name} usage is {percent}%.",
                    "Before removing files or expanding capacity, confirm "
                    "QCOS data, log, and backup retention policies.",
                )
        if not unhealthy:
            diagnostics.add(
                "OK",
                "Disk",
                f"{len(filesystems)} mount points have {name} usage below "
                f"{warning}%.",
            )


def parse_listen_endpoint(endpoint):
    """Split a numeric ss/netstat local endpoint into host and port."""
    host, separator, port = endpoint.strip().rpartition(":")
    if not separator or not port.isdigit():
        return None
    host = host.strip()
    if host.startswith("[") and host.endswith("]"):
        host = host[1:-1]
    host = host.split("%", 1)[0]
    port_number = int(port)
    if not 1 <= port_number <= 65535:
        return None
    return host, port_number


def parse_listening_sockets(output, local_column):
    """Parse listening TCP/UDP endpoints from ss or netstat output."""
    listeners = set()
    protocols = {"tcp", "tcp6", "udp", "udp6"}
    for line in output.splitlines():
        fields = line.split()
        if len(fields) <= local_column or fields[0].lower() not in protocols:
            continue
        endpoint = parse_listen_endpoint(fields[local_column])
        if endpoint is None:
            continue
        host, port = endpoint
        listeners.add((fields[0].lower(), host, port))
    return sorted(listeners)


def configured_listen_ports(config):
    """Collect valid ports from main-config keys containing _PORT."""
    ports = {}
    for path, key, value in iter_config_fields(config):
        if "_PORT" not in key.upper() or isinstance(value, bool):
            continue
        try:
            port = int(value)
        except (TypeError, ValueError):
            continue
        if 1 <= port <= 65535:
            ports.setdefault(port, []).append(path)
    return ports


def check_listening_ports(diagnostics, config):
    """Check only configured _PORT values for wildcard listen addresses."""
    port_fields = configured_listen_ports(config)
    if not port_fields:
        diagnostics.add(
            "INFO",
            "Network",
            "No valid *_PORT settings found; skipping listen address check.",
        )
        return
    commands = [
        ("ss", ["ss", "-lntu"], 4),
        ("netstat", ["netstat", "-lntu"], 3),
    ]
    errors = []
    for name, arguments, local_column in commands:
        result = diagnostics.command(arguments)
        if result is None:
            continue
        if result.returncode != 0:
            error = one_line(result.stderr) or "unknown command error"
            errors.append(f"{name}: {error}")
            continue
        listeners = parse_listening_sockets(result.stdout, local_column)
        matched_listeners = [
            item for item in listeners if item[2] in port_fields
        ]
        if not matched_listeners:
            diagnostics.add(
                "INFO",
                "Network",
                f"None of the {len(port_fields)} configured *_PORT ports "
                f"are listening according to {name}.",
            )
            return
        wildcard_listeners = [
            item
            for item in matched_listeners
            if item[1] in WILDCARD_LISTEN_ADDRESSES
        ]
        for protocol, address, port in wildcard_listeners:
            fields = ", ".join(port_fields[port])
            diagnostics.add(
                "WARNING",
                "Network",
                f"{protocol} port {port} ({fields}) listens on wildcard "
                f"address {address}.",
                "Bind the service to a required interface, or use a "
                "firewall or security group to restrict untrusted access.",
            )
        if not wildcard_listeners:
            diagnostics.add(
                "OK",
                "Network",
                f"Checked {len(matched_listeners)} listening sockets for "
                f"{len(port_fields)} configured *_PORT ports; none use "
                "wildcard addresses.",
            )
        return
    if errors:
        diagnostics.add(
            "WARNING",
            "Network",
            "Listening port check failed: " + "; ".join(errors),
            "Check ss/netstat availability and current user permissions.",
        )
    else:
        diagnostics.add(
            "INFO",
            "Network",
            "Neither ss nor netstat is available; skipping listening "
            "port check.",
        )


def check_processes(diagnostics):
    """Report zombie and uninterruptible processes."""
    result = diagnostics.command(["ps", "-eo", "pid=,ppid=,stat=,comm=,args="])
    if result is None:
        diagnostics.add(
            "INFO", "Processes", "ps not found; skipping process state check."
        )
        return False
    if result.returncode != 0:
        diagnostics.add(
            "WARNING",
            "Processes",
            f"ps execution failed: {one_line(result.stderr)}",
        )
        return False
    zombies = []
    blocked = []
    qcos_processes = 0
    for line in result.stdout.splitlines():
        fields = line.split(None, 4)
        if len(fields) < 4:
            continue
        state = fields[2]
        if state.startswith("Z"):
            zombies.append(fields[0])
        if state.startswith("D"):
            blocked.append(fields[0])
        if QCOS_PROCESS_PATTERN.search(line):
            qcos_processes += 1
    if zombies:
        diagnostics.add(
            "WARNING",
            "Processes",
            f"Found {len(zombies)} zombie processes; PIDs: "
            + ", ".join(zombies[:10]),
            "Check whether parent processes reap their children based on "
            "the PPIDs.",
        )
    if blocked:
        diagnostics.add(
            "WARNING",
            "Processes",
            f"Found {len(blocked)} processes in uninterruptible sleep; PIDs: "
            + ", ".join(blocked[:10]),
            "Use dmesg, NFS/block device, and disk status to investigate "
            "I/O blocking.",
        )
    if not zombies and not blocked:
        diagnostics.add(
            "OK", "Processes", "No zombie or D-state processes found."
        )
    return qcos_processes > 0


def check_containers(diagnostics):
    """Check existing QCOS-related containers when Docker is available."""
    result = diagnostics.command(
        ["docker", "ps", "-a", "--format", "{{.Names}}|{{.State}}"]
    )
    if result is None:
        diagnostics.add(
            "INFO",
            "Services",
            "docker not found; continuing with non-container checks.",
        )
        return False
    if result.returncode != 0:
        diagnostics.add(
            "WARNING",
            "Services",
            f"Unable to read Docker status: {one_line(result.stderr)}",
            "Check the Docker service and current user permissions; "
            "container findings can be ignored for bare-metal deployments.",
        )
        return False
    expected = {"qcos", "qcos-dev", "postgres", "prefect-server", "redis"}
    running_qcos = False
    unhealthy = []
    found = []
    for line in result.stdout.splitlines():
        name, separator, state = line.partition("|")
        if not separator or name not in expected:
            continue
        found.append(name)
        if state != "running":
            unhealthy.append(f"{name}={state or 'unknown'}")
        if name in {"qcos", "qcos-dev"} and state == "running":
            running_qcos = True
    if unhealthy:
        diagnostics.add(
            "CRITICAL",
            "Services",
            "Related containers are not running: " + ", ".join(unhealthy),
            "Use docker ps -a and docker logs <container> to check exit "
            "causes.",
        )
    elif found:
        diagnostics.add(
            "OK",
            "Services",
            "All detected QCOS-related containers are running.",
        )
    else:
        diagnostics.add(
            "INFO", "Services", "No QCOS-related Docker containers found."
        )
    return running_qcos


def check_failed_services(diagnostics):
    """Report failed systemd units without requiring systemd."""
    result = diagnostics.command(
        ["systemctl", "--failed", "--no-legend", "--no-pager"]
    )
    if result is None or result.returncode != 0:
        return
    units = [line.split()[0] for line in result.stdout.splitlines() if line]
    if units:
        diagnostics.add(
            "WARNING",
            "Services",
            f"systemd has {len(units)} failed units: " + ", ".join(units[:10]),
            "Check them with systemctl status <unit> and journalctl -u "
            "<unit>.",
        )
    else:
        diagnostics.add("OK", "Services", "No failed systemd units found.")


def sqlite_path(url):
    """Extract a local path from a SQLite URL."""
    path = unquote(urlsplit(url).path)
    if os.name == "nt" and re.match(r"^/[A-Za-z]:", path):
        path = path.lstrip("/")
    return Path(path)


def check_sqlite(diagnostics, name, url):
    """Check SQLite file and directory accessibility."""
    path = sqlite_path(url)
    if not path.is_file():
        diagnostics.add(
            "CRITICAL",
            "Database",
            f"{name} SQLite file does not exist: {path}",
            "Verify the database path, directory mounts, and "
            "initialization process.",
        )
        return
    if not os.access(path, os.R_OK | os.W_OK):
        diagnostics.add(
            "CRITICAL",
            "Database",
            f"{name} SQLite file is not readable and writable: {path}",
            "Check the service user, file ownership, and read-only mounts.",
        )
    elif not os.access(path.parent, os.W_OK):
        diagnostics.add(
            "CRITICAL",
            "Database",
            f"{name} SQLite parent directory is not writable: {path.parent}",
            "WAL and journaling require directory write permission; check "
            "ownership and mount options.",
        )
    else:
        diagnostics.add(
            "OK",
            "Database",
            f"{name} SQLite file and directory are readable and writable.",
        )


def check_tcp_url(
    diagnostics, name, url, default_port, timeout, category="Database"
):
    """Expand a URL and test only its TCP endpoint."""
    expanded, missing = expand_environment(url)
    if missing:
        diagnostics.add(
            "CRITICAL",
            category,
            f"{name} connection configuration is missing environment "
            "variables: " + ", ".join(missing),
            "Set the variables in the service environment and restart the "
            "service; do not enter passwords in plaintext on the command "
            "line.",
        )
        return
    try:
        parsed = urlsplit(expanded)
        host = parsed.hostname
        port = parsed.port or default_port
        if not host:
            raise ValueError("missing host")
    except ValueError as exc:
        diagnostics.add(
            "CRITICAL",
            category,
            f"{name} connection URL is invalid: {one_line(exc)}",
            "Check the hostname and port in the connection URL; do not "
            "modify or expose credentials.",
        )
        return
    try:
        with socket.create_connection((host, port), timeout=timeout):
            pass
    except OSError as exc:
        diagnostics.add(
            "CRITICAL",
            category,
            f"{name} TCP connection failed ({host}:{port}): {one_line(exc)}",
            "Check service processes, listen addresses, firewall, DNS, and "
            "container networking.",
        )
        return
    diagnostics.add(
        "OK",
        category,
        f"{name} TCP endpoint is reachable ({host}:{port}). "
        "This does not guarantee successful authentication or queries.",
    )


def check_databases(diagnostics, config, timeout, skip_network=False):
    """Check QCOS and Prefect database files or network endpoints."""
    specs = [
        (
            "QCOS",
            config_value(
                config, "DATABASE", "QCOS_DATABASE_CONNECTION_URL", ""
            ),
        ),
        (
            "Prefect",
            config_value(
                config, "PREFECT", "PREFECT_SERVER_DATABASE_CONNECTION_URL", ""
            ),
        ),
    ]
    for name, url in specs:
        if not url:
            diagnostics.add(
                "CRITICAL",
                "Database",
                f"{name} database connection URL is empty.",
                "Set the database connection URL in the main configuration "
                "file.",
            )
            continue
        expanded, missing = expand_environment(url)
        if missing:
            diagnostics.add(
                "CRITICAL",
                "Database",
                f"{name} connection configuration is missing environment "
                "variables: " + ", ".join(missing),
                "Set environment variables for the configuration file "
                "placeholders; do not enter passwords in plaintext on the "
                "command line.",
            )
            continue
        scheme = urlsplit(expanded).scheme.lower()
        if scheme.startswith("sqlite"):
            check_sqlite(diagnostics, name, expanded)
        elif scheme.startswith("postgresql"):
            if skip_network:
                diagnostics.add(
                    "INFO",
                    "Database",
                    f"{name} PostgreSQL TCP check skipped by option.",
                )
            else:
                check_tcp_url(diagnostics, name, url, 5432, timeout)
        else:
            diagnostics.add(
                "CRITICAL",
                "Database",
                f"{name} uses unsupported database scheme {scheme}.",
                "QCOS supports only SQLite and PostgreSQL connection URLs.",
            )


def local_api_url(config):
    """Build the local QCOS API base URL from listen settings."""
    host = str(config_value(config, "API_SERVER", "API_SERVER_LISTEN_IP", ""))
    if host in {"", "0.0.0.0"}:
        host = "127.0.0.1"
    elif host == "::":
        host = "::1"
    port = int(
        config_value(config, "API_SERVER", "API_SERVER_LISTEN_PORT", 18400)
    )
    scheme = (
        "https"
        if as_bool(config_value(config, "SSL", "USE_SSL", False))
        else "http"
    )
    netloc = f"[{host}]:{port}" if ":" in host else f"{host}:{port}"
    return urlunsplit((scheme, netloc, "", "", ""))


def http_request(url, timeout, method="GET", payload=None):
    """Perform a small HTTP request and return status and body."""
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return None, "", "invalid HTTP URL"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    path = urlunsplit(("", "", parsed.path or "/", parsed.query, ""))
    headers = {"Accept": "application/json"}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    connection_class = (
        http.client.HTTPSConnection
        if parsed.scheme == "https"
        else http.client.HTTPConnection
    )
    connection = connection_class(parsed.hostname, port, timeout=timeout)
    try:
        connection.request(method, path, body=data, headers=headers)
        response = connection.getresponse()
        body = response.read(65536).decode("utf-8", errors="replace")
        return response.status, body, ""
    except (OSError, http.client.HTTPException, ssl.SSLError) as exc:
        return None, "", one_line(exc)
    finally:
        connection.close()


def check_http_services(diagnostics, config, timeout):
    """Check QCOS JSON-RPC ping and Prefect health endpoints."""
    try:
        api_url = local_api_url(config) + "/v1/system"
    except (TypeError, ValueError):
        diagnostics.add(
            "CRITICAL",
            "Services",
            "Unable to build the QCOS API URL from the configuration.",
            "Fix API_SERVER_LISTEN_IP and API_SERVER_LISTEN_PORT first.",
        )
        api_url = None
    if api_url:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "ping",
            "params": {"body": {"message": "qcos-diagnose"}},
        }
        status, body, error = http_request(
            api_url, timeout, method="POST", payload=payload
        )
        try:
            response = json.loads(body)
            pong = response.get("result", {}).get("message")
        except (json.JSONDecodeError, AttributeError):
            pong = None
        if status and 200 <= status < 300 and pong == "qcos-diagnose":
            diagnostics.add("OK", "Services", "QCOS API ping check passed.")
        else:
            detail = error or (
                f"HTTP {status}; response does not match the ping contract"
            )
            diagnostics.add(
                "CRITICAL",
                "Services",
                f"QCOS API is unavailable: {detail}",
                "Check the qcos container or qcos-api process, listen port, "
                "and qcos-api.log.",
            )

    prefect_url = config_value(config, "PREFECT", "PREFECT_API_URL", "")
    expanded, missing = expand_environment(prefect_url)
    if not prefect_url or missing:
        detail = (
            "URL is empty"
            if not prefect_url
            else "missing environment variables: " + ", ".join(missing)
        )
        diagnostics.add(
            "CRITICAL",
            "Services",
            f"Prefect API configuration is incomplete: {detail}",
            "Check PREFECT_API_URL and related environment variables.",
        )
        return
    parsed = urlsplit(expanded)
    health_path = parsed.path.rstrip("/") + "/health"
    health_url = urlunsplit(
        (parsed.scheme, parsed.netloc, health_path, "", "")
    )
    status, _, error = http_request(health_url, timeout)
    if status and 200 <= status < 300:
        diagnostics.add("OK", "Services", "Prefect API health check passed.")
    else:
        detail = error or f"HTTP {status}"
        diagnostics.add(
            "CRITICAL",
            "Services",
            f"Prefect API is unavailable: {detail}",
            "Check prefect-server, its database connection, and Prefect "
            "service logs.",
        )


def check_redis(diagnostics, config, timeout):
    """Check the configured Redis TCP endpoint."""
    url = config_value(config, "REDIS", "REDIS_URL", "")
    if not url:
        diagnostics.add(
            "CRITICAL",
            "Services",
            "REDIS_URL is empty.",
            "Configure the Redis connection URL and protect its credentials.",
        )
        return
    check_tcp_url(
        diagnostics, "Redis", url, 6379, timeout, category="Services"
    )


def read_tail(path, max_bytes):
    """Read at most max_bytes from the end of a text file."""
    with path.open("rb") as stream:
        stream.seek(0, os.SEEK_END)
        size = stream.tell()
        stream.seek(max(0, size - max_bytes), os.SEEK_SET)
        content = stream.read(max_bytes)
    if size > max_bytes:
        content = content.split(b"\n", 1)[-1]
    return content.decode("utf-8", errors="replace")


def check_logs(diagnostics, log_dir, hours):
    """Summarize recent errors and low-level logging without dumping logs."""
    if not log_dir.is_dir():
        diagnostics.add(
            "WARNING",
            "Logs",
            f"Log directory does not exist: {log_dir}",
            "Check /var/log/qcos mounts, LOG.API_LOG_FILE, and container "
            "logs.",
        )
        return
    cutoff = time.time() - hours * 3600
    candidates = []
    try:
        paths = list(log_dir.rglob("*"))
    except OSError as exc:
        diagnostics.add(
            "WARNING",
            "Logs",
            f"Failed to read log directory: {one_line(exc)}",
        )
        return
    for path in paths:
        try:
            if (
                path.is_symlink()
                or not path.is_file()
                or ".log" not in path.name
                or path.suffix in {".gz", ".zip"}
                or path.stat().st_mtime < cutoff
            ):
                continue
            candidates.append(path)
        except OSError:
            continue
    if not candidates:
        diagnostics.add(
            "INFO",
            "Logs",
            f"No uncompressed logs updated in the last {hours} hours to scan.",
        )
        return
    total_errors = 0
    for path in candidates:
        try:
            content = read_tail(path, DEFAULT_LOG_TAIL_BYTES)
        except OSError as exc:
            diagnostics.add(
                "WARNING",
                "Logs",
                f"Failed to read log {path.name}: {one_line(exc)}",
            )
            continue
        relative_path = path.relative_to(log_dir)
        error_count = len(ERROR_PATTERN.findall(content))
        total_errors += error_count
        debug_count = len(DEBUG_PATTERN.findall(content))
        if debug_count:
            component = (
                relative_path.parts[1]
                if len(relative_path.parts) > 2
                and relative_path.parts[0] == "devices"
                else relative_path.parts[0]
            )
            diagnostics.add(
                "WARNING",
                "Logs",
                f"Component {component} log {relative_path} contains "
                f"{debug_count} DEBUG/TRACE/NOTSET records.",
                "Identify components with low-level logging enabled and "
                "restore INFO; check log growth and sensitive information.",
            )
        if OOM_PATTERN.search(content):
            diagnostics.add(
                "CRITICAL",
                "Logs",
                f"{relative_path} contains OOM or memory allocation failures.",
                "Use dmesg, container OOMKilled status, and process memory "
                "to identify the root cause.",
            )
        if DISK_FULL_PATTERN.search(content):
            diagnostics.add(
                "CRITICAL",
                "Logs",
                f"{relative_path} contains disk-full errors.",
                "Check space and inodes on the corresponding mount point "
                "and restore log rotation.",
            )
        if error_count:
            diagnostics.add(
                "WARNING",
                "Logs",
                f"Tail sample of {relative_path} contains {error_count} "
                "error records.",
                "Correlate API, device, Prefect, and database logs by "
                "timestamp to identify the first root-cause error.",
            )
    if not total_errors:
        diagnostics.add(
            "OK",
            "Logs",
            f"Scanned {len(candidates)} recent logs; no error-level "
            "records found.",
        )


def build_parser():
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Run read-only checks of the QCOS host, configuration, "
            "services, databases, and recent logs."
        )
    )
    parser.add_argument(
        "-c",
        "--config-file",
        type=Path,
        default=DEFAULT_CONFIG_FILE,
        help=f"Main configuration file (default: {DEFAULT_CONFIG_FILE}).",
    )
    parser.add_argument(
        "--config-dir",
        type=Path,
        default=DEFAULT_CONFIG_DIR,
        help=(
            f"Device configuration directory (default: {DEFAULT_CONFIG_DIR})."
        ),
    )
    parser.add_argument(
        "--log-dir",
        type=Path,
        default=DEFAULT_LOG_DIR,
        help=f"QCOS log directory (default: {DEFAULT_LOG_DIR}).",
    )
    parser.add_argument(
        "--command-timeout",
        type=int,
        default=DEFAULT_COMMAND_TIMEOUT,
        metavar="SECONDS",
        help="Timeout for each system command in seconds (default: 10).",
    )
    parser.add_argument(
        "--network-timeout",
        type=int,
        default=DEFAULT_NETWORK_TIMEOUT,
        metavar="SECONDS",
        help="Timeout for each TCP/HTTP check in seconds (default: 3).",
    )
    parser.add_argument(
        "--log-hours",
        type=int,
        default=DEFAULT_LOG_HOURS,
        metavar="HOURS",
        help="Scan logs updated within this many hours (default: 24).",
    )
    parser.add_argument(
        "--disk-warning",
        type=int,
        default=DEFAULT_DISK_WARNING,
        metavar="PERCENT",
        help="Disk and inode warning threshold (default: 85).",
    )
    parser.add_argument(
        "--disk-critical",
        type=int,
        default=DEFAULT_DISK_CRITICAL,
        metavar="PERCENT",
        help="Disk and inode critical threshold (default: 95).",
    )
    parser.add_argument(
        "--skip-network",
        action="store_true",
        help="Skip TCP, QCOS API, and Prefect HTTP checks.",
    )
    parser.add_argument(
        "--skip-logs",
        action="store_true",
        help="Skip log scanning.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help=(
            "Optional JSON report path; excludes configuration values and "
            "raw log content."
        ),
    )
    return parser


def print_findings(findings):
    """Print findings and a severity summary."""
    print("\nQCOS On-Site Diagnostic Results")
    print("=" * 72)
    for finding in findings:
        label = SEVERITY_LABELS[finding.severity]
        print(f"[{label}][{finding.category}] {finding.message}")
        if finding.suggestion and finding.severity != "OK":
            print(f"  Suggestion: {finding.suggestion}")
    print("-" * 72)
    summary = {
        severity: sum(item.severity == severity for item in findings)
        for severity in SEVERITY_LABELS
    }
    print(
        "Summary: "
        + ", ".join(
            f"{SEVERITY_LABELS[key]} {value}" for key, value in summary.items()
        )
    )


def write_report(path, diagnostics, started_at):
    """Write a JSON report without configuration values or raw logs."""
    report = {
        "started_at": started_at,
        "finished_at": datetime.now().astimezone().isoformat(),
        "hostname": socket.gethostname(),
        "platform": platform.platform(),
        "findings": [asdict(item) for item in diagnostics.findings],
    }
    path = path.expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    path.chmod(0o600)
    print(f"JSON report: {path}")


def main(argv=None):
    """Run all selected checks and return a useful process exit code."""
    args = build_parser().parse_args(argv)
    if args.command_timeout <= 0 or args.network_timeout <= 0:
        print("Error: timeouts must be greater than 0.", file=sys.stderr)
        return 2
    if args.log_hours <= 0:
        print(
            "Error: log scan time range must be greater than 0.",
            file=sys.stderr,
        )
        return 2
    if not 0 < args.disk_warning < args.disk_critical <= 100:
        print(
            "Error: disk thresholds must satisfy "
            "0 < warning < critical <= 100.",
            file=sys.stderr,
        )
        return 2

    started_at = datetime.now().astimezone().isoformat()
    diagnostics = Diagnostics(args.command_timeout)
    print(
        "Starting read-only diagnostics; services will not be restarted, "
        "files will not be cleaned up, and databases will not be modified."
    )
    config_file = args.config_file.expanduser()
    config_dir = args.config_dir.expanduser()
    config = load_config(diagnostics, config_file)
    check_config(diagnostics, config, config_dir)
    check_sensitive_fields(diagnostics, config, config_file, config_dir)
    check_cpu_and_memory(diagnostics)
    check_disks(diagnostics, args.disk_warning, args.disk_critical)
    qcos_process = check_processes(diagnostics)
    qcos_container = check_containers(diagnostics)
    check_failed_services(diagnostics)
    if config:
        check_listening_ports(diagnostics, config)
        check_databases(
            diagnostics, config, args.network_timeout, args.skip_network
        )
    if config and not args.skip_network:
        check_redis(diagnostics, config, args.network_timeout)
        check_http_services(diagnostics, config, args.network_timeout)
    if not qcos_process and not qcos_container:
        diagnostics.add(
            "INFO",
            "Services",
            "QCOS API was not detected in local process or container "
            "lists; rely on the API ping result.",
        )
    if not args.skip_logs:
        check_logs(diagnostics, args.log_dir.expanduser(), args.log_hours)
    print_findings(diagnostics.findings)
    if args.output:
        try:
            write_report(args.output, diagnostics, started_at)
        except OSError as exc:
            print(
                f"Error: failed to write JSON report: {exc}", file=sys.stderr
            )
            return 2
    has_problem = any(
        item.severity in {"WARNING", "CRITICAL"}
        for item in diagnostics.findings
    )
    return 1 if has_problem else 0


if __name__ == "__main__":
    sys.exit(main())
