"""Explicit, read-only named workspace snapshots for Python callers."""

import hashlib
import json
import os
import stat
from copy import deepcopy
from pathlib import Path

from .core import run_query
from .ids import id_key_from_config
from .mutation import read_text_snapshot
from .python_api import LifeFileError, QueryError, _SnapshotAnalytics, _exact_item
from .safety_foundation import file_directives, format_version_report
from .timezone_policy import resolve_timezone_name
from .web_read_service import read_life_inputs
from .workspace import DEFAULT_MAX_TOTAL_SOURCE_BYTES, KNOWN_ROLES, resolve_workspace


class WorkspaceError(LifeFileError):
    """An explicit workspace cannot be read or used safely."""


class LifeWorkspace(_SnapshotAnalytics):
    """Read-only, explicit configuration and selected source snapshots.

    Each reload captures a new view. It is not an atomic multi-file transaction.
    Configuration is trusted local input; paths may deliberately be outside its
    directory, as with the CLI workspace resolver.
    """

    def __init__(
        self,
        config_path,
        *,
        workspace=None,
        include_hidden=False,
        max_bytes=DEFAULT_MAX_TOTAL_SOURCE_BYTES,
    ):
        if type(include_hidden) is not bool:
            raise TypeError("include_hidden must be a boolean.")
        if (
            type(max_bytes) is not int
            or not 1 <= max_bytes <= DEFAULT_MAX_TOTAL_SOURCE_BYTES
        ):
            raise ValueError("max_bytes must be between 1 and 64 MiB.")
        if workspace is not None and (not isinstance(workspace, str) or not workspace):
            raise ValueError("workspace must be a nonempty name or None.")
        self._config_path = Path(config_path).resolve()
        self._selection = workspace
        self._include_hidden = include_hidden
        self._max_bytes = max_bytes
        self.reload()

    @property
    def name(self):
        return self._manifest["name"]

    @property
    def manifest(self):
        """Resolver metadata and diagnostics, including hidden source paths."""
        return deepcopy(self._manifest)

    @property
    def paths(self):
        """Ordered selected source paths, including absent optional files."""
        return tuple(self._shots)

    @property
    def source_revisions(self):
        return {path: shot.content_hash for path, shot in self._shots.items()}

    @property
    def revision(self):
        """Identity of captured config, selection and bytes, not a write token."""
        return self._revision

    def reload(self):
        """Reload explicitly; on failure the previous snapshot stays intact."""
        if not self._config_path.is_file():
            raise WorkspaceError(
                "An explicit regular JSON configuration file is required."
            )
        config_shot = read_text_snapshot(self._config_path, max_bytes=self._max_bytes)
        try:
            config = json.loads(config_shot.text)
        except ValueError as exc:
            raise WorkspaceError("Invalid workspace JSON configuration.") from exc
        if not isinstance(config, dict):
            raise WorkspaceError("Workspace configuration must be a JSON object.")
        if not config.get("workspaces") and not config.get("paths"):
            raise WorkspaceError("Explicit workspace sources or paths are required.")
        config["_path"] = str(self._config_path)
        # Analytics services currently use canonical id: semantics.
        if id_key_from_config(config) != "id":
            raise WorkspaceError(
                "Python workspace analytics require the canonical id key."
            )
        try:
            manifest = resolve_workspace(config, name=self._selection)
        except (ValueError, TypeError, OSError) as exc:
            raise WorkspaceError("Workspace resolution failed.") from exc
        # No writable source is fine for read-only Python. Other resolution
        # errors and ambiguous source aliases/roles are refused.
        blocked = [
            row
            for row in manifest["diagnostics"]
            if (row["severity"] == "error" and row["code"] != "WS007")
            or row["code"] in {"WS002", "WS011", "WS005"}
        ]
        if blocked:
            raise WorkspaceError("Workspace manifest is invalid or ambiguous.", blocked)
        paths = manifest[
            "input_paths" if self._include_hidden else "default_visible_paths"
        ]
        selected = set(paths)
        if any(
            row["format"] != "life" or row["role"] not in KNOWN_ROLES
            for row in manifest["sources"]
            if selected.intersection(row["files"])
        ):
            raise WorkspaceError("Only known life-format sources are supported.")
        required = {
            path
            for row in manifest["sources"]
            if row["required"]
            for path in row["files"]
        }
        shots = {}
        seen = set()
        remaining = self._max_bytes
        for path in paths:
            try:
                info = os.stat(path)
            except FileNotFoundError:
                info = None
            if info is not None:
                if not stat.S_ISREG(info.st_mode):
                    raise WorkspaceError("Workspace sources must be regular files.")
                identity = (info.st_dev, info.st_ino)
                if info.st_ino and identity in seen:
                    raise WorkspaceError("Workspace contains aliased physical files.")
                seen.add(identity)
            shot = read_text_snapshot(
                path, allow_missing=path not in required, max_bytes=remaining
            )
            remaining -= shot.size
            shots[path] = shot
        identity = [
            manifest["name"],
            self._include_hidden,
            config_shot.content_hash,
            [(path, shot.content_hash) for path, shot in shots.items()],
        ]
        revision = hashlib.sha256(
            json.dumps(identity, ensure_ascii=True).encode()
        ).hexdigest()
        self._config, self._manifest, self._shots, self._revision = (
            config,
            manifest,
            shots,
            revision,
        )
        return self

    def _parsed(self):
        generated = set(self._manifest["generated_paths"])
        items, diagnostics = read_life_inputs(
            self.paths,
            self._config,
            list,
            lambda path: self._shots[path].text,
            lambda path, config: path in generated,
        )
        if len(self.paths) == 1:
            for row in (*items, *diagnostics):
                row.source = self.paths[0]
        return items, diagnostics

    def check(self):
        """Fresh Core diagnostics, including cross-file IDs and references."""
        return self._parsed()[1]

    def items(self):
        """Fresh Core Items; reject invalid format or ambiguous IDs."""
        for shot in self._shots.values():
            report = format_version_report(shot.text)
            if (
                report["state"] == "unsupported"
                or "format_version" in report["duplicate_directives"]
            ):
                raise WorkspaceError("Unsupported or ambiguous source format_version.")
        items, diagnostics = self._parsed()
        if any(row.severity == "error" or row.code == "W213" for row in diagnostics):
            raise WorkspaceError(
                "Workspace contains invalid items or duplicate IDs.", diagnostics
            )
        return items

    def get(self, item_id):
        return _exact_item(self.items(), item_id)

    def query(self, expression, *, sort=None, order="asc", limit=None):
        items, diagnostics = run_query(
            self.items(),
            expression,
            config=deepcopy(self._config),
            sort=sort,
            order=order,
            limit=limit,
        )
        if diagnostics:
            raise QueryError(diagnostics)
        return items

    def _analytics_zone(self, timezone):
        # Match the workspace priority order: first selected file directive,
        # then config defaults, then host. Explicit timezone overrides all.
        text = next(
            (
                shot.text
                for shot in self._shots.values()
                if file_directives(shot.text)[0].get("timezone")
            ),
            "",
        )
        return resolve_timezone_name(self._config, text=text, cli_timezone=timezone)
