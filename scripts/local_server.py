#!/usr/bin/env python3
"""Set up a private lifetxt Web service in the current Linux user session."""

import argparse
import json
import os
import shlex
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time
import urllib.request
import venv
from contextlib import contextmanager
from pathlib import Path

UNIT = "lifetxt-local.service"
HOST = "127.0.0.1"
STATUS = f"systemctl --user status {UNIT}"
LOGS = f"journalctl --user -u {UNIT} -n 50 --no-pager"


def _systemctl(*args):
    return subprocess.run(
        ["systemctl", "--user", *args],
        capture_output=True,
        text=True,
        timeout=30,
    )


def _require_success(result, action):
    if result.returncode:
        raise RuntimeError(
            f"{action}: {result.stderr.strip() or result.stdout.strip()}"
        )


def _xdg_path(variable, fallback):
    path = Path(os.environ.get(variable) or fallback)
    return path if path.is_absolute() else fallback


def _escape_specifiers(path):
    value = os.fspath(path)
    if not value.isprintable():
        raise ValueError(
            "The installation paths must contain only printable characters."
        )
    return value.replace("%", "%%")


def _unit_text(executable, workspace, port):
    # env lets a home directory containing special characters appear as
    # an ordinary argument. The ":" prefix disables variable expansion.
    executable_arg = (
        _escape_specifiers(executable).replace("\\", "\\\\").replace('"', '\\"')
    )
    return f"""[Unit]
Description=lifetxt local Web server

[Service]
Type=exec
WorkingDirectory={_escape_specifiers(workspace)}
ExecStart=:/usr/bin/env -- "{executable_arg}" --config .lifetxt.json serve life.txt --write-file life.txt --host {HOST} --port {port}
UMask=0077
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
"""


def _create_if_missing(path, contents):
    """Publish a complete file without replacing any existing entry."""
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as staged:
        temporary = Path(staged.name)
        try:
            staged.write(contents)
            staged.close()
            try:
                os.link(temporary, path)
            except FileExistsError:
                pass
        finally:
            temporary.unlink()
    if path.is_symlink() or not path.is_file():
        raise RuntimeError(f"Expected a regular file at {path}.")


def _wait_for_health(url, timeout=20):
    # This check is for the loopback service even when the shell uses an HTTP proxy.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with opener.open(url + "api/health", timeout=1) as response:
                health = json.load(response)
                if isinstance(health, dict) and health.get("ok") is True:
                    return
        except (OSError, ValueError):
            pass
        time.sleep(0.25)
    raise RuntimeError(f"lifetxt did not become ready at {url}.")


def _install_runtime(environment):
    python = environment / "bin/python"
    executable = environment / "bin/lifetxt"
    if (
        not python.exists()
        or subprocess.run(
            [python, "-I", "-m", "pip", "--version"], capture_output=True
        ).returncode
    ):
        try:
            venv.EnvBuilder(with_pip=True).create(environment)
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(
                "Could not create the Python environment. On Ubuntu, install python3-venv."
            ) from exc

    if executable.is_file():
        probe = subprocess.run(
            [
                python,
                "-I",
                "-c",
                "import lifetxt, fastapi, uvicorn, opentelemetry.trace",
            ],
            capture_output=True,
        )
        if probe.returncode == 0:
            return

    result = subprocess.run(
        [python, "-m", "pip", "install", "lifetxt[web]"], check=False
    )
    if result.returncode:
        raise RuntimeError(
            "Could not install lifetxt. Check the pip output and rerun setup."
        )


def _owned_directory(path, *, create=False, owner_only=True):
    if create:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
    entry = path.lstat()
    if not stat.S_ISDIR(entry.st_mode):
        raise RuntimeError(
            f"Use a real directory instead of a symlink or other file: {path}."
        )
    if entry.st_uid != os.geteuid():
        raise RuntimeError(
            f"The local server directory must belong to the current user: {path}."
        )
    forbidden = 0o077 if owner_only else 0o022
    if entry.st_mode & forbidden:
        remedy = "chmod 700" if owner_only else "chmod go-w"
        raise RuntimeError(
            f"Permissions are too broad for {path}. Review access and run "
            f"{remedy} -- {shlex.quote(os.fspath(path))}."
        )


@contextmanager
def _operation_lock(directory):
    import fcntl

    _owned_directory(directory, create=True, owner_only=False)
    with (directory / ".operation.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError(
                "Another local server operation is in progress."
            ) from exc
        yield


