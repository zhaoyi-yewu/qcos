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

"""Collect a QCOS host snapshot and create a compressed tar archive."""

import argparse
import asyncio
import json
import os
import platform
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit

DEFAULT_CONFIG_FILE = Path("/etc/qcos/qcos.toml")
DEFAULT_CONFIG_DIR = Path("/etc/qcos")
DEFAULT_LOG_DIR = Path("/var/log/qcos")
DEFAULT_COMMAND_TIMEOUT = 20
DEFAULT_DATABASE_TIMEOUT = 300
DEFAULT_LOG_FILE_SIZE_MB = 100
ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")
DATABASE_NAME_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
PATH_PATTERN = re.compile(r"^[A-Za-z0-9_./\\:~-]+$")


@dataclass(frozen=True)
class DatabaseSpec:
    """Database connection information loaded from QCOS configuration."""

    name: str
    url: str


async def execute_command(command, output, error_output, timeout, environment):
    """Execute a fixed argument vector and enforce a hard timeout."""
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=output,
        stderr=error_output,
        env=environment,
    )
    try:
        await asyncio.wait_for(process.wait(), timeout=timeout)
    except TimeoutError:
        process.kill()
        await process.wait()
        raise subprocess.TimeoutExpired(command, timeout) from None
    return subprocess.CompletedProcess(command, process.returncode)


class SnapshotCollector:
    """Collect files and command output without stopping at one failure."""

    def __init__(self, root: Path, command_timeout: int):
        self.root = root
        self.command_timeout = command_timeout
        self.items = []

    def record(self, category, name, status, detail=""):
        """Add one machine-readable collection result."""
        self.items.append(
            {
                "category": category,
                "name": name,
                "status": status,
                "detail": detail,
            }
        )

    def command(
        self,
        name,
        arguments,
        category="system",
        timeout=None,
        environment=None,
        output_name=None,
        stderr_name=None,
    ):
        """Run a trusted command and save its output."""
        output_path = self.root / category / (output_name or f"{name}.txt")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        executable = shutil.which(arguments[0])
        if executable is None:
            self.record(
                category, name, "skipped", f"command not found: {arguments[0]}"
            )
            return None

        command = [executable, *arguments[1:]]
        try:
            with ExitStack() as stack:
                output = stack.enter_context(
                    output_path.open("w", encoding="utf-8")
                )
                error_output = subprocess.STDOUT
                if stderr_name is not None:
                    error_path = output_path.parent / stderr_name
                    error_output = stack.enter_context(
                        error_path.open("w", encoding="utf-8")
                    )
                result = asyncio.run(
                    execute_command(
                        command,
                        output,
                        error_output,
                        timeout or self.command_timeout,
                        environment,
                    )
                )
        except subprocess.TimeoutExpired:
            output_path.write_text(
                f"Command timed out: {arguments[0]}\n", encoding="utf-8"
            )
            self.record(category, name, "error", "command timed out")
            return None
        except OSError as exc:
            self.record(category, name, "error", str(exc))
            return None

        status = "ok" if result.returncode == 0 else "error"
        self.record(category, name, status, f"exit code: {result.returncode}")
        return result

    def copy_file(self, source, destination, category, max_bytes=None):
        """Copy one regular file, optionally retaining only its tail."""
        source = Path(source)
        destination = self.root / category / destination
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            if source.is_symlink() or not source.is_file():
                self.record(category, source.name, "skipped", "not a file")
                return False
            size = source.stat().st_size
            if max_bytes is not None and size > max_bytes:
                with source.open("rb") as src:
                    src.seek(-max_bytes, os.SEEK_END)
                    content = src.read()
                with destination.open("wb") as dst:
                    dst.write(b"[Only the tail of the large file is kept]\n")
                    dst.write(content)
            else:
                shutil.copy2(source, destination)
            self.record(
                category, str(source), "ok", f"original size: {size} bytes"
            )
            return True
        except OSError as exc:
            self.record(category, str(source), "error", str(exc))
            return False

    def copy_tree(self, source, destination, category, max_bytes=None):
        """Recursively copy regular files without following symbolic links."""
        source = Path(source)
        if not source.is_dir():
            self.record(category, str(source), "error", "directory not found")
            return
        copied = 0
        try:
            paths = list(source.rglob("*"))
        except OSError as exc:
            self.record(category, str(source), "error", str(exc))
            return
        for path in paths:
            try:
                if path.is_symlink() or not path.is_file():
                    continue
                relative_path = path.relative_to(source)
                target = Path(destination) / relative_path
                if self.copy_file(path, target, category, max_bytes):
                    copied += 1
            except OSError as exc:
                self.record(category, str(path), "error", str(exc))
        self.record(category, f"{source} summary", "ok", f"{copied} files")

    def write_manifest(self, metadata):
        """Write collection metadata and results."""
        manifest = {
            "metadata": metadata,
            "items": self.items,
            "summary": {
                status: sum(item["status"] == status for item in self.items)
                for status in ("ok", "error", "skipped")
            },
        }
        manifest_path = self.root / "manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def expand_environment(value):
    """Expand braced environment variables and report missing names."""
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

    return ENV_PATTERN.sub(replace, value), sorted(set(missing))