def setup(environment, workspace, unit, port):
    executable = environment / "bin/lifetxt"
    unit_contents = _unit_text(executable, workspace, port).encode("utf-8")
    registration = _systemctl("show", "--property=LoadState,FragmentPath", UNIT)
    properties = dict(
        line.split("=", 1) for line in registration.stdout.splitlines() if "=" in line
    )
    if properties.get("LoadState") != "not-found":
        _require_success(
            registration,
            "Cannot reach the systemd user session. Run this from your Linux login",
        )
    loaded_path = properties.get("FragmentPath")
    if loaded_path and Path(loaded_path) != unit:
        raise RuntimeError(f"systemd already loads {UNIT} from {loaded_path}.")

    def check_unit():
        if unit.is_symlink() or (
            unit.exists() and (not unit.is_file() or unit.read_bytes() != unit_contents)
        ):
            raise RuntimeError(f"Existing service differs from this setup: {unit}.")

    check_unit()
    active = _systemctl("is-active", UNIT).returncode == 0
    if not active:
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind((HOST, port))
            except OSError as exc:
                raise RuntimeError(
                    f"Cannot use {HOST}:{port}. Free the port or, for a new service, "
                    "rerun setup with --port 8081."
                ) from exc

    _owned_directory(workspace, create=True)
    _owned_directory(environment, create=True, owner_only=False)
    _install_runtime(environment)
    _create_if_missing(workspace / "life.txt", b"")
    _create_if_missing(workspace / ".lifetxt.json", b"{}\n")
    unit.parent.mkdir(parents=True, exist_ok=True)
    _create_if_missing(unit, unit_contents)
    check_unit()
    _require_success(_systemctl("daemon-reload"), "Could not reload systemd units")
    _require_success(
        _systemctl("enable", "--now", UNIT),
        "Could not enable or start the lifetxt service",
    )
    url = f"http://{HOST}:{port}/"
    _wait_for_health(url)
    return url


def backup(workspace, destination):
    if not (workspace / "life.txt").is_file():
        raise RuntimeError("Set up the local server before backing it up.")
    _owned_directory(workspace)
    _owned_directory(destination, create=True)
    state = _systemctl("show", "--property=ActiveState", "--value", UNIT)
    _require_success(state, "Could not check the local server state")
    previous = state.stdout.strip()
    if previous not in ("active", "inactive", "failed"):
        raise RuntimeError(
            f"Wait for the service to finish changing state ({previous})."
        )
    if previous == "active":
        _require_success(_systemctl("stop", UNIT), "Could not pause the local server")
    try:
        temporary = Path(tempfile.mkdtemp(prefix=".snapshot-", dir=destination))
        try:
            shutil.copytree(workspace, temporary, symlinks=True, dirs_exist_ok=True)
            complete = temporary.with_name(temporary.name.removeprefix("."))
            temporary.rename(complete)
        finally:
            if temporary.exists():
                shutil.rmtree(temporary)
    finally:
        if previous == "active":
            _require_success(
                _systemctl("start", UNIT), "Could not resume the local server"
            )
    return complete


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        nargs="?",
        default="setup",
        choices=("setup", "status", "logs", "start", "stop", "restart", "backup"),
    )
    parser.add_argument(
        "--port", type=int, help="local Web port for setup (default: 8000)"
    )
    args = parser.parse_args(argv)
    if sys.platform != "linux":
        parser.error("This helper requires Linux with a systemd user session.")
    if sys.version_info < (3, 10):
        parser.error("Python 3.10 or later is required.")
    if args.action != "setup" and args.port is not None:
        parser.error("--port is only used during setup")
    port = args.port if args.port is not None else 8000
    if not 1024 <= port <= 65535:
        parser.error("--port must be between 1024 and 65535")

    data = _xdg_path("XDG_DATA_HOME", Path.home() / ".local/share") / "lifetxt"
    config = _xdg_path("XDG_CONFIG_HOME", Path.home() / ".config")
    workspace = data / "local-server"
    try:
        if args.action == "logs":
            return subprocess.run(
                ["journalctl", "--user", "-u", UNIT, "-n", "50", "--no-pager"],
                check=False,
            ).returncode
        if args.action == "status":
            return subprocess.run(
                ["systemctl", "--user", "--no-pager", "status", UNIT], check=False
            ).returncode
        with _operation_lock(data):
            if args.action == "backup":
                saved = backup(workspace, data / "local-server-backups")
                print(f"Backup: {saved}")
            elif args.action == "setup":
                url = setup(
                    data / "local-server-runtime",
                    workspace,
                    config / "systemd/user" / UNIT,
                    port,
                )
                print(
                    f"Open:  {url}\nData:  {workspace}\nState: {STATUS}\nLogs:  {LOGS}"
                )
            else:
                if args.action in ("start", "restart"):
                    _owned_directory(workspace)
                    _owned_directory(data / "local-server-runtime", owner_only=False)
                _require_success(
                    _systemctl(args.action, UNIT), f"Could not {args.action} lifetxt"
                )
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"Local server: {exc}\nState: {STATUS}\nLogs:  {LOGS}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