def white_list(path):
    """Validate a user-supplied path and return its canonical form.

    The backup tool is allowed to read files from any directory, so the
    allow-list restricts the path content instead of the directory: it
    only accepts letters, digits, and common path characters, rejects
    parent-directory references, expands ``~``, resolves symbolic
    links, and rejects values that cannot designate a file name.
    """
    text = os.fspath(path)
    if not text or PATH_PATTERN.fullmatch(text) is None:
        raise ValueError(f"invalid file path: {path}")
    candidate = Path(text).expanduser()
    if not candidate.name or ".." in candidate.parts:
        raise ValueError(f"invalid file path: {path}")
    return candidate.resolve(strict=False)


def load_databases(config_file):
    """Load QCOS and Prefect database URLs from the main configuration."""
    with Path(white_list(config_file)).open("rb") as stream:
        config = tomllib.load(stream)
    database_url = config.get("DATABASE", {}).get(
        "QCOS_DATABASE_CONNECTION_URL", ""
    )
    prefect_url = config.get("PREFECT", {}).get(
        "PREFECT_SERVER_DATABASE_CONNECTION_URL", ""
    )
    return [
        DatabaseSpec("qcos", database_url),
        DatabaseSpec("prefect", prefect_url),
    ]


def sqlite_backup(url, destination):
    """Create a consistent online backup of a SQLite database."""
    parsed = urlsplit(url)
    source_path = unquote(parsed.path)
    if os.name == "nt" and re.match(r"^/[A-Za-z]:", source_path):
        source_path = source_path.lstrip("/")
    source = Path(source_path)
    if not source.is_file():
        raise FileNotFoundError(f"SQLite database not found: {source}")
    source_connection = None
    destination_connection = None
    try:
        source_uri = source.resolve().as_uri() + "?mode=ro"
        source_connection = sqlite3.connect(source_uri, uri=True, timeout=30)
        destination_connection = sqlite3.connect(destination, timeout=30)
        source_connection.backup(destination_connection)
    finally:
        if destination_connection is not None:
            destination_connection.close()
        if source_connection is not None:
            source_connection.close()


def postgresql_commands(parsed, database_name):
    """Build pg_dump commands without exposing passwords in arguments."""
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 5432
    username = unquote(parsed.username or "qcos")
    common = [
        "pg_dump",
        "--host",
        host,
        "--port",
        str(port),
        "--username",
        username,
        "--dbname",
        database_name,
        "--no-password",
    ]
    container_command = [
        "docker",
        "exec",
        "--env",
        "PGPASSWORD",
        "postgres",
        *common,
    ]
    return common, container_command


def backup_postgresql(
    collector, spec, parsed, database_name, password, destination, timeout
):
    """Dump PostgreSQL locally, with a postgres container fallback."""
    environment = os.environ.copy()
    if password:
        environment["PGPASSWORD"] = password
    else:
        environment.pop("PGPASSWORD", None)
    environment["LC_ALL"] = "C"

    local_command, container_command = postgresql_commands(
        parsed, database_name
    )
    result = None
    if shutil.which("pg_dump") is not None:
        result = collector.command(
            f"{spec.name}-postgresql",
            local_command,
            "database",
            timeout,
            environment,
            output_name=destination.name,
            stderr_name=f"{destination.stem}-stderr.txt",
        )
        if result is not None and result.returncode == 0:
            return True

    if shutil.which("docker") is not None:
        result = collector.command(
            f"{spec.name}-postgresql-container",
            container_command,
            "database",
            timeout,
            environment,
            output_name=destination.name,
            stderr_name=f"{destination.stem}-container-stderr.txt",
        )
        if result is not None and result.returncode == 0:
            return True

    collector.record(
        "database",
        spec.name,
        "error",
        "pg_dump failed or was unavailable; check client tools "
        "and credentials",
    )
    return False


def backup_database(collector, spec, destination_dir, timeout):
    """Back up one configured SQLite or PostgreSQL database."""
    if not spec.url:
        collector.record("database", spec.name, "error", "URL is empty")
        return False
    expanded_url, missing = expand_environment(spec.url)
    if missing:
        collector.record(
            "database",
            spec.name,
            "error",
            "missing environment variables: " + ", ".join(missing),
        )
        return False

    parsed = urlsplit(expanded_url)
    scheme = parsed.scheme.lower()
    destination_dir.mkdir(parents=True, exist_ok=True)
    try:
        if scheme.startswith("sqlite"):
            destination = destination_dir / f"{spec.name}-sqlite.db"
            sqlite_backup(expanded_url, destination)
            collector.record(
                "database", spec.name, "ok", str(destination.name)
            )
            return True
        if scheme.startswith("postgresql"):
            database_name = unquote(parsed.path.lstrip("/"))
            if not DATABASE_NAME_PATTERN.fullmatch(database_name):
                raise ValueError("invalid PostgreSQL database name")
            password = unquote(parsed.password or "")
            destination = destination_dir / f"{spec.name}-postgresql.sql"
            return backup_postgresql(
                collector,
                spec,
                parsed,
                database_name,
                password,
                destination,
                timeout,
            )
        raise ValueError(f"unsupported database scheme: {scheme}")
    except (OSError, ValueError, sqlite3.Error) as exc:
        collector.record("database", spec.name, "error", str(exc))
        return False


def collect_system(collector):
    """Collect OS, process, network, service, and container information."""
    commands = [
        ("uname", ["uname", "-a"]),
        ("hostname", ["hostname"]),
        ("date", ["date", "--iso-8601=seconds"]),
        ("uptime", ["uptime"]),
        ("cpu", ["lscpu"]),
        ("cpu-per-core", ["mpstat", "-P", "ALL", "1", "1"]),
        ("top", ["top", "-b", "-n", "2", "-d", "1", "-1"]),
        ("memory", ["free", "-h"]),
        ("vmstat", ["vmstat", "1", "2"]),
        ("disk-space", ["df", "-hT"]),
        ("disk-inodes", ["df", "-i"]),
        ("block-devices", ["lsblk", "-f"]),
        ("mounts", ["mount"]),
        ("ps-aux", ["ps", "auxwww"]),
        ("ps-tree", ["ps", "axjf"]),
        ("process-states", ["ps", "-eo", "pid,ppid,stat,comm,args"]),
        ("ip-address", ["ip", "-details", "address", "show"]),
        ("ip-routes", ["ip", "route", "show", "table", "all"]),
        ("ip-rules", ["ip", "rule", "show"]),
        ("ip-neighbors", ["ip", "neighbor", "show"]),
        ("network-interfaces", ["ifconfig", "-a"]),
        ("listening-sockets", ["ss", "-lntup"]),
        ("socket-summary", ["ss", "-s"]),
        ("failed-services", ["systemctl", "--failed", "--no-pager"]),
        (
            "service-status",
            [
                "systemctl",
                "status",
                "docker",
                "qcos",
                "postgresql",
                "redis",
                "prefect-server",
                "--no-pager",
            ],
        ),
        ("docker-containers", ["docker", "ps", "-a", "--no-trunc"]),
        (
            "docker-container-names",
            [
                "docker",
                "ps",
                "-a",
                "--format",
                "{{.Names}}",
            ],
        ),
        ("docker-stats", ["docker", "stats", "--no-stream"]),
        ("python-version", ["python3", "--version"]),
        ("python-packages", ["python3", "-m", "pip", "freeze"]),
        ("kernel-log", ["dmesg", "--ctime"]),
        (
            "system-journal",
            [
                "journalctl",
                "-b",
                "--no-pager",
                "-n",
                "10000",
            ],
        ),
    ]
    for name, command in commands:
        collector.command(name, command)

    if shutil.which("rpm") is not None:
        collector.command("packages", ["rpm", "-qa"])
    elif shutil.which("dpkg-query") is not None:
        collector.command("packages", ["dpkg-query", "-l"])

    for source, destination in [
        (Path("/etc/os-release"), Path("os-release")),
        (Path("/etc/hosts"), Path("hosts")),
        (Path("/etc/resolv.conf"), Path("resolv.conf")),
    ]:
        collector.copy_file(source, destination, "system")

    names_output = collector.root / "system" / "docker-container-names.txt"
    if names_output.is_file():
        try:
            names = names_output.read_text(
                encoding="utf-8", errors="replace"
            ).splitlines()
        except OSError:
            names = []
        for name in names:
            if name in {
                "qcos",
                "qcos-dev",
                "postgres",
                "redis",
                "prefect-server",
            }:
                collector.command(
                    f"docker-log-{name}",
                    ["docker", "logs", "--tail", "2000", name],
                    "logs",
                    timeout=60,
                )


def build_parser():
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Collect QCOS environment information and create a .tar.gz "
            "backup archive."
        )
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output archive path; defaults to the current directory.",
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
            f"Complete configuration directory (default: "
            f"{DEFAULT_CONFIG_DIR})."
        ),
    )
    parser.add_argument(
        "--log-dir",
        type=Path,
        default=DEFAULT_LOG_DIR,
        help=f"QCOS log directory (default: {DEFAULT_LOG_DIR}).",
    )
    parser.add_argument(
        "--max-log-file-size",
        type=int,
        default=DEFAULT_LOG_FILE_SIZE_MB,
        metavar="MB",
        help=(
            "Maximum size for a complete log file copy; larger files keep "
            "only the tail (default: 100 MiB)."
        ),
    )
    parser.add_argument(
        "--command-timeout",
        type=int,
        default=DEFAULT_COMMAND_TIMEOUT,
        metavar="SECONDS",
        help="Timeout for regular collection commands (default: 20 seconds).",
    )
    parser.add_argument(
        "--database-timeout",
        type=int,
        default=DEFAULT_DATABASE_TIMEOUT,
        metavar="SECONDS",
        help="Timeout for each database backup (default: 300 seconds).",
    )
    parser.add_argument(
        "--skip-database",
        action="store_true",
        help="Skip database backup.",
    )
    return parser


def main(argv=None):
    """Collect the snapshot and return a process exit code."""
    args = build_parser().parse_args(argv)
    if args.command_timeout <= 0 or args.database_timeout <= 0:
        print("Error: timeouts must be greater than 0.", file=sys.stderr)
        return 2
    if args.max_log_file_size <= 0:
        print(
            "Error: maximum log file size must be greater than 0.",
            file=sys.stderr,
        )
        return 2

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_hostname = re.sub(r"[^A-Za-z0-9_.-]", "_", socket.gethostname())
    archive_name = f"qcos-backup-{safe_hostname}-{timestamp}.tar.gz"
    output = args.output or Path.cwd() / archive_name
    output = output.expanduser().resolve()
    if not output.name.endswith(".tar.gz"):
        print("Error: output file must end with .tar.gz.", file=sys.stderr)
        return 2
    if output.exists():
        print(f"Error: output file already exists: {output}", file=sys.stderr)
        return 2

    try:
        output.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"Error: cannot create output directory: {exc}", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory(prefix="qcos-backup-") as temp_dir:
        snapshot_root = Path(temp_dir) / output.name.removesuffix(".tar.gz")
        snapshot_root.mkdir(mode=0o700)
        collector = SnapshotCollector(snapshot_root, args.command_timeout)
        metadata = {
            "created_at": datetime.now().astimezone().isoformat(),
            "hostname": socket.gethostname(),
            "platform": platform.platform(),
            "python": platform.python_version(),
        }

        print(
            "[1/4] Collecting OS, process, network, and service information..."
        )
        collect_system(collector)
        print("[2/4] Copying configuration files...")
        collector.copy_file(args.config_file, Path("main-qcos.toml"), "config")
        collector.copy_tree(args.config_dir, Path("qcos"), "config")
        print("[3/4] Copying logs (only tails of oversized files are kept)...")
        collector.copy_tree(
            args.log_dir,
            Path("qcos"),
            "logs",
            args.max_log_file_size * 1024 * 1024,
        )

        print("[4/4] Backing up databases...")
        if args.skip_database:
            collector.record("database", "all", "skipped", "requested by user")
        else:
            try:
                databases = load_databases(args.config_file)
            except (OSError, ValueError, tomllib.TOMLDecodeError) as exc:
                collector.record(
                    "database", "configuration", "error", str(exc)
                )
                databases = []
            for spec in databases:
                backup_database(
                    collector,
                    spec,
                    snapshot_root / "database",
                    args.database_timeout,
                )

        collector.write_manifest(metadata)
        partial = output.with_name(f"{output.name}.{os.getpid()}.partial")
        try:
            with tarfile.open(partial, "w:gz") as archive:
                archive.add(snapshot_root, arcname=snapshot_root.name)
            partial.replace(output)
            output.chmod(0o600)
        except (OSError, tarfile.TarError) as exc:
            partial.unlink(missing_ok=True)
            print(f"Error: failed to create archive: {exc}", file=sys.stderr)
            return 1

    errors = sum(item["status"] == "error" for item in collector.items)
    print(f"Backup archive created: {output}")
    print(
        f"Archive size: {output.stat().st_size} bytes; "
        f"failed collection items: {errors}."
    )
    print(
        "See manifest.json in the archive for detailed results; failed items "
        "do not interrupt other data collection."
    )
    print(
        "Warning: the backup archive may contain passwords, keys, and process "
        "arguments; encrypt it during transfer and store it securely."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
