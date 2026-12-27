import contextlib
import hashlib
import json
from html import escape as html_escape
import os
import sys
from collections import OrderedDict
from datetime import datetime, time
from textwrap import dedent

from .atomic import atomic_write_text
from . import mutation
from .completion import (
    VALUE_KINDS as _COMPLETION_KINDS,
    candidates as completion_candidates,
)
from .agenda import (
    agenda_records,
    filter_items,
    next_repeat_occurrence,
    parse_duration,
    parse_agenda_range,
    parse_optional_time_range,
)
from .config import (
    config_notification_recipient,
    config_section,
    config_tag_aliases,
    config_team_aliases,
    config_team_members,
    config_user_aliases,
    config_user_name,
)
from .diagnostic_contract import diagnostics_to_output
from .ids import (
    auto_ids_enabled,
    collect_item_ids,
    duplicate_id_diagnostics,
    ensure_item_id,
    id_key_from_config,
    id_prefix_for_item,
)
from .links import (
    build_id_index,
    dependency_blocker_records,
    item_id_values,
    link_records,
    reference_diagnostics,
)
from .stats import (
    MOOD_VALUES,
    build_stats,
    habit_stats,
    item_date_value,
    make_buckets,
    mood_stats,
    project_stats,
    stats_range,
    task_bucket_stats,
)
from .markdown import item_markdown_payload
from .model import Diagnostic, Item
from .notifier import notification_records
from .parser import FORMAT_VERSION, parse_text
from .safety_foundation import format_version_report
from .personal_context import (
    changed_details,
    context_capsule,
    context_health,
    correction_details,
    expire_details,
    item_currentness,
    resolve_currentness,
    select_personal_context,
)
from .paths import expand_paths
from .serializer import item_from_dict, item_to_line
from .status_summary import latest_status_records
from .timezone_policy import (
    local_now_naive,
    resolve_timezone_name,
    today as timezone_today,
)
from .timeutil import format_datetime as format_life_datetime, parse_date_or_datetime
from .validator import validate_item
from .web_read_service import find_item_by_id as _service_find_item_by_id
from .web_read_service import assert_unique_ids
from .web_read_service import assert_unique_workspace_ids
from .workspace_context_snapshot import capture_named_workspace_scope
from .web_read_service import limit_items as _service_limit_items
from .web_read_service import read_life_inputs as _service_read_life_inputs
from .web_read_service import sort_items as _service_sort_items
from .web_read_service import sort_key_for_item as _service_sort_key_for_item
from .web_transport import expected_origin, origin_parts
from .web_assets import HTML_PAGE
from .web_assets import (
    DESK_HTML_PAGE,
    GAME_HTML_PAGE,
    PLANNER_HTML_PAGE,
    STATE_HTML_PAGE,
)
from .display_page import DISPLAY_PAGE
from .web_assets import WEB_SESSION_UI
from .web_routes_analytics import register_analytics_routes
from .web_routes_git import register_git_routes
from . import __version__
from .web_build_info import snapshot_runtime_build_info


#: Commands the browser implements. Everything else in the shared catalog is
#: terminal-only and the palette says so instead of failing silently.
WEB_COMMANDS = frozenset(
    [
        "help",
        "view",
        "next",
        "search",
        "project",
        "context",
        "tag",
        "sort",
        "clear",
        "goto",
        "mark",
        "done",
        "status",
        "set",
        "due",
        "assign",
        "add",
        "delete",
        "state",
        "now",
        "timer",
        "export",
        "stats",
        "detail",
        "reload",
        "theme",
    ]
)

#: Why a command is unavailable, or how the browser differs from the terminal.
WEB_COMMAND_NOTES = {
    "edit": "Opens $EDITOR, which only exists at a terminal. Use the record editor instead.",
    "quit": "Close the browser tab.",
    "limit": "The browser paginates instead; use the filter bar.",
    "window": "Use the Agenda range controls.",
    "thread": "Open a record; its detail drawer shows the Temporal Thread.",
    "undo": "Use the undo toast or the undo history panel.",
    "mark": "Selects rows; the browser uses checkboxes and the x key.",
    "detail": "Opens the detail drawer for the selected record.",
    "today": "Not a slash command in the browser; use the Today tab, which renders the same GET /api/command-center data.",
}


def _timer_args(path, item_id, config):
    import argparse

    return argparse.Namespace(path=path, item_id=item_id, note=None, config_data=config)


@contextlib.contextmanager
def _quiet_stdout():
    """The timer helpers report to stdout for CLI use; a server must not."""
    import io as _io

    buffer = _io.StringIO()
    original = sys.stdout
    sys.stdout = buffer
    try:
        yield buffer
    finally:
        sys.stdout = original


def _normalize_allowed_hosts(value):
    """Lower-cased host names from web.allowed_hosts; empty means unrestricted."""
    if not isinstance(value, (list, tuple)):
        return frozenset()
    return frozenset(
        str(v).strip().strip("[]").lower() for v in value if str(v).strip()
    )


def _request_hostname(host_header):
    """Host name (no port, IPv6 brackets removed) of a Host header value."""
    host = (host_header or "").strip().lower()
    if host.startswith("["):
        return host[1:].split("]", 1)[0]
    return host.rsplit(":", 1)[0] if host.count(":") == 1 else host


def _display_etag_matches(header, etag):
    """Apply weak comparison for an If-None-Match request header."""
    for candidate in (header or "").split(","):
        value = candidate.strip()
        if value == "*":
            return True
        if value.startswith("W/"):
            value = value[2:].strip()
        if value == etag:
            return True
    return False


def create_app(paths=None, writable_path=None, config=None, read_only=False):
    try:
        from fastapi import Body, FastAPI, HTTPException, Query, Request, Response
        from fastapi.responses import HTMLResponse, JSONResponse
    except ImportError as exc:
        raise RuntimeError(
            "Web dependencies are not installed. Run: pip install -r requirements-web.txt"
        ) from exc

    app = FastAPI(
        title="life.txt API",
        version=__version__,
        description="life.txt REST API" + (" — read-only demo" if read_only else ""),
    )
    app.state.paths = normalize_server_paths(paths)
    app.state.runtime_build_info = snapshot_runtime_build_info()
    if read_only:
        app.state.writable_path = writable_path or app.state.paths[0]
    else:
        from .paths import resolve_write_target

        app.state.writable_path = resolve_write_target(app.state.paths, writable_path)
    app.state.config = config or {}
    from .collaboration import validate_personal_workspaces

    validate_personal_workspaces(app.state.config)
    if any(
        isinstance(d, dict) and "personal_owner" in d
        for d in (app.state.config.get("workspaces") or {}).values()
    ):
        from .collaboration import selected_workspace_name, collaboration_enabled
        from .workspace import resolve_workspace

        selected = selected_workspace_name(app.state.config)
        remote = app.state.config.get("remote") or {}
        if not remote.get("enabled") or not collaboration_enabled(
            app.state.config, selected
        ):
            raise RuntimeError(
                "Personal workspace isolation requires authenticated collaboration."
            )
        manifest = resolve_workspace(app.state.config, selected)
        expected = {os.path.realpath(p) for p in manifest["input_paths"]}
        actual = {os.path.realpath(p) for p in app.state.paths}
        if actual != expected or (
            not read_only
            and os.path.realpath(app.state.writable_path)
            != os.path.realpath(manifest["write_file"] or "")
        ):
            raise RuntimeError("Server paths must match the selected workspace.")
    preview_scope = capture_named_workspace_scope(app.state.paths, app.state.config)
    clock_path = app.state.config.get("_path")
    clock_config_path = (
        os.path.abspath(clock_path)
        if isinstance(clock_path, str) and clock_path
        else None
    )
    app.state.read_only = read_only
    if not read_only:
        assert_unique_workspace_ids(
            app.state.paths,
            app.state.config,
            normalize_server_paths,
            read_text,
            is_generated_path,
        )
    transactions_config = (
        app.state.config.get("transactions")
        if isinstance(app.state.config.get("transactions"), dict)
        else {}
    )
    if not read_only and transactions_config.get("preflight_on_startup"):
        from .transaction_admin import preflight_report
        from .transaction_journal import journal_directory

        report = preflight_report(
            journal_directory(
                config=app.state.config, writable_path=app.state.writable_path
            ),
            config=app.state.config,
            create=True,
        )
        if not report["ok"]:
            raise RuntimeError(
                "Transaction startup preflight failed: %s" % "; ".join(report["errors"])
            )
    app.state.transaction_preflight = (
        None
        if read_only
        else (report if transactions_config.get("preflight_on_startup") else None)
    )

    _READ_ONLY_ALLOWED_PATHS = frozenset(
        {
            "/api/quick/resolve",
            "/api/check-line",
            "/api/items/parse",
            "/api/items/preview",
            "/api/personal-context/preview",
            "/api/remote/v1/browser/login",
            "/api/remote/v1/browser/logout",
            "/api/remote/v1/write-check",
            "/api/web/v1/browser/login",
            "/api/web/v1/browser/logout",
        }
    )

    @app.get("/api/time")
    def get_time(client_time=None):
        from .clock_skew import clock_skew_report

        return clock_skew_report(client_time, config=app.state.config)

    @app.get("/api/transactions/preflight")
    def get_transaction_preflight(create=False):
        from .transaction_admin import preflight_report
        from .transaction_journal import journal_directory

        return preflight_report(
            journal_directory(
                config=app.state.config, writable_path=app.state.writable_path
            ),
            config=app.state.config,
            create=bool(create and not app.state.read_only),
        )

    _allowed_hosts = _normalize_allowed_hosts(
        ((config or {}).get("web") or {}).get("allowed_hosts")
    )

    @app.middleware("http")
    async def _standalone_origin_guard(request: Request, call_next):
        # Remote and standard collaboration enforce their own session contracts.
        path = request.url.path
        if path.startswith(("/api/remote/", "/api/web/")):
            return await call_next(request)
        hosts = request.headers.getlist("host")
        host_parts = origin_parts("http://" + hosts[0]) if len(hosts) == 1 else None
        if host_parts is None or (
            _allowed_hosts and host_parts[1] not in _allowed_hosts
        ):
            return JSONResponse(
                status_code=421,
                content={
                    "error": "HOST_NOT_ALLOWED",
                    "message": "Invalid or unlisted Host header.",
                },
            )
        # Uploads have a dedicated guard with private response headers.
        if path == "/api/attachments/upload":
            return await call_next(request)
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origins = request.headers.getlist("origin")
            fetch_sites = request.headers.getlist("sec-fetch-site")
            expected = expected_origin(request, config)
            if (
                len(origins) > 1
                or len(fetch_sites) > 1
                or (
                    fetch_sites
                    and fetch_sites[0].lower() not in ("same-origin", "none")
                )
                or (
                    origins
                    and (
                        origin_parts(origins[0]) is None
                        or origin_parts(origins[0]) != origin_parts(expected)
                    )
                )
                or expected is None
            ):
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": "ORIGIN_NOT_ALLOWED",
                        "message": "A same-origin browser request is required.",
                    },
                )
        return await call_next(request)

    if read_only:

        @app.middleware("http")
        async def _read_only_guard(request: Request, call_next):
            if request.method not in ("GET", "HEAD", "OPTIONS"):
                if request.url.path not in _READ_ONLY_ALLOWED_PATHS:
                    return JSONResponse(
                        status_code=403,
                        content={
                            "error": "READ_ONLY",
                            "message": "This is a read-only demo instance. Write operations are disabled.",
                        },
                    )
            return await call_next(request)

    _api_token = (config or {}).get("api", {}).get("token") if config else None
    if _api_token:

        @app.middleware("http")
        async def _bearer_auth(request: Request, call_next):
            if request.url.path in (
                "/",
                "/api/health",
                "/remote",
                "/web-login",
                "/procedures",
            ) or request.url.path.startswith(("/api/remote/v1/", "/api/web/v1/")):
                return await call_next(request)
            if getattr(
                request.state, "standard_web_auth_bypasses_shared_api_token", False
            ):
                return await call_next(request)
            auth = request.headers.get("authorization", "")
            if auth != "Bearer " + _api_token:
                return JSONResponse(
                    status_code=401,
                    content={
                        "error": "UNAUTHORIZED",
                        "message": "Authorization: Bearer TOKEN header required.",
                    },
                    headers={"WWW-Authenticate": "Bearer"},
                )
            return await call_next(request)

    @app.exception_handler(HTTPException)
    async def _http_exception_handler(request, exc):
        detail = exc.detail
        if isinstance(detail, list):
            payload = {
                "error": "VALIDATION_ERROR",
                "message": "Input validation failed.",
                "detail": detail,
            }
        elif isinstance(detail, dict) and "error" in detail:
            payload = detail
        else:
            code = "NOT_FOUND" if exc.status_code == 404 else "ERROR"
            payload = {
                "error": code,
                "message": str(detail) if detail is not None else "An error occurred.",
                "detail": None,
            }
        return JSONResponse(status_code=exc.status_code, content=payload)

    def raise_for_errors(diagnostics):
        if _has_error(diagnostics):
            raise HTTPException(
                status_code=400,
                detail=diagnostics_to_output(diagnostics),
            )

    def _with_web_session_ui(page):
        enabled = getattr(app.state, "standard_web_collaboration_enabled", False)
        if enabled:
            return page.replace("<script>", WEB_SESSION_UI + "<script>", 1)
        return page

    def _runtime_html_page():
        # Use the live HTML_PAGE binding: surface_runtime may install its
        # revision bridge after create_app has been constructed.
        build = app.state.runtime_build_info
        version = html_escape(str(build["version"]), quote=True)
        commit = build["git_commit"] or "—"
        return (
            _with_web_session_ui(HTML_PAGE)
            .replace("__LIFETXT_RUNTIME_VERSION__", version)
            .replace("__LIFETXT_RUNTIME_COMMIT__", commit)
        )

    @app.get("/", response_class=HTMLResponse)
    def index():
        return HTMLResponse(
            content=_runtime_html_page(),
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/capture", response_class=HTMLResponse)
    def capture():
        """Serve the same authenticated Web shell in capture-first mode."""
        return HTMLResponse(
            content=_runtime_html_page(),
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/planner", response_class=HTMLResponse)
    def planner():
        return HTMLResponse(
            content=_with_web_session_ui(PLANNER_HTML_PAGE),
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/desk", response_class=HTMLResponse)
    def desk_page(request: Request):
        requested = request.query_params.get("lang", "").lower()
        web = config_section(app.state.config, "web")
        language = (
            "ja" if (requested or _configured_web_language(web)) == "ja" else "en"
        )
        page = DESK_HTML_PAGE.replace(
            '<html lang="en">', f'<html lang="{language}">', 1
        )
        return HTMLResponse(
            content=_with_web_session_ui(page),
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/display", response_class=HTMLResponse)
    def display_page(request: Request):
        from .display_settings import resolve_display_settings

        requested = request.query_params.get("lang", "").lower()
        web = config_section(app.state.config, "web")
        language = (
            "ja" if (requested or _configured_web_language(web)) == "ja" else "en"
        )
        try:
            settings = resolve_display_settings(app.state.config, request.query_params)
        except (TypeError, ValueError, OverflowError):
            raise HTTPException(status_code=400, detail="Invalid display settings.")
        settings_json = (
            json.dumps(settings, ensure_ascii=False, separators=(",", ":"))
            .replace("<", "\\u003c")
            .replace(">", "\\u003e")
        )
        page = DISPLAY_PAGE.replace(
            "__LIFETXT_DISPLAY_SETTINGS__", settings_json, 1
        ).replace('<html lang="en">', f'<html lang="{language}">', 1)
        return HTMLResponse(
            content=_with_web_session_ui(page),
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/game", response_class=HTMLResponse)
    def game_page(request: Request):
        web = config_section(app.state.config, "web")
        requested = request.query_params.get("lang", "").lower()
        language = (
            "ja" if (requested or _configured_web_language(web)) == "ja" else "en"
        )
        page = GAME_HTML_PAGE.replace(
            '<html lang="en">', f'<html lang="{language}">', 1
        )
        return HTMLResponse(
            content=_with_web_session_ui(page), headers={"Cache-Control": "no-store"}
        )

    @app.get("/desk.webmanifest")
    def desk_web_app_manifest():
        from .web_assets import web_resource_bytes

        return Response(
            content=web_resource_bytes("desk_app_manifest.json"),
            media_type="application/manifest+json",
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/state", response_class=HTMLResponse)
    def state_page():
        return HTMLResponse(
            content=_with_web_session_ui(STATE_HTML_PAGE),
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/manifest.webmanifest")
    def web_app_manifest():
        from .web_assets import web_resource_bytes

        return Response(
            content=web_resource_bytes("web_app_manifest.json"),
            media_type="application/manifest+json",
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/planner.webmanifest")
    def planner_web_app_manifest():
        from .web_assets import web_resource_bytes

        return Response(
            content=web_resource_bytes("planner_app_manifest.json"),
            media_type="application/manifest+json",
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/state.webmanifest")
    def state_web_app_manifest():
        from .web_assets import web_resource_bytes

        return Response(
            content=web_resource_bytes("state_app_manifest.json"),
            media_type="application/manifest+json",
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/assets/lifetxt-icon-{size}.png")
    def web_app_icon(size: int):
        from .web_assets import web_resource_bytes

        if size not in (180, 192, 512):
            raise HTTPException(status_code=404, detail="Unknown Web app icon size.")
        return Response(
            content=web_resource_bytes("web_icon_%d.png" % size),
            media_type="image/png",
            headers={"Cache-Control": "no-store"},
        )

    def _workspace_startup_access(request):
        membership = getattr(request.state, "standard_web_membership", None)
        if membership is None:
            return None
        principal = request.state.standard_web_principal
        writable = bool(
            not app.state.read_only
            and app.state.writable_path
            and membership["permissions"].get("write")
        )
        return "admin" in principal.get("scopes", ()), writable

    desktop_nonce = os.environ.get("LIFETXT_DESKTOP_INSTANCE")
    desktop_instance = None
    if desktop_nonce:
        import hashlib as desktop_hashlib

        desktop_instance = desktop_hashlib.sha256(desktop_nonce.encode()).hexdigest()

    @app.get("/api/health")
    def health(request: Request):
        access = _workspace_startup_access(request)
        if access is not None and not access[0]:
            return {"ok": True, "read_only": not access[1], "can_write": access[1]}
        source_revision = None
        if app.state.writable_path:
            source_revision = mutation.read_text_snapshot(
                app.state.writable_path, allow_missing=True
            ).content_hash
        return {
            "ok": True,
            "paths": app.state.paths,
            "writable_path": app.state.writable_path,
            "config_path": app.state.config.get("_path"),
            "user": config_user_name(app.state.config),
            "read_only": app.state.read_only if access is None else not access[1],
            "source_revision": source_revision,
            **({"desktop_instance": desktop_instance} if desktop_instance else {}),
        }

    @app.get("/api/backup/status")
    def get_backup_status():
        from .server_backup_status import backup_status_payload

        return backup_status_payload(app.state.config)

    @app.get("/api/config")
    def get_config(request: Request, response: Response):
        from .presence import COMMON_STATES
        from .web_clock_config import public_clock_config

        response.headers["Cache-Control"] = "no-store"
        public_web = public_web_config(app.state.config)
        if clock_config_path:
            from .config import load_config

            try:
                current_clock_config = load_config(clock_config_path)
            except (OSError, ValueError, UnicodeError):
                raise HTTPException(
                    status_code=503,
                    detail="Could not reload Top clock settings. Check the server configuration file.",
                ) from None
            public_web["top_clock"] = public_clock_config(
                current_clock_config, main_config=app.state.config
            )
        workspace_timezone = resolve_timezone_name(app.state.config)
        from .timezone_policy import now as timezone_now

        current_datetime = timezone_now(workspace_timezone)
        access = _workspace_startup_access(request)
        if access is not None and not access[0]:
            return {
                "today": current_datetime.date().isoformat(),
                "current_datetime": current_datetime.isoformat(timespec="seconds"),
                "status_states": list(COMMON_STATES),
                "web": {
                    key: public_web[key]
                    for key in (
                        "language",
                        "theme",
                        "dashboard",
                        "planner",
                        "top_clock",
                        "high_contrast",
                        "reduced_motion",
                        "week_start",
                        "default_sort",
                        "default_order",
                        "default_limit",
                    )
                },
                "notifications": {"enabled": False},
            }
        return {
            "paths": app.state.paths,
            "writable_path": app.state.writable_path,
            # Workspace-aware "today" (#142), so the browser's relative-time
            # display (relativeTime() in web_assets_js_14.js) can compute
            # calendar-day differences against the same reference date the
            # CLI/TUI already use, rather than the browser's own local date
            # -- a CodeX review finding against #658.
            "today": current_datetime.date().isoformat(),
            "current_datetime": current_datetime.isoformat(timespec="seconds"),
            # Shared Status/presence authoring vocabulary.  ``state:`` remains
            # free-form; the Web editor presents these values as suggestions
            # and keeps an explicit Custom path for every other value.
            "status_states": list(COMMON_STATES),
            "user": config_user_name(app.state.config),
            "notifications": public_notification_config(app.state.config),
            "ids": public_id_config(app.state.config),
            "web": public_web,
            "git": public_git_config(app.state.config),
            "views": public_views_config(app.state.config),
            "users": public_users_config(app.state.config),
            "teams": public_teams_config(app.state.config),
            "tags": public_tags_config(app.state.config),
        }

    @app.get("/api/beginner-profile")
    def get_beginner_profile():
        from .beginner_profile import beginner_profile_payload

        return beginner_profile_payload()

    @app.get("/api/personal-context")
    def get_personal_context(
        include_stale=False, limit=100, offset=0, stale_only=False
    ):
        """Expose the shared Personal Context projection, current-only by default."""
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        from .personal_context_review_policy import configured_tag_policies

        tag_policies = configured_tag_policies(app.state.config)
        raise_for_errors(diagnostics)
        stale_only_flag = _bool_query(stale_only)
        include_stale_flag = stale_only_flag or _bool_query(include_stale)
        try:
            limit = min(int(limit), 100)
            offset = int(offset)
        except (TypeError, ValueError):
            raise HTTPException(
                status_code=400, detail="limit and offset must be integers"
            )
        if limit < 1 or offset < 0:
            raise HTTPException(
                status_code=400,
                detail="limit must be positive and offset must be zero or greater",
            )
        result = context_capsule(
            items,
            person="self",
            include_stale=include_stale_flag,
            limit=limit,
            offset=offset,
            tag_policies=tag_policies,
            stale_only=stale_only_flag,
        )
        if stale_only_flag:
            result["stale_only"] = True
        result["has_more"] = offset + result["count"] < result["total_count"]
        if app.state.writable_path and os.path.exists(app.state.writable_path):
            result["source_revision"] = mutation.read_text_snapshot(
                app.state.writable_path
            ).content_hash
        health = context_health(items, person="self", tag_policies=tag_policies)
        result["currentness_counts"] = OrderedDict(
            (
                ("current", health["counts"]["current"]),
                ("stale", health["counts"]["stale"]),
            )
        )
        return result

    @app.post("/api/personal-context/{item_id}/reconfirm")
    def reconfirm_personal_context(item_id, payload=Body(None)):
        """Explicitly refresh one stale Personal Context fact through CAS."""
        if app.state.read_only or not app.state.writable_path:
            raise HTTPException(
                status_code=403,
                detail={"error": "READ_ONLY", "message": "Web mode is read-only."},
            )
        payload = payload if isinstance(payload, dict) else {}
        expected_source_revision = payload.get("expected_source_revision")
        writable = app.state.writable_path
        snapshot = mutation.read_text_snapshot(writable, allow_missing=False)
        if (
            expected_source_revision
            and expected_source_revision != snapshot.content_hash
        ):
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "expected_revision": expected_source_revision,
                    "current_revision": snapshot.content_hash,
                },
            )
        key = id_key_from_config(app.state.config)
        parsed_items, diagnostics = parse_text(snapshot.text, id_key=key)
        raise_for_errors(diagnostics)
        try:
            item = find_item_by_id(parsed_items, item_id, key=key)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        if item is None:
            raise HTTPException(
                status_code=404, detail="Item id:%s was not found." % item_id
            )
        if not is_editable(item, writable) or getattr(item, "generated", False):
            raise HTTPException(
                status_code=409, detail="Personal Context item is not writable."
            )
        from .personal_context_review_policy import configured_tag_policies

        currentness = resolve_currentness(
            parsed_items, tag_policies=configured_tag_policies(app.state.config)
        )
        record = item_currentness(item, currentness)
        if record is None or record.get("state") != "stale":
            raise HTTPException(
                status_code=409,
                detail="Only stale Personal Context items can be reconfirmed.",
            )
        if item not in select_personal_context(parsed_items, person="self"):
            raise HTTPException(
                status_code=409,
                detail="Item is not an eligible Personal Context record.",
            )
        now_value = _format_now()

        def transform(text):
            current_items, current_diagnostics = parse_text(text, id_key=key)
            raise_for_errors(current_diagnostics)
            current_item = find_item_by_id(current_items, item_id, key=key)
            if current_item is None:
                raise mutation.MutationError(
                    "Personal Context item disappeared during reconfirmation."
                )
            details = OrderedDict(
                (name, list(values)) for name, values in current_item.details.items()
            )
            details["updated"] = [now_value]
            from .write_operations import transform_items_text_with_native_history

            return transform_items_text_with_native_history(
                text,
                [
                    {
                        "id": str(item_id),
                        "status": current_item.status,
                        "type": current_item.kind,
                        "title": current_item.title,
                        "set_details": details,
                    }
                ],
                id_key=key,
                source_revision=mutation.hash_text(text),
            )

        try:
            mutate_result = mutation.mutate_text(
                writable,
                transform,
                expected_hash=snapshot.content_hash,
                operation="web personal context reconfirm",
            )
        except mutation.MutationConflict as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "expected_revision": exc.expected_hash,
                    "current_revision": exc.actual_hash,
                },
            )
        except (ValueError, mutation.MutationError) as exc:
            raise HTTPException(status_code=409, detail=str(exc))
        # Reuse the snapshot committed inside the mutation lock rather than a
        # separate post-write read, which can otherwise observe a transient
        # stale filesystem view immediately after the rename on some hosts.
        updated_items, diagnostics = parse_text(mutate_result.snapshot.text, id_key=key)
        raise_for_errors(diagnostics)
        updated = find_item_by_id(updated_items, item_id, key=key)
        return {
            "id": item_id,
            "reconfirmed": True,
            "item": api_item(updated, writable, key),
            "source_revision": mutate_result.snapshot.content_hash,
        }

    @app.post("/api/personal-context/bulk-review")
    def bulk_review_personal_context(payload=Body(...)):
        """Apply one bounded review outcome to explicitly selected IDs.

        This is deliberately an orchestration over the existing exact-ID
        semantics.  It is not a general bulk editor: only reconfirm and expire
        are accepted, and every item gets its own validation and mutation
        result so a retry cannot silently repeat a successful item.
        """
        if app.state.read_only or not app.state.writable_path:
            raise HTTPException(
                status_code=403,
                detail={"error": "READ_ONLY", "message": "Web mode is read-only."},
            )
        payload = payload if isinstance(payload, dict) else {}
        item_ids = payload.get("ids")
        action = str(payload.get("action") or "").strip().lower()
        if not isinstance(item_ids, list) or not item_ids:
            raise HTTPException(status_code=400, detail="ids must be a non-empty list.")
        if len(item_ids) > 100:
            raise HTTPException(
                status_code=400, detail="At most 100 items may be reviewed at once."
            )
        if len({str(item_id) for item_id in item_ids}) != len(item_ids):
            raise HTTPException(
                status_code=400, detail="ids must not contain duplicates."
            )
        if action not in ("reconfirm", "expire"):
            raise HTTPException(
                status_code=400, detail="Only reconfirm and expire are supported."
            )

        writable = app.state.writable_path
        expected_revision = payload.get("expected_source_revision")
        snapshot = mutation.read_text_snapshot(writable, allow_missing=False)
        if expected_revision and expected_revision != snapshot.content_hash:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "expected_revision": expected_revision,
                    "current_revision": snapshot.content_hash,
                },
            )
        key = id_key_from_config(app.state.config)
        parsed_items, diagnostics = parse_text(snapshot.text, id_key=key)
        raise_for_errors(diagnostics)
        selected = [str(item_id) for item_id in item_ids]
        results = []

        for item_id in selected:
            current_snapshot = mutation.read_text_snapshot(
                writable, allow_missing=False
            )
            current_items, current_diagnostics = parse_text(
                current_snapshot.text, id_key=key
            )
            raise_for_errors(current_diagnostics)
            try:
                item = find_item_by_id(current_items, item_id, key=key)
            except ValueError as exc:
                results.append(
                    {"id": item_id, "status": "failed", "error": error_detail(exc)}
                )
                continue
            from .personal_context_review_policy import configured_tag_policies

            currentness = resolve_currentness(
                current_items,
                tag_policies=configured_tag_policies(app.state.config),
            )
            record = item_currentness(item, currentness) if item is not None else None
            if item is None:
                results.append(
                    {"id": item_id, "status": "failed", "error": "Item was not found."}
                )
                continue
            if not is_editable(item, writable) or getattr(item, "generated", False):
                results.append(
                    {
                        "id": item_id,
                        "status": "failed",
                        "error": "Item is not writable.",
                    }
                )
                continue
            if item not in select_personal_context(current_items, person="self"):
                results.append(
                    {
                        "id": item_id,
                        "status": "failed",
                        "error": "Item is not an eligible Personal Context record.",
                    }
                )
                continue
            state = record.get("state") if record else "current"
            if action == "reconfirm" and state != "stale":
                results.append(
                    {
                        "id": item_id,
                        "status": "failed",
                        "error": "Only stale items can be reconfirmed.",
                    }
                )
                continue
            if action == "expire" and state in ("expired", "superseded", "conflicting"):
                results.append(
                    {
                        "id": item_id,
                        "status": "failed",
                        "error": "Item is already terminal.",
                    }
                )
                continue

            now_value = _format_now()
            valid_to_value = payload.get("valid_to") or now_value

            def transform(text, selected_id=item_id):
                items, item_diagnostics = parse_text(text, id_key=key)
                raise_for_errors(item_diagnostics)
                current_item = find_item_by_id(items, selected_id, key=key)
                if current_item is None:
                    raise mutation.MutationError("Item disappeared during bulk review.")
                if action == "reconfirm":
                    details = OrderedDict(
                        (name, list(values))
                        for name, values in current_item.details.items()
                    )
                    details["updated"] = [now_value]
                else:
                    details = expire_details(current_item, valid_to=valid_to_value)
                from .write_operations import transform_items_text_with_native_history

                return transform_items_text_with_native_history(
                    text,
                    [
                        {
                            "id": selected_id,
                            "status": current_item.status,
                            "type": current_item.kind,
                            "title": current_item.title,
                            "set_details": details,
                        }
                    ],
                    id_key=key,
                    source_revision=mutation.hash_text(text),
                )

            try:
                mutate_result = mutation.mutate_text(
                    writable,
                    transform,
                    expected_hash=current_snapshot.content_hash,
                    operation="web personal context bulk " + action,
                )
            except mutation.MutationConflict as exc:
                results.append(
                    {
                        "id": item_id,
                        "status": "conflicted",
                        "error": "Source changed during review.",
                        "current_revision": exc.actual_hash,
                    }
                )
                continue
            except (ValueError, mutation.MutationError) as exc:
                results.append({"id": item_id, "status": "failed", "error": str(exc)})
                continue
            results.append(
                {
                    "id": item_id,
                    "status": "succeeded",
                    "state": "current" if action == "reconfirm" else "expired",
                }
            )

        final_snapshot = mutation.read_text_snapshot(writable, allow_missing=False)
        succeeded = [
            result["id"] for result in results if result["status"] == "succeeded"
        ]
        return {
            "selected": len(selected),
            "succeeded": len(succeeded),
            "conflicted": sum(result["status"] == "conflicted" for result in results),
            "failed": sum(result["status"] == "failed" for result in results),
            "results": results,
            "source_revision": final_snapshot.content_hash,
        }

    def _personal_context_review_target(item_id, payload, require_editable=False):
        """Shared CAS preamble for every Personal Context review outcome route."""
        if app.state.read_only or not app.state.writable_path:
            raise HTTPException(
                status_code=403,
                detail={"error": "READ_ONLY", "message": "Web mode is read-only."},
            )
        payload = payload if isinstance(payload, dict) else {}
        expected_source_revision = payload.get("expected_source_revision")
        writable = app.state.writable_path
        snapshot = mutation.read_text_snapshot(writable, allow_missing=False)
        if (
            expected_source_revision
            and expected_source_revision != snapshot.content_hash
        ):
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "expected_revision": expected_source_revision,
                    "current_revision": snapshot.content_hash,
                },
            )
        key = id_key_from_config(app.state.config)
        parsed_items, diagnostics = parse_text(snapshot.text, id_key=key)
        raise_for_errors(diagnostics)
        try:
            item = find_item_by_id(parsed_items, item_id, key=key)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        if item is None:
            raise HTTPException(
                status_code=404, detail="Item id:%s was not found." % item_id
            )
        if require_editable and (
            not is_editable(item, writable) or getattr(item, "generated", False)
        ):
            raise HTTPException(
                status_code=409, detail="Personal Context item is not writable."
            )
        if item not in select_personal_context(parsed_items, person="self"):
            raise HTTPException(
                status_code=409,
                detail="Item is not an eligible Personal Context record.",
            )
        from .personal_context_review_policy import configured_tag_policies

        currentness = resolve_currentness(
            parsed_items, tag_policies=configured_tag_policies(app.state.config)
        )
        record = item_currentness(item, currentness)
        state = record.get("state") if record else "current"
        return writable, snapshot, key, parsed_items, item, state

    def _reject_terminal_review_state(state, action):
        if state in ("expired", "superseded", "conflicting"):
            raise HTTPException(
                status_code=409,
                detail="Item is already %s and cannot be %s again." % (state, action),
            )

    @app.post("/api/personal-context/{item_id}/review-policy")
    def set_personal_context_review_policy(item_id, payload=Body(...)):
        """Set or clear only the explicit per-record no-periodic-review detail."""
        if not isinstance(payload, dict) or payload.get("mode") not in (
            "never",
            "inherit",
        ):
            raise HTTPException(status_code=400, detail="mode must be never or inherit")
        if not payload.get("expected_source_revision"):
            raise HTTPException(
                status_code=400, detail="expected_source_revision is required"
            )
        writable, snapshot, key, _, _, _ = _personal_context_review_target(
            item_id, payload, require_editable=True
        )

        def transform(text):
            current_items, diagnostics = parse_text(text, id_key=key)
            raise_for_errors(diagnostics)
            current_item = find_item_by_id(current_items, item_id, key=key)
            if current_item is None:
                raise mutation.MutationError("Personal Context item disappeared.")
            details = OrderedDict(
                (name, list(values)) for name, values in current_item.details.items()
            )
            if payload["mode"] == "never":
                details["review"] = ["never"]
            else:
                details["review"] = []
            from .write_operations import transform_items_text_with_native_history

            return transform_items_text_with_native_history(
                text,
                [
                    {
                        "id": str(item_id),
                        "status": current_item.status,
                        "type": current_item.kind,
                        "title": current_item.title,
                        "set_details": details,
                    }
                ],
                id_key=key,
                source_revision=mutation.hash_text(text),
            )

        try:
            result = mutation.mutate_text(
                writable,
                transform,
                expected_hash=snapshot.content_hash,
                operation="web personal context review policy",
            )
        except mutation.MutationConflict as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "expected_revision": exc.expected_hash,
                    "current_revision": exc.actual_hash,
                },
            )
        except (ValueError, mutation.MutationError) as exc:
            raise HTTPException(status_code=409, detail=str(exc))
        updated_items, diagnostics = parse_text(result.snapshot.text, id_key=key)
        raise_for_errors(diagnostics)
        from .personal_context_review_policy import configured_tag_policies

        updated = find_item_by_id(updated_items, item_id, key=key)
        state = item_currentness(
            updated,
            resolve_currentness(
                updated_items, tag_policies=configured_tag_policies(app.state.config)
            ),
        )
        return {
            "id": item_id,
            "state": state["state"],
            "review_policy": state["review_policy"],
            "source_revision": result.snapshot.content_hash,
        }

    @app.post("/api/personal-context/{item_id}/expire")
    def expire_personal_context(item_id, payload=Body(None)):
        """End one Personal Context record's applicability without deleting it."""
        writable, snapshot, key, parsed_items, item, state = (
            _personal_context_review_target(item_id, payload, require_editable=True)
        )
        payload = payload if isinstance(payload, dict) else {}
        _reject_terminal_review_state(state, "ended")
        valid_to_value = payload.get("valid_to") or _format_now()

        def transform(text):
            current_items, current_diagnostics = parse_text(text, id_key=key)
            raise_for_errors(current_diagnostics)
            current_item = find_item_by_id(current_items, item_id, key=key)
            if current_item is None:
                raise mutation.MutationError(
                    "Personal Context item disappeared during review."
                )
            details = expire_details(current_item, valid_to=valid_to_value)
            from .write_operations import transform_items_text_with_native_history

            return transform_items_text_with_native_history(
                text,
                [
                    {
                        "id": str(item_id),
                        "status": current_item.status,
                        "type": current_item.kind,
                        "title": current_item.title,
                        "set_details": details,
                    }
                ],
                id_key=key,
                source_revision=mutation.hash_text(text),
            )

        try:
            mutate_result = mutation.mutate_text(
                writable,
                transform,
                expected_hash=snapshot.content_hash,
                operation="web personal context expire",
            )
        except mutation.MutationConflict as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "expected_revision": exc.expected_hash,
                    "current_revision": exc.actual_hash,
                },
            )
        except (ValueError, mutation.MutationError) as exc:
            raise HTTPException(status_code=409, detail=str(exc))
        updated_items, diagnostics = parse_text(mutate_result.snapshot.text, id_key=key)
        raise_for_errors(diagnostics)
        updated = find_item_by_id(updated_items, item_id, key=key)
        return {
            "id": item_id,
            "state": "expired",
            "item": api_item(updated, writable, key),
            "source_revision": mutate_result.snapshot.content_hash,
        }

    @app.post("/api/personal-context/{item_id}/change")
    def change_personal_context(item_id, payload=Body(...)):
        """Record a real-world change: end the old record, start a new one.

        The old record keeps its historically-correct content and gains
        ``replaced_by:``; a new record captures the current state. Neither
        record is deleted, matching the existing correction lifecycle's
        history-preserving contract.
        """
        payload = payload if isinstance(payload, dict) else {}
        replacement_text = str(payload.get("replacement_text") or "").strip()
        if not replacement_text:
            raise HTTPException(status_code=400, detail="replacement_text is required.")
        valid_from = payload.get("valid_from") or None
        writable, snapshot, key, parsed_items, item, state = (
            _personal_context_review_target(item_id, payload, require_editable=True)
        )
        _reject_terminal_review_state(state, "replaced")

        new_details, _template_old_update = changed_details(
            item, parsed_items, config=app.state.config, valid_from=valid_from, key=key
        )
        new_id = (new_details.get(key) or [None])[0]
        new_line = item_to_line(
            Item(status="[ ]", kind="N", title=replacement_text, details=new_details)
        )

        def transform(text):
            current_items, current_diagnostics = parse_text(text, id_key=key)
            raise_for_errors(current_diagnostics)
            current_item = find_item_by_id(current_items, item_id, key=key)
            if current_item is None:
                raise mutation.MutationError(
                    "Personal Context item disappeared during review."
                )
            old_update = OrderedDict(
                (name, list(values)) for name, values in current_item.details.items()
            )
            old_update["replaced_by"] = [new_id]
            from .write_operations import transform_items_text_with_native_history

            updated = transform_items_text_with_native_history(
                text,
                [
                    {
                        "id": str(item_id),
                        "status": current_item.status,
                        "type": current_item.kind,
                        "title": current_item.title,
                        "set_details": old_update,
                    }
                ],
                id_key=key,
                source_revision=mutation.hash_text(text),
            )
            prefix = (
                ""
                if not updated or updated.endswith(("\n", "\r"))
                else snapshot.newline
            )
            return updated + prefix + new_line + snapshot.newline

        try:
            mutate_result = mutation.mutate_text(
                writable,
                transform,
                expected_hash=snapshot.content_hash,
                operation="web personal context change",
            )
        except mutation.MutationConflict as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "expected_revision": exc.expected_hash,
                    "current_revision": exc.actual_hash,
                },
            )
        except (ValueError, mutation.MutationError) as exc:
            raise HTTPException(status_code=409, detail=str(exc))
        updated_items, diagnostics = parse_text(mutate_result.snapshot.text, id_key=key)
        raise_for_errors(diagnostics)
        old_item = find_item_by_id(updated_items, item_id, key=key)
        new_item = find_item_by_id(updated_items, new_id, key=key) if new_id else None
        return {
            "id": item_id,
            "new_id": new_id,
            "old_item": api_item(old_item, writable, key) if old_item else None,
            "new_item": api_item(new_item, writable, key) if new_item else None,
            "source_revision": mutate_result.snapshot.content_hash,
        }

    @app.post("/api/personal-context/{item_id}/correct")
    def correct_personal_context(item_id, payload=Body(...)):
        """Correct a record that was wrong even for the time it described.

        Unlike ``change``, the old record is not modified: the new record
        alone carries ``corrects:<old-id>``, matching the existing Personal
        Memory correction lifecycle (``lifetxt memory correct``).
        """
        payload = payload if isinstance(payload, dict) else {}
        replacement_text = str(payload.get("replacement_text") or "").strip()
        if not replacement_text:
            raise HTTPException(status_code=400, detail="replacement_text is required.")
        writable, snapshot, key, parsed_items, item, state = (
            _personal_context_review_target(item_id, payload, require_editable=False)
        )
        _reject_terminal_review_state(state, "corrected")

        new_details = correction_details(
            item, parsed_items, config=app.state.config, key=key
        )
        new_id = (new_details.get(key) or [None])[0]
        new_line = item_to_line(
            Item(status="[ ]", kind="N", title=replacement_text, details=new_details)
        )

        def transform(text):
            prefix = "" if not text or text.endswith(("\n", "\r")) else snapshot.newline
            return text + prefix + new_line + snapshot.newline

        try:
            mutate_result = mutation.mutate_text(
                writable,
                transform,
                expected_hash=snapshot.content_hash,
                operation="web personal context correct",
            )
        except mutation.MutationConflict as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "expected_revision": exc.expected_hash,
                    "current_revision": exc.actual_hash,
                },
            )
        except (ValueError, mutation.MutationError) as exc:
            raise HTTPException(status_code=409, detail=str(exc))
        updated_items, diagnostics = parse_text(mutate_result.snapshot.text, id_key=key)
        raise_for_errors(diagnostics)
        old_item = find_item_by_id(updated_items, item_id, key=key)
        new_item = find_item_by_id(updated_items, new_id, key=key) if new_id else None
        return {
            "id": item_id,
            "new_id": new_id,
            "old_item": api_item(old_item, writable, key) if old_item else None,
            "new_item": api_item(new_item, writable, key) if new_item else None,
            "source_revision": mutate_result.snapshot.content_hash,
        }

    @app.post("/api/personal-context/preview")
    def preview_personal_context(payload=Body(...)):
        """Render bootstrap facts without assigning IDs or writing a file."""
        try:
            return personal_context_preview(payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))

    @app.get("/api/notes")
    def get_notes(
        date=None,
        offset=0,
        limit=5,
        sort="relevance",
        order="desc",
        text=None,
        area=None,
        saved_view=None,
    ):
        from .ordinary_notes import ordinary_notes_page

        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        try:
            from .read_scope import resolve_read_scope

            scoped, scope = resolve_read_scope(
                items, app.state.config, area=area, saved_view=saved_view
            )
            page = ordinary_notes_page(
                filter_items(scoped, text=text),
                date=date,
                offset=offset,
                limit=limit,
                sort=sort,
                order=order,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc)) from exc
        response = items_response(
            page.pop("items"),
            diagnostics,
            app.state.writable_path,
            id_key_from_config(app.state.config),
        )
        response.update(page)
        response["scope"] = scope
        return response

    @app.get("/api/items")
    def get_items(
        ordinary_notes=False,
        open_only=False,
        blocked=False,
        status=None,
        kind=None,
        type_value=Query(None, alias="type"),
        project=None,
        tag=None,
        tag_all=None,
        exclude_tag=None,
        user=None,
        team=None,
        person=None,
        owner=None,
        assignee=None,
        attendee=None,
        sender=None,
        recipient=None,
        text=None,
        q=None,
        fuzzy=False,
        after=None,
        before=None,
        sort="line",
        order="asc",
        limit=None,
    ):
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        range_start, range_end = parse_optional_time_range(after, before)
        open_only_flag = _bool_query(open_only)
        blocked_flag = _bool_query(blocked)
        kinds, include_ordinary_notes = _web_item_kind_filters(kind or type_value)
        filtered = filter_items(
            items,
            ordinary_notes=_bool_query(ordinary_notes),
            include_ordinary_notes=include_ordinary_notes,
            open_only=open_only_flag or blocked_flag,
            statuses=_csv_values(status),
            kinds=kinds,
            projects=_csv_values(project),
            tags=_csv_values(tag),
            tag_all=_csv_values(tag_all),
            exclude_tags=_csv_values(exclude_tag),
            users=_csv_values(user),
            persons=_csv_values(person),
            owners=_csv_values(owner),
            assignees=_csv_values(assignee),
            attendees=_csv_values(attendee),
            senders=_csv_values(sender),
            recipients=_csv_values(recipient),
            teams=_csv_values(team),
            text=text or q,
            range_start=range_start,
            range_end=range_end,
            user_aliases=config_user_aliases(app.state.config),
            team_members=config_team_members(app.state.config),
            team_aliases=config_team_aliases(app.state.config),
            tag_aliases=config_tag_aliases(app.state.config),
            fuzzy=_bool_query(fuzzy),
        )
        if blocked_flag:
            key = id_key_from_config(app.state.config)
            blocker_records = dependency_blocker_records(items, key=key)
            blocked_item_ids = set(
                r["blocked_id"] for r in blocker_records if r.get("blocked_id")
            )
            blocked_lines = set(
                r["blocked_line"]
                for r in blocker_records
                if r.get("blocked_line") is not None
            )
            filtered = [
                item
                for item in filtered
                if (
                    item.details.get(key)
                    and str(item.details[key][0]) in blocked_item_ids
                )
                or (item.line is not None and item.line in blocked_lines)
            ]
        filtered = sort_items(filtered, sort, order)
        filtered = limit_items(filtered, limit)
        return items_response(
            filtered,
            diagnostics,
            app.state.writable_path,
            id_key_from_config(app.state.config),
        )

    @app.get("/api/links")
    def get_links(
        item_id=Query(None, alias="id"),
        direction="both",
        relation=None,
        limit=None,
    ):
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        records = link_records(
            items,
            key=id_key_from_config(app.state.config),
            focus_id=item_id,
            direction=direction,
            relations=_csv_values(relation),
        )
        records = limit_items(records, limit)
        return links_response(records, diagnostics)

    @app.get("/api/complete")
    def get_complete(
        kind=Query(...),
        prefix="",
        limit=20,
    ):
        """Completion candidates for the browser, from the same source as the
        shell scripts and the TUI. Typing drives this, so an unreadable file
        yields the built-in candidates rather than an error."""
        try:
            requested = int(limit)
        except (TypeError, ValueError):
            requested = 20
        requested = max(1, min(requested, 200))

        if kind not in _COMPLETION_KINDS:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "UNKNOWN_KIND",
                    "message": "Unknown completion kind %r." % kind,
                    "detail": {"supported": list(_COMPLETION_KINDS)},
                },
            )

        try:
            items, _ = read_life_inputs(app.state.paths, app.state.config)
        except Exception:
            items = []
        return {
            "kind": kind,
            "prefix": prefix or "",
            "candidates": completion_candidates(
                kind, prefix or "", items=items, limit=requested
            ),
        }

    @app.post("/api/check-line")
    def check_line(payload=Body(...)):
        line = (
            payload.get("line", "") if isinstance(payload, dict) else str(payload or "")
        )
        if not str(line).strip():
            return {"ok": True, "item_count": 0, "diagnostics": []}
        text = str(line).rstrip("\n") + "\n"
        parsed_items, diagnostics = parse_text(text)
        has_error = any(d.severity == "error" for d in diagnostics)
        return {
            "ok": not has_error,
            "item_count": len(parsed_items),
            "diagnostics": diagnostics_to_output(diagnostics),
        }

    @app.post("/api/items/preview")
    def preview_items_batch(payload=Body(...)):
        from .batch_preview import PreviewInputError, context_message, preview_batch
        from .workspace_context_snapshot import WorkspaceContextUnavailable

        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail={"error": "TEXT_REQUIRED"})
        try:
            return preview_batch(
                payload.get("text"),
                app.state.paths,
                app.state.writable_path,
                app.state.config,
                app.state.read_only,
                api_item,
                startup_scope=preview_scope,
            )
        except PreviewInputError as exc:
            raise HTTPException(
                status_code=exc.status, detail={"error": exc.code}
            ) from None
        except WorkspaceContextUnavailable as exc:
            raise HTTPException(
                status_code=503,
                detail={
                    "error": "CONTEXT_UNAVAILABLE",
                    "reason": exc.reason,
                    "message": context_message(exc.reason),
                },
            ) from None
        except (RecursionError, UnicodeError):
            raise HTTPException(
                status_code=503,
                detail={"error": "CONTEXT_UNAVAILABLE", "reason": "review_unavailable"},
            ) from None

    @app.post("/api/items/parse")
    def parse_item_line(payload=Body(...)):
        line = (
            payload.get("line", "") if isinstance(payload, dict) else str(payload or "")
        )
        if not str(line).strip():
            return {"ok": True, "item_count": 0, "diagnostics": [], "items": []}
        text = str(line).rstrip("\n") + "\n"
        if len(text.encode("utf-8")) > 512 * 1024:
            raise HTTPException(
                status_code=413, detail="Preview input is limited to 512 KiB."
            )
        id_key = id_key_from_config(app.state.config)
        parse_result = parse_text(
            text,
            id_key=id_key,
            check_ids=False,
            check_references=False,
        )
        parsed_items, diagnostics = parse_result
        if parse_result.format_version_state == "unsupported":
            raise HTTPException(
                status_code=422,
                detail={
                    "error": "UNSUPPORTED_FORMAT",
                    "message": "Migrate the input to the current format before saving.",
                    "format_version": parse_result.format_version,
                    "current_format_version": FORMAT_VERSION,
                    "saved": 0,
                },
            )
        has_error = any(d.severity == "error" for d in diagnostics)
        response_items = []
        for item in parsed_items:
            data = api_item(item, None, id_key)
            data["source"] = None
            data["editable"] = False
            data["generated"] = False
            response_items.append(data)
        return {
            "ok": not has_error,
            "item_count": len(parsed_items),
            "items": response_items,
            "diagnostics": diagnostics_to_output(diagnostics),
        }

    @app.post("/api/items/batch", status_code=201)
    def create_items_batch(payload=Body(...)):
        """Validate and append a complete native batch in one CAS mutation."""
        if app.state.read_only or not app.state.writable_path:
            raise HTTPException(
                status_code=403,
                detail={
                    "error": "READ_ONLY",
                    "message": "No writable file configured.",
                },
            )
        if not isinstance(payload, dict) or not isinstance(payload.get("text"), str):
            raise HTTPException(status_code=400, detail="text is required.")
        text = payload["text"]
        if "context_token" in payload:
            from .batch_save import BatchSaveError, save_contextual_batch

            try:
                return save_contextual_batch(
                    payload,
                    app.state.paths,
                    app.state.writable_path,
                    app.state.config,
                    api_item,
                    startup_scope=preview_scope,
                )
            except BatchSaveError as exc:
                raise HTTPException(status_code=exc.status, detail=exc.detail) from None
        if len(text.encode("utf-8")) > 512 * 1024:
            raise HTTPException(
                status_code=413, detail="Batch input is limited to 512 KiB."
            )
        key = id_key_from_config(app.state.config)
        parse_result = parse_text(text, id_key=key)
        parsed, diagnostics = parse_result
        if parse_result.format_version_state == "unsupported":
            raise HTTPException(
                status_code=422,
                detail={
                    "error": "UNSUPPORTED_FORMAT",
                    "message": "Migrate the input to the current format before saving.",
                    "format_version": parse_result.format_version,
                    "current_format_version": FORMAT_VERSION,
                    "saved": 0,
                },
            )
        if len(parsed) > 500 or not parsed or _has_error(diagnostics):
            raise HTTPException(
                status_code=422,
                detail={
                    "error": "VALIDATION_ERROR",
                    "message": "Batch validation failed.",
                    "detail": diagnostics_to_output(diagnostics),
                    "count": len(parsed),
                    "saved": 0,
                },
            )
        snapshot = mutation.read_text_snapshot(
            app.state.writable_path, allow_missing=True
        )
        current, current_diagnostics = parse_text(snapshot.text, id_key=key)
        writable_format = format_version_report(snapshot.text)
        if writable_format["state"] == "unsupported":
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "UNSUPPORTED_FORMAT",
                    "message": writable_format["message"],
                    "format_version": writable_format["declared"],
                    "current_format_version": writable_format["current"],
                    "saved": 0,
                },
            )
        if _has_error(current_diagnostics):
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "VALIDATION_ERROR",
                    "message": "Writable file is invalid.",
                    "detail": diagnostics_to_output(current_diagnostics),
                    "saved": 0,
                },
            )
        workspace_items, _workspace_diagnostics = read_life_inputs(
            app.state.paths, app.state.config
        )
        existing_ids = collect_item_ids(workspace_items, key=key)
        existing_ids.update(collect_item_ids(current, key=key))
        batch_ids = set()
        for item in parsed:
            item_diags = validate_item(item)
            if _has_error(item_diags):
                raise HTTPException(
                    status_code=422,
                    detail={
                        "error": "VALIDATION_ERROR",
                        "message": "Batch item is invalid.",
                        "detail": diagnostics_to_output(item_diags),
                        "saved": 0,
                    },
                )
            values = item.details.get(key, [])
            for raw_value in values:
                value = str(raw_value)
                if value in existing_ids or value in batch_ids:
                    raise HTTPException(
                        status_code=422,
                        detail={
                            "error": "DUPLICATE_ID",
                            "message": "Duplicate item id: %s" % value,
                            "saved": 0,
                        },
                    )
                batch_ids.add(value)
        expected = payload.get("expected_source_revision") or payload.get(
            "expected_revision"
        )
        if not expected:
            raise HTTPException(
                status_code=428,
                detail={
                    "error": "REVISION_REQUIRED",
                    "message": "expected_source_revision is required.",
                    "current_revision": snapshot.content_hash,
                    "saved": 0,
                },
            )
        if expected != snapshot.content_hash:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "expected_revision": expected,
                    "current_revision": snapshot.content_hash,
                    "saved": 0,
                },
            )
        addition = "\n".join(item_to_line(item) for item in parsed) + "\n"
        try:
            result = mutation.write_text(
                app.state.writable_path,
                transform=lambda current_text: (
                    current_text
                    + (
                        "\n"
                        if current_text and not current_text.endswith(("\n", "\r"))
                        else ""
                    )
                    + addition
                ),
                expected_hash=snapshot.content_hash,
                operation="web batch create",
            )
        except mutation.MutationConflict as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "expected_revision": exc.expected_hash,
                    "current_revision": exc.actual_hash,
                    "saved": 0,
                },
            )
        return {
            "ok": True,
            "count": len(parsed),
            "saved": len(parsed),
            "source_revision": result.snapshot.content_hash,
            "items": [api_item(item, app.state.writable_path, key) for item in parsed],
        }

    @app.get("/api/items/export")
    def export_items(request: Request, response: Response):
        """Export the server-side filtered set, deliberately ignoring display limit."""
        params = dict(request.query_params)
        sort, order = params.get("sort", "line"), params.get("order", "asc")
        items, _diagnostics = read_life_inputs(app.state.paths, app.state.config)
        from .read_scope import resolve_read_scope

        try:
            items, _scope = resolve_read_scope(
                items,
                app.state.config,
                area=params.get("area"),
                saved_view=params.get("saved_view"),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        range_start, range_end = parse_optional_time_range(
            params.get("after"), params.get("before")
        )
        kinds, include_ordinary_notes = _web_item_kind_filters(
            params.get("kind") or params.get("type")
        )
        filtered = filter_items(
            items,
            text=params.get("text") or params.get("q"),
            include_ordinary_notes=include_ordinary_notes,
            ordinary_notes=_bool_query(params.get("ordinary_notes")),
            open_only=_bool_query(params.get("open_only")),
            statuses=_csv_values(params.get("status")),
            kinds=kinds,
            projects=_csv_values(params.get("project")),
            tags=_csv_values(params.get("tag")),
            tag_all=_csv_values(params.get("tag_all")),
            exclude_tags=_csv_values(params.get("exclude_tag")),
            users=_csv_values(params.get("user")),
            persons=_csv_values(params.get("person")),
            owners=_csv_values(params.get("owner")),
            assignees=_csv_values(params.get("assignee")),
            attendees=_csv_values(params.get("attendee")),
            senders=_csv_values(params.get("sender")),
            recipients=_csv_values(params.get("recipient")),
            teams=_csv_values(params.get("team")),
            range_start=range_start,
            range_end=range_end,
            user_aliases=config_user_aliases(app.state.config),
            team_members=config_team_members(app.state.config),
            team_aliases=config_team_aliases(app.state.config),
            tag_aliases=config_tag_aliases(app.state.config),
            fuzzy=_bool_query(params.get("fuzzy")),
        )
        # A Saved View owns its sort/order. UI calls export without explicit
        # sort parameters when the view is active, preserving the same row order.
        if not (
            params.get("saved_view") and "sort" not in params and "order" not in params
        ):
            filtered = sort_items(filtered, sort, order)
        body = "\n".join(
            (getattr(item, "source_text", None) or item_to_line(item))
            for item in filtered
        )
        if body:
            body += "\n"
        response.headers["Content-Disposition"] = (
            "attachment; filename=lifetxt-filtered-%s.txt"
            % timezone_today().isoformat()
        )
        response.headers["X-Lifetxt-Count"] = str(len(filtered))
        response.headers["Content-Type"] = "text/plain; charset=utf-8"
        return Response(
            content=body,
            media_type="text/plain",
            headers={
                "Content-Disposition": response.headers["Content-Disposition"],
                "X-Lifetxt-Count": str(len(filtered)),
            },
        )

    @app.get("/api/graph")
    def get_graph(
        root=Query(None),
        depth=Query(None),
        relations=Query(None),
        include_temporal=Query(None),
        temporal_window=Query(None),
    ):
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        id_key = id_key_from_config(app.state.config)
        records = link_records(items, key=id_key, relations=_csv_values(relations))
        nodes_map = {}
        edges = []
        for rec in records:
            src_id = rec["source_id"] or rec["source_location"]
            tgt_id = rec["target_id"]
            if src_id not in nodes_map:
                nodes_map[src_id] = {
                    "id": src_id,
                    "title": rec["source_title"],
                    "status": rec["source_status"],
                    "type": rec["source_type"],
                    "missing": False,
                }
            else:
                nodes_map[src_id]["missing"] = False
            if tgt_id and tgt_id not in nodes_map:
                nodes_map[tgt_id] = {
                    "id": tgt_id,
                    "title": rec.get("target_title", tgt_id),
                    "status": rec.get("target_status", ""),
                    "type": rec.get("target_type", ""),
                    "missing": rec.get("status") == "missing",
                }
            edges.append(
                {"source": src_id, "target": tgt_id, "relation": rec["relation"]}
            )
        nodes = list(nodes_map.values())
        if root:
            nodes, edges = _subgraph(nodes, edges, root, depth)
        if root and _bool_query(include_temporal):
            nodes, edges = _temporal_overlay_edges(
                nodes, edges, items, root, id_key, temporal_window
            )
        return {"nodes": nodes, "edges": edges}

    @app.get("/api/temporal-thread/{item_id}")
    def get_temporal_thread(
        item_id,
        depth=Query(None),
        nodes=Query(None),
        window=Query(None),
        limit=Query(None),
        stale_after=Query(None),
    ):
        from .temporal_thread import (
            DEFAULT_MAX_DEPTH,
            DEFAULT_MAX_NODES,
            DEFAULT_PAIR_LIMIT,
            DEFAULT_STALE_DAYS,
            DEFAULT_WINDOW_DAYS,
            temporal_thread,
        )

        items, _diagnostics = read_life_inputs(app.state.paths, app.state.config)
        key = id_key_from_config(app.state.config)
        try:
            target = find_item_by_id(items, item_id, key=key)
            if target is None:
                raise HTTPException(
                    status_code=404, detail=f"No item with id {item_id!r}."
                )
            result = temporal_thread(
                items,
                target,
                timezone_today(),
                key=key,
                max_depth=depth if depth is not None else DEFAULT_MAX_DEPTH,
                max_nodes=nodes if nodes is not None else DEFAULT_MAX_NODES,
                window_days=window if window is not None else DEFAULT_WINDOW_DAYS,
                temporal_limit=limit if limit is not None else DEFAULT_PAIR_LIMIT,
                stale_after_days=(
                    stale_after if stale_after is not None else DEFAULT_STALE_DAYS
                ),
            )
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return result

    @app.get("/api/native-timeline/{item_id}")
    def get_native_timeline(
        item_id,
        since=Query(None),
        until=Query(None),
        event=Query(None),
        limit=Query(None),
    ):
        from .native_timeline import DEFAULT_LIMIT, native_timeline

        items, _diagnostics = read_life_inputs(app.state.paths, app.state.config)
        key = id_key_from_config(app.state.config)
        target = find_item_by_id(items, item_id, key=key)
        if target is None:
            raise HTTPException(status_code=404, detail=f"No item with id {item_id!r}.")
        try:
            result = native_timeline(
                items,
                item_id,
                id_key=key,
                limit=limit if limit is not None else DEFAULT_LIMIT,
                since=since,
                until=until,
                event=event,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return result

    @app.get("/api/blockers")
    def get_blockers(
        item_id=Query(None, alias="id"),
        depth=Query(None),
    ):
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        key = id_key_from_config(app.state.config)
        if not item_id:
            raise HTTPException(
                status_code=422, detail="Query parameter 'id' is required."
            )
        focus = find_item_by_id(items, item_id, key=key)
        if focus is None:
            raise HTTPException(status_code=404, detail=f"No item with id {item_id!r}.")
        try:
            max_depth = max(1, min(int(depth), 10)) if depth is not None else 5
        except (TypeError, ValueError):
            max_depth = 5
        blocker_records = dependency_blocker_records(items, key=key)
        by_blocked_key = {}
        for rec in blocker_records:
            by_blocked_key.setdefault(rec["_blocked_item_key"], []).append(rec)
        chain = []
        visited = {id(focus)}
        frontier = [id(focus)]
        for level in range(1, max_depth + 1):
            next_frontier = []
            for item_key in frontier:
                for rec in by_blocked_key.get(item_key, []):
                    entry = {k: v for k, v in rec.items() if not k.startswith("_")}
                    entry["level"] = level
                    chain.append(entry)
                    blocker_key = rec["_blocker_item_key"]
                    if blocker_key not in visited:
                        visited.add(blocker_key)
                        next_frontier.append(blocker_key)
            if not next_frontier:
                break
            frontier = next_frontier
        return {
            "id": item_id,
            "blocked": any(entry["level"] == 1 for entry in chain),
            "count": len(chain),
            "chain": chain,
        }

    register_analytics_routes(app, read_life_inputs, _elapsed_to_minutes)
    register_git_routes(app)

    @app.get("/api/review")
    def get_review(
        start=Query(None, alias="from"),
        end=Query(None, alias="to"),
        week=False,
        month=None,
        project=None,
    ):
        from .review import build_review, resolve_review_range

        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        try:
            range_start, range_end = resolve_review_range(
                week=week, month=month, from_date=start, to_date=end
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return build_review(
            items,
            range_start,
            range_end,
            project=project,
            id_key=id_key_from_config(app.state.config),
        )

    @app.get("/api/temporal-review")
    def get_temporal_review(
        date=None,
        since=None,
        until=None,
        limit=100,
        project=None,
        area=None,
        saved_view=None,
    ):
        """Return the bounded, versioned Temporal Life Review projection."""
        from .temporal_review import build_temporal_review
        from .timezone_policy import current_timezone_name

        if date and (since or until):
            raise HTTPException(
                status_code=400,
                detail="Use date or since/until, not both.",
            )
        try:
            limit = max(1, min(int(limit), 500))
            if date:
                since, until = date, date
            if not since:
                raise ValueError("Temporal review requires date or since.")
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        from .read_scope import resolve_temporal_read_scope

        try:
            id_key = id_key_from_config(app.state.config)
            items, scope = resolve_temporal_read_scope(
                items, app.state.config, area=area, saved_view=saved_view, id_key=id_key
            )
            result = build_temporal_review(
                items,
                since=since,
                until=until,
                limit=limit,
                project=project,
                id_key=id_key,
                timezone_name=current_timezone_name(),
            )
            result["scope"] = scope
            return result
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))

    @app.get("/api/priority-matrix")
    def get_priority_matrix(area=None, saved_view=None, include_items: bool = False):
        """Read active-task matrix groups through the shared classifier."""
        from .priority_matrix import QUADRANTS, classify_item, matrix_rows
        from .read_scope import resolve_read_scope
        from .timezone_policy import current_timezone_name, now as timezone_now

        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        try:
            items, _ = resolve_read_scope(
                items, app.state.config, area=area, saved_view=saved_view
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc)) from exc
        evaluated_at = timezone_now()
        metadata = {
            "evaluated_at": evaluated_at.isoformat(timespec="seconds"),
            "timezone": current_timezone_name(),
        }
        if include_items:
            # Desk needs the regular item identity and editability for its detail dialog.
            id_key = id_key_from_config(app.state.config)
            return {
                **metadata,
                "items": [
                    {
                        **api_item(item, app.state.writable_path, id_key),
                        **classification,
                    }
                    for item in items
                    if (classification := classify_item(item, evaluated_at)) is not None
                ],
            }
        groups = matrix_rows(items, evaluated_at, include_priority=True)
        return {
            **metadata,
            "counts": {name: len(groups[name]) for name in QUADRANTS},
            "groups": groups,
        }

    @app.get("/api/agenda")
    def get_agenda(
        start=Query(None, alias="from"),
        end=Query(None, alias="to"),
        around=None,
        window="1h",
        open_only=False,
        status=None,
        kind=None,
        type_value=Query(None, alias="type"),
        project=None,
        tag=None,
        tag_all=None,
        exclude_tag=None,
        user=None,
        team=None,
        person=None,
        owner=None,
        assignee=None,
        attendee=None,
        sender=None,
        recipient=None,
        text=None,
        q=None,
        limit=None,
        blocked=None,
        area=None,
        saved_view=None,
    ):
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        from .read_scope import resolve_read_scope

        items, scope = resolve_read_scope(
            items, app.state.config, area=area, saved_view=saved_view
        )
        range_start, range_end = parse_agenda_range(start, end, around, window)
        key = id_key_from_config(app.state.config)
        records = agenda_records(items, range_start, range_end, key=key)
        record_items = []
        for record in records:
            item = Item(
                record["status"],
                record["type"],
                record["title"],
                record["details"],
                record.get("line"),
                record.get("text"),
            )
            item.source = record.get("source")
            record_items.append((record, item))
        filtered_items = filter_items(
            [entry[1] for entry in record_items],
            open_only=_bool_query(open_only),
            statuses=_csv_values(status),
            kinds=_csv_values(kind or type_value),
            projects=_csv_values(project),
            tags=_csv_values(tag),
            tag_all=_csv_values(tag_all),
            exclude_tags=_csv_values(exclude_tag),
            users=_csv_values(user),
            persons=_csv_values(person),
            owners=_csv_values(owner),
            assignees=_csv_values(assignee),
            attendees=_csv_values(attendee),
            senders=_csv_values(sender),
            recipients=_csv_values(recipient),
            teams=_csv_values(team),
            text=text or q,
            user_aliases=config_user_aliases(app.state.config),
            team_members=config_team_members(app.state.config),
            team_aliases=config_team_aliases(app.state.config),
            tag_aliases=config_tag_aliases(app.state.config),
        )
        filtered_ids = set(id(item) for item in filtered_items)
        filtered_records = [
            record for record, item in record_items if id(item) in filtered_ids
        ]
        for record in filtered_records:
            record["blocked_by"] = [
                {
                    field: entry[field]
                    for field in (
                        "id",
                        "title",
                        "status",
                        "relation",
                        "condition_state",
                        "required_statuses",
                    )
                    if field in entry
                }
                for entry in record.get("blocked_by", [])
            ]
        blocked_mode = _blocked_query_mode(blocked)
        if blocked_mode in ("only", "true", "1"):
            filtered_records = [r for r in filtered_records if r["blocked"]]
        elif blocked_mode in ("hide", "none"):
            filtered_records = [r for r in filtered_records if not r["blocked"]]
        filtered_records = limit_items(filtered_records, limit)
        return {
            "count": len(filtered_records),
            "records": filtered_records,
            "scope": scope,
        }

    @app.get("/api/status")
    def get_status(person=None, active=False):
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        active_only = _bool_query(active)
        records = latest_status_records(items, person=person, active_only=active_only)
        return {"count": len(records), "records": records}

    @app.get("/api/daily-flow")
    def get_daily_flow_route(
        response: Response,
        selected_date: str = Query(..., alias="date", max_length=10),
        day_start: str = Query(..., max_length=5),
        day_end: str = Query(..., max_length=5),
        area: str = Query(None, max_length=256),
        saved_view: str = Query(None, max_length=256),
    ):
        """Opt-in, unsaved Daily Flow Lite; canonical daily-flow-lite-v1 JSON."""
        from .daily_flow_web import daily_flow_response

        response.headers["Cache-Control"] = "no-store"
        try:
            return daily_flow_response(
                app.state.paths,
                app.state.config,
                date=selected_date,
                day_start=day_start,
                day_end=day_end,
                area=area,
                saved_view=saved_view,
            )
        except ValueError:
            # Scope/config errors can contain authored data or source paths.
            raise HTTPException(
                status_code=400,
                detail="Invalid Daily Flow date, window, timezone or candidate scope.",
                headers={"Cache-Control": "no-store"},
            ) from None

    @app.get("/api/freebusy")
    def get_freebusy_route(
        response: Response,
        selected_date: str = Query(..., alias="date", max_length=10),
        day_start: str = Query("00:00", max_length=5),
        day_end: str = Query("23:59", max_length=5),
    ):
        """Read-only free/busy for one day (all-day items never block time)."""
        import datetime as _dt

        from .freebusy import compute_freebusy

        response.headers["Cache-Control"] = "no-store"
        try:
            day = _dt.date.fromisoformat(selected_date)
            start_t = _dt.time.fromisoformat(day_start)
            end_t = _dt.time.fromisoformat(day_end)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date or window.")
        if end_t <= start_t:
            raise HTTPException(status_code=400, detail="Invalid date or window.")
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        return compute_freebusy(
            items,
            _dt.datetime.combine(day, _dt.time.min),
            _dt.datetime.combine(day + _dt.timedelta(days=1), _dt.time.min),
            day_window=(start_t, end_t),
        )

    @app.get("/api/command-center")
    def get_command_center_route(
        horizon=None,
        person=None,
        mode="today",
        saved_view=None,
        area=None,
        selected_date=Query(None, alias="date"),
    ):
        """The canonical Daily Command Center, unchanged from CLI/MCP.

        Delegates entirely to :func:`lifetxt.command_center.command_center`;
        this route only reads input, resolves query parameters, and returns
        the same object shape CLI ``today`` and MCP ``get_command_center``
        already produce. ``saved_view``/``area`` reuse
        :func:`lifetxt.command_center.scoped_items` unmodified -- the same
        personalization scope ``lifetxt today --saved-view``/``--area``
        already apply -- so Web/CLI/MCP agree on what a scoped Today means.
        """
        from .command_center import command_center, scoped_items

        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        horizon_days = 3
        if horizon is not None and str(horizon) != "":
            try:
                horizon_days = int(horizon)
            except (TypeError, ValueError):
                raise HTTPException(
                    status_code=400,
                    detail=error_detail(
                        ValueError("horizon must be an integer number of days.")
                    ),
                )
        if saved_view or area:
            try:
                items = scoped_items(
                    items, app.state.config, saved_view=saved_view, area=area
                )
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=error_detail(exc))
        reference_date = timezone_today()
        if selected_date is not None and str(selected_date).strip():
            try:
                date_text = str(selected_date).strip()
                reference_date = datetime.strptime(date_text, "%Y-%m-%d").date()
                if reference_date.isoformat() != date_text:
                    raise ValueError
            except ValueError:
                raise HTTPException(status_code=400, detail="date must use YYYY-MM-DD.")
        return command_center(
            items,
            app.state.config,
            reference_date,
            horizon_days=horizon_days,
            person=person,
            mode=str(mode or "today"),
        )

    @app.get("/api/display/v1/image.pbm")
    def get_display_image(request: Request):
        """Return a bounded server-rendered monochrome PBM for small clients."""
        from .display_image import (
            DisplayRenderBusy,
            DisplayRendererUnavailable,
            render_pbm,
            validate_geometry,
        )
        from .display_settings import resolve_display_settings
        from .display_snapshot import build_display_snapshot
        from .read_scope import resolve_read_scope
        from .timezone_policy import current_timezone_name, now as timezone_now

        params = request.query_params
        try:
            width, height, margin = validate_geometry(
                params.get("width"), params.get("height"), params.get("margin", "8")
            )
            for key in ("area", "saved_view"):
                if len(params.get(key, "")) > 256:
                    raise ValueError("display image scope is too long.")
            options = {
                key: params[key]
                for key in ("show", "title", "limit", "horizon")
                if key in params
            }
            settings = resolve_display_settings(app.state.config, options)
            requested_language = params.get("lang")
            configured_language = _configured_web_language(
                (app.state.config or {}).get("web") or {}
            )
            language = (requested_language or configured_language or "en").lower()
            if language not in ("en", "ja"):
                raise ValueError("language must be en or ja.")
        except (TypeError, ValueError, OverflowError):
            return JSONResponse(
                {
                    "error": "INVALID_DISPLAY_IMAGE_REQUEST",
                    "message": "Invalid display image options.",
                },
                status_code=400,
                headers={"Cache-Control": "no-store"},
            )

        try:
            items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        except (OSError, UnicodeError, ValueError):
            return JSONResponse(
                {
                    "error": "DISPLAY_UNAVAILABLE",
                    "message": "Display data is unavailable.",
                },
                status_code=503,
                headers={"Cache-Control": "no-store"},
            )
        if _has_error(diagnostics):
            return JSONResponse(
                {
                    "error": "DISPLAY_UNAVAILABLE",
                    "message": "Display data is unavailable.",
                },
                status_code=503,
                headers={"Cache-Control": "no-store"},
            )

        try:
            items, scope = resolve_read_scope(
                items,
                app.state.config,
                area=params.get("area"),
                saved_view=params.get("saved_view"),
            )
            timezone_name = current_timezone_name()
            evaluated_at = timezone_now(timezone_name)
            snapshot = build_display_snapshot(
                items,
                app.state.config,
                evaluated_at,
                timezone_name,
                horizon_days=settings["horizon_days"],
                task_limit=settings["task_limit"],
                scope=scope,
            )
        except (TypeError, ValueError):
            return JSONResponse(
                {
                    "error": "DISPLAY_REQUEST_REJECTED",
                    "message": "Display request could not be evaluated.",
                },
                status_code=400,
                headers={"Cache-Control": "no-store"},
            )

        etag_data = {
            "revision": snapshot["revision"],
            "width": width,
            "height": height,
            "margin": margin,
            "language": language,
            "title": settings["title"],
            "elements": settings["elements"],
            "task_limit": settings["task_limit"],
            "horizon_days": settings["horizon_days"],
        }
        if {"clock", "updated"}.intersection(settings["elements"]):
            etag_data["evaluated_minute"] = snapshot["evaluated_at"][:16]
        etag = (
            '"display-image-v1-%s"'
            % hashlib.sha256(
                json.dumps(
                    etag_data, ensure_ascii=False, sort_keys=True, separators=(",", ":")
                ).encode("utf-8")
            ).hexdigest()
        )
        headers = {
            "ETag": etag,
            "Cache-Control": "private, no-cache",
            "Vary": "Authorization, Cookie",
        }
        if _display_etag_matches(request.headers.get("if-none-match", ""), etag):
            return Response(status_code=304, headers=headers)

        try:
            content = render_pbm(
                snapshot,
                settings,
                width,
                height,
                margin=margin,
                language=language,
            )
        except DisplayRenderBusy:
            return JSONResponse(
                {
                    "error": "DISPLAY_IMAGE_BUSY",
                    "message": "Image rendering is temporarily busy.",
                },
                status_code=503,
                headers={"Cache-Control": "no-store", "Retry-After": "1"},
            )
        except DisplayRendererUnavailable:
            return JSONResponse(
                {
                    "error": "DISPLAY_IMAGE_UNAVAILABLE",
                    "message": "The display image renderer is unavailable.",
                },
                status_code=503,
                headers={"Cache-Control": "no-store"},
            )
        return Response(
            content=content, media_type="image/x-portable-bitmap", headers=headers
        )

    @app.get("/api/display/v1/snapshot")
    def get_display_snapshot(
        request: Request,
        area=Query(None, max_length=256),
        saved_view=Query(None, max_length=256),
        limit=None,
        horizon=None,
    ):
        """Return a bounded read-only projection for always-on display clients."""
        from .display_snapshot import build_display_snapshot
        from .display_settings import resolve_display_settings
        from .read_scope import resolve_read_scope
        from .timezone_policy import current_timezone_name, now as timezone_now

        try:
            options = {
                key: request.query_params[key]
                for key in ("limit", "horizon")
                if key in request.query_params
            }
            settings = resolve_display_settings(app.state.config, options)
            task_limit = settings["task_limit"]
            horizon_days = settings["horizon_days"]
        except (TypeError, ValueError, OverflowError):
            return JSONResponse(
                {
                    "error": "INVALID_DISPLAY_REQUEST",
                    "message": "Invalid display settings.",
                },
                status_code=400,
                headers={"Cache-Control": "no-store"},
            )

        try:
            items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        except (OSError, UnicodeError, ValueError):
            return JSONResponse(
                {
                    "error": "DISPLAY_UNAVAILABLE",
                    "message": "Display data is unavailable.",
                },
                status_code=503,
                headers={"Cache-Control": "no-store"},
            )
        if _has_error(diagnostics):
            return JSONResponse(
                {
                    "error": "DISPLAY_UNAVAILABLE",
                    "message": "Display data is unavailable.",
                },
                status_code=503,
                headers={"Cache-Control": "no-store"},
            )
        try:
            items, scope = resolve_read_scope(
                items, app.state.config, area=area, saved_view=saved_view
            )
            timezone_name = current_timezone_name()
            evaluated_at = timezone_now(timezone_name)
            payload = build_display_snapshot(
                items,
                app.state.config,
                evaluated_at,
                timezone_name,
                horizon_days=horizon_days,
                task_limit=task_limit,
                scope=scope,
            )
        except (TypeError, ValueError):
            return JSONResponse(
                {
                    "error": "DISPLAY_REQUEST_REJECTED",
                    "message": "Display request could not be evaluated.",
                },
                status_code=400,
                headers={"Cache-Control": "no-store"},
            )
        return JSONResponse(payload, headers={"Cache-Control": "private, no-store"})

    @app.get("/api/saved-views")
    def get_saved_views():
        """List every configured saved view.

        Delegates entirely to :func:`lifetxt.saved_views.list_saved_views`;
        no query grammar is duplicated here.
        """
        from .saved_views import list_saved_views

        return {"views": list_saved_views(app.state.config)}

    @app.get("/api/saved-views/{name}")
    def get_saved_view_run(name):
        """Run one saved view.

        Delegates entirely to
        :func:`lifetxt.saved_views.run_saved_view`, the same path CLI
        ``view run`` uses. Returns the same ``count``/``items`` shape as
        ``GET /api/items``. An unknown view name is a 404; a malformed
        saved query is a 400, in both cases naming the query engine's own
        diagnostic rather than a route-local message.
        """
        from .saved_views import run_saved_view

        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        try:
            filtered, query_diagnostics = run_saved_view(items, app.state.config, name)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=error_detail(exc))
        errors = [d for d in query_diagnostics if d.get("severity") == "error"]
        if errors:
            raise HTTPException(status_code=400, detail=errors[0]["message"])
        id_key = id_key_from_config(app.state.config)
        return {
            "count": len(filtered),
            "items": [
                api_item(item, app.state.writable_path, id_key) for item in filtered
            ],
            "query_diagnostics": query_diagnostics,
        }

    @app.get("/api/areas")
    def get_areas_route():
        """List every area with progress.

        Delegates entirely to :func:`lifetxt.areas.area_list`; no
        area-grouping logic is duplicated here.
        """
        from .areas import area_list

        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        return {"areas": area_list(items, app.state.config)}

    @app.get("/api/areas/{name}")
    def get_area_detail(name):
        """One area's projects and open work.

        Delegates entirely to :func:`lifetxt.areas.area_show`. An unknown
        area name is a 404 naming the engine's own error message.
        """
        from .areas import area_show

        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        try:
            return area_show(items, app.state.config, name)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=error_detail(exc))

    @app.get("/api/notifications")
    def get_notifications(recipient=None, lookahead=None, grace=None, limit=None):
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        notification_config = config_section(app.state.config, "notifications")
        records = notification_records(
            items,
            recipient=recipient or config_notification_recipient(app.state.config),
            lookahead=lookahead or notification_config.get("lookahead") or "0m",
            grace=grace or notification_config.get("grace") or "2m",
        )
        records = limit_items(records, limit)
        return {"count": len(records), "records": records}

    @app.get("/api/messages")
    def get_messages(
        open_only=False,
        status=None,
        sender=None,
        recipient=None,
        project=None,
        tag=None,
        tag_all=None,
        exclude_tag=None,
        user=None,
        team=None,
        text=None,
        q=None,
        after=None,
        before=None,
        sort="time",
        order="asc",
        limit=None,
    ):
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        range_start, range_end = parse_optional_time_range(after, before)
        filtered = filter_items(
            items,
            open_only=_bool_query(open_only),
            statuses=_csv_values(status),
            kinds=("M",),
            projects=_csv_values(project),
            tags=_csv_values(tag),
            tag_all=_csv_values(tag_all),
            exclude_tags=_csv_values(exclude_tag),
            users=_csv_values(user),
            senders=_csv_values(sender),
            recipients=_csv_values(recipient),
            teams=_csv_values(team),
            text=text or q,
            range_start=range_start,
            range_end=range_end,
            user_aliases=config_user_aliases(app.state.config),
            team_members=config_team_members(app.state.config),
            team_aliases=config_team_aliases(app.state.config),
            tag_aliases=config_tag_aliases(app.state.config),
        )
        filtered = sort_items(filtered, sort, order)
        filtered = limit_items(filtered, limit)
        return items_response(
            filtered,
            diagnostics,
            app.state.writable_path,
            id_key_from_config(app.state.config),
        )

    @app.get("/api/messages/id/{message_id}")
    def get_message_by_id(message_id):
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        try:
            item = find_item_by_id(
                items,
                message_id,
                kind="M",
                key=id_key_from_config(app.state.config),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        if item is None:
            raise HTTPException(
                status_code=404, detail="Message id:%s was not found." % message_id
            )
        return {
            "item": api_item(
                item,
                app.state.writable_path,
                id_key_from_config(app.state.config),
            )
        }

    @app.put("/api/messages/id/{message_id}")
    def update_message_by_id(message_id, payload=Body(...)):
        try:
            item = update_item_by_id_in_file(
                app.state.writable_path,
                message_id,
                payload,
                kind="M",
                key=id_key_from_config(app.state.config),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return {
            "id": message_id,
            "item": api_item(
                item,
                app.state.writable_path,
                id_key_from_config(app.state.config),
            ),
        }

    @app.delete("/api/messages/id/{message_id}")
    def delete_message_by_id(message_id):
        try:
            deleted = delete_item_by_id_from_file(
                app.state.writable_path,
                message_id,
                kind="M",
                key=id_key_from_config(app.state.config),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return {"id": message_id, "deleted": deleted}

    @app.post("/api/messages/id/{message_id}/ack")
    def ack_message_by_id(message_id, payload=Body(None)):
        try:
            item = ack_message_in_file(
                app.state.writable_path,
                message_id,
                payload,
                key=id_key_from_config(app.state.config),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return {
            "id": message_id,
            "item": api_item(
                item,
                app.state.writable_path,
                id_key_from_config(app.state.config),
            ),
        }

    @app.post("/api/messages/id/{message_id}/snooze")
    def snooze_message_by_id(message_id, payload=Body(None)):
        try:
            item = snooze_message_in_file(
                app.state.writable_path,
                message_id,
                payload,
                app.state.config,
                key=id_key_from_config(app.state.config),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return {
            "id": message_id,
            "item": api_item(
                item,
                app.state.writable_path,
                id_key_from_config(app.state.config),
            ),
        }

    @app.get("/api/messages/thread/{thread_id}")
    def get_message_thread(thread_id, limit=None):
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        thread = []
        for item in items:
            if item.kind != "M":
                continue
            item_id_key = id_key_from_config(app.state.config)
            if thread_id in item.details.get(
                item_id_key, []
            ) or thread_id in item.details.get("parent", []):
                thread.append(item)
        thread = sort_items(thread, "time", "asc")
        thread = limit_items(thread, limit)
        return items_response(
            thread,
            diagnostics,
            app.state.writable_path,
            id_key_from_config(app.state.config),
        )

    @app.post("/api/messages/id/{message_id}/reply", status_code=201)
    def reply_to_message(message_id, payload=Body(...)):
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        try:
            original = find_item_by_id(
                items,
                message_id,
                kind="M",
                key=id_key_from_config(app.state.config),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        if original is None:
            raise HTTPException(
                status_code=404, detail="Message id:%s was not found." % message_id
            )
        try:
            item = message_reply_from_payload(
                original, message_id, payload, app.state.config
            )
            assign_auto_id_from_paths(
                item,
                app.state.config,
                auto_id_paths(app.state.paths, app.state.writable_path),
            )
            line = append_item_to_file(app.state.writable_path, item)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return {
            "line": line,
            "item": api_item(
                item,
                app.state.writable_path,
                id_key_from_config(app.state.config),
            ),
        }

    @app.post("/api/messages", status_code=201)
    def create_message(payload=Body(...)):
        try:
            item = message_item_from_payload(payload, app.state.config)
            assign_auto_id_from_paths(
                item,
                app.state.config,
                auto_id_paths(app.state.paths, app.state.writable_path),
            )
            line = append_item_to_file(app.state.writable_path, item)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return {
            "line": line,
            "item": api_item(
                item,
                app.state.writable_path,
                id_key_from_config(app.state.config),
            ),
        }

    @app.get("/api/commands")
    def get_commands():
        """The slash-command catalog, shared with the TUI.

        Names, aliases, usage, and summaries come from `lifetxt.tui_app` so a
        command means the same thing in the terminal and the browser. The
        `web` flag says whether the browser implements it; commands that only
        make sense at a terminal are listed but marked unsupported so the
        palette can explain rather than silently omit them.
        """
        from .tui_app import COMMANDS

        rows = []
        for command in COMMANDS:
            rows.append(
                {
                    "name": command.name,
                    "alias": command.alias or "",
                    "usage": command.usage,
                    "summary": command.summary,
                    "web": command.name in WEB_COMMANDS,
                    "note": WEB_COMMAND_NOTES.get(command.name, ""),
                }
            )
        return {"count": len(rows), "commands": rows}

    @app.get("/api/timer")
    def get_timer():
        from . import timer as timer_module

        return timer_module.timer_status_data(
            config=app.state.config, paths=app.state.paths
        )

    @app.post("/api/timer")
    def post_timer(response: Response, payload=Body(...)):
        """Drive the shared timer with explicit state and item revisions."""
        from . import timer as timer_module
        from .mutation import MutationConflict

        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Body must be a JSON object.")
        action = str(payload.get("action") or "").strip().lower()
        if action not in ("start", "stop", "pause", "resume", "cancel"):
            raise HTTPException(
                status_code=400,
                detail="action must be start, stop, pause, resume, or cancel.",
            )
        required = getattr(app.state, "revision_mode", "observe") == "required"
        timer_revision = payload.get("timer_revision")
        item_revision = payload.get("item_revision")
        needs_item = action in ("start", "stop")
        missing = []
        if timer_revision in (None, ""):
            missing.append("timer_revision")
        if needs_item and item_revision in (None, ""):
            missing.append("item_revision")
        if required and missing:
            raise HTTPException(
                status_code=428,
                detail={
                    "error": "PRECONDITION_REQUIRED",
                    "message": "Timer writes require revisions for every touched target.",
                    "missing": missing,
                },
            )
        if missing:
            response.headers["X-Lifetxt-Legacy-Revision-Fallback"] = "used"
            response.headers["Deprecation"] = "true"

        try:
            if action == "start":
                item_id = str(payload.get("id") or "").strip()
                if not item_id:
                    raise HTTPException(
                        status_code=400, detail="id is required to start a timer."
                    )
                result = timer_module.start_timer_transaction(
                    app.state.writable_path,
                    item_id,
                    note=payload.get("note"),
                    config=app.state.config,
                    expected_item_revision=item_revision,
                    expected_timer_revision=timer_revision,
                    require_revisions=required,
                )
                result["elapsed_written"] = False
                return result
            if action == "stop":
                result = timer_module.stop_timer_transaction(
                    config=app.state.config,
                    expected_item_revision=item_revision,
                    expected_timer_revision=timer_revision,
                    require_revisions=required,
                )
                result["elapsed_written"] = True
                return result
            if action == "pause":
                return timer_module.pause_timer_transaction(
                    config=app.state.config,
                    expected_timer_revision=timer_revision,
                    require_revision=required,
                )
            if action == "resume":
                return timer_module.resume_timer_transaction(
                    config=app.state.config,
                    expected_timer_revision=timer_revision,
                    require_revision=required,
                )
            result = timer_module.cancel_timer_transaction(
                config=app.state.config,
                expected_timer_revision=timer_revision,
                require_revision=required,
            )
            if not result.get("canceled"):
                raise HTTPException(status_code=409, detail="No running timer.")
            result["elapsed_written"] = False
            return result
        except MutationConflict as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "path": exc.path,
                    "expected_revision": exc.expected_hash,
                    "current_revision": exc.actual_hash,
                    "operation": exc.operation,
                },
            )
        except ValueError as exc:
            message = error_detail(exc)
            status = (
                409
                if "already running" in message or "No running timer" in message
                else 400
            )
            raise HTTPException(status_code=status, detail=message)

    @app.get("/api/work-session")
    def get_work_session():
        from . import timer as timer_module

        return timer_module.timer_status_data(
            config=app.state.config, paths=app.state.paths
        )

    @app.post("/api/work-session")
    def mutate_work_session(response: Response, payload=Body(...)):
        from .mutation import MutationConflict
        from .work_session import start_work_transaction, stop_work_transaction

        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Body must be a JSON object.")
        action = str(payload.get("action") or "").strip().lower()
        if action not in ("start", "stop"):
            raise HTTPException(status_code=400, detail="action must be start or stop.")
        required = getattr(app.state, "revision_mode", "observe") == "required"
        item_revision = payload.get("item_revision")
        timer_revision = payload.get("timer_revision")
        missing = [
            name
            for name, value in (
                ("item_revision", item_revision),
                ("timer_revision", timer_revision),
            )
            if value in (None, "")
        ]
        if required and missing:
            raise HTTPException(
                status_code=428,
                detail={
                    "error": "PRECONDITION_REQUIRED",
                    "message": "Work-session writes require item and timer revisions.",
                    "missing": missing,
                },
            )
        if missing:
            response.headers["X-Lifetxt-Legacy-Revision-Fallback"] = "used"
            response.headers["Deprecation"] = "true"
        try:
            if action == "start":
                item_id = str(payload.get("id") or "").strip()
                if not item_id:
                    raise ValueError("id is required to start work.")
                return start_work_transaction(
                    app.state.writable_path,
                    item_id,
                    state=payload.get("state") or "busy",
                    use_timer=not bool(payload.get("no_timer")),
                    use_presence=not bool(payload.get("no_presence")),
                    config=app.state.config,
                    expected_item_revision=item_revision,
                    expected_timer_revision=timer_revision,
                    require_revisions=required,
                )
            return stop_work_transaction(
                path=payload.get("path"),
                done=bool(payload.get("done")),
                close_presence=not bool(payload.get("no_presence")),
                config=app.state.config,
                expected_item_revision=item_revision,
                expected_timer_revision=timer_revision,
                require_revisions=required,
            )
        except MutationConflict as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "path": exc.path,
                    "expected_revision": exc.expected_hash,
                    "current_revision": exc.actual_hash,
                    "operation": exc.operation,
                },
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))

    @app.get("/api/attachments/state")
    def get_attachment_state(path: str = Query(...)):
        from .attachment_transactions import attachment_state

        try:
            return attachment_state(
                app.state.writable_path, path, config=app.state.config
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))

    @app.post("/api/attachments")
    def mutate_attachment(response: Response, payload=Body(...)):
        import base64
        from .attachment_transactions import (
            delete_attachment,
            put_attachment,
            reference_attachment,
        )
        from .mutation import MutationConflict

        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Body must be a JSON object.")
        action = str(payload.get("action") or "").strip().lower()
        if action not in ("put", "reference", "delete"):
            raise HTTPException(
                status_code=400, detail="action must be put, reference, or delete."
            )
        item_id = str(payload.get("id") or "").strip()
        stored_path = str(payload.get("path") or "").strip()
        if not item_id or not stored_path:
            raise HTTPException(status_code=400, detail="id and path are required.")
        required = getattr(app.state, "revision_mode", "observe") == "required"
        item_revision = payload.get("item_revision")
        attachment_revision = payload.get("attachment_revision")
        missing = []
        if item_revision in (None, ""):
            missing.append("item_revision")
        if attachment_revision in (None, ""):
            missing.append("attachment_revision")
        if required and missing:
            raise HTTPException(
                status_code=428,
                detail={
                    "error": "PRECONDITION_REQUIRED",
                    "message": "Attachment writes require revisions for every touched target.",
                    "missing": missing,
                },
            )
        if missing:
            response.headers["X-Lifetxt-Legacy-Revision-Fallback"] = "used"
            response.headers["Deprecation"] = "true"
        try:
            common = dict(
                item_revision=item_revision,
                attachment_expected_revision=attachment_revision,
                config=app.state.config,
                require_revisions=required,
            )
            if action == "reference":
                return reference_attachment(
                    app.state.writable_path, item_id, stored_path, **common
                )
            if action == "delete":
                return delete_attachment(
                    app.state.writable_path, item_id, stored_path, **common
                )
            encoded = payload.get("content_base64")
            text = payload.get("content_text")
            if encoded not in (None, "") and text not in (None, ""):
                raise ValueError("Use only one of content_base64 or content_text.")
            if encoded not in (None, ""):
                try:
                    data = base64.b64decode(str(encoded), validate=True)
                except Exception as exc:
                    raise ValueError("Invalid content_base64: %s" % exc)
            elif text is not None:
                data = str(text).encode("utf-8")
            else:
                raise ValueError("put requires content_base64 or content_text.")
            return put_attachment(
                app.state.writable_path,
                item_id,
                stored_path,
                data,
                allow_executable=bool(payload.get("allow_executable")),
                **common,
            )
        except MutationConflict as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONFLICT",
                    "path": exc.path,
                    "expected_revision": exc.expected_hash,
                    "current_revision": exc.actual_hash,
                    "operation": exc.operation,
                },
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))

    @app.post("/api/status", status_code=201)
    def set_status(response: Response, payload=Body(...)):
        """Record a presence status, closing the previously open one.

        One request performs the whole transition so a client cannot leave two
        records looking current.
        """
        from .presence import status_transition
        from .surface_runtime import active_transaction, conflict_payload

        response.headers["Cache-Control"] = "no-store"
        if app.state.read_only or not app.state.writable_path:
            raise HTTPException(
                status_code=403,
                detail={"error": "READ_ONLY", "message": "Web mode is read-only."},
            )

        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Body must be a JSON object.")
        state_value = payload.get("state")
        close_only = bool(payload.get("end"))
        if not close_only and not state_value:
            raise HTTPException(
                status_code=400,
                detail='state is required, or pass {"end": true} to close the current status.',
            )

        details = {}
        for key in ("note", "project", "service", "visibility"):
            value = payload.get(key)
            if value:
                details[key] = [str(value)]

        path = app.state.writable_path
        transaction = active_transaction()
        if transaction is not None and not transaction.matches(path):
            transaction = None
        result = None

        def transform(text):
            nonlocal result
            result = status_transition(
                text,
                state=state_value,
                title=payload.get("title"),
                person=payload.get("person") or "self",
                details=details,
                id_key=id_key_from_config(app.state.config),
                close_only=close_only,
                force=bool(payload.get("force")),
            )
            return result.text

        try:
            saved = mutation.write_text(
                path,
                transform=transform,
                expected_hash=transaction.expected_hash if transaction else None,
                operation="web status transition",
                create=True,
            )
        except mutation.MutationConflict as exc:
            return JSONResponse(
                status_code=409,
                content=conflict_payload(exc),
                headers={"Cache-Control": "no-store"},
            )
        except mutation.LockTimeout:
            return JSONResponse(
                status_code=503,
                content={
                    "error": "LOCK_TIMEOUT",
                    "message": "Status file is busy. Reload before retrying.",
                },
                headers={"Cache-Control": "no-store"},
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=error_detail(exc),
            ) from exc
        except OSError:
            return JSONResponse(
                status_code=500,
                content={
                    "error": "IO_ERROR",
                    "message": "Could not persist status. Reload before retrying.",
                },
                headers={"Cache-Control": "no-store"},
            )

        if transaction is not None:
            # This handler commits under the shared lock instead of staging a
            # replacement. Let the revision middleware report that exact saved
            # snapshot without writing the pre-request snapshot a second time.
            transaction.before = saved.snapshot
            transaction.text = saved.snapshot.text
            transaction.result = saved

        if result.unchanged:
            return {
                "closed": [],
                "opened": "",
                "unchanged": result.unchanged,
                "path": path,
            }

        return {
            "closed": result.closed,
            "opened": result.opened,
            "unchanged": "",
            "path": path,
        }

    @app.post("/api/shorthand/parse")
    def parse_shorthand(payload=Body(...)):
        """Expand capture sigils without writing anything.

        The browser uses this for the live preview under the quick-add box, so
        the sigil rules never drift between the server and a JS reimplementation.
        """
        from .shorthand import (
            ShorthandError,
            describe_date_tokens,
            describe_sigils,
            parse_capture,
            resolve_date_token,
        )

        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Body must be a JSON object.")
        text = str(payload.get("text") or "")
        try:
            title, details = parse_capture(text, strict_dates=True)
        except ShorthandError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        result = {
            "title": title,
            "details": details,
            "sigils": [
                {"token": token, "expands_to": target}
                for token, target in describe_sigils()
            ],
            "date_tokens": [
                {"token": token, "meaning": meaning}
                for token, meaning in describe_date_tokens()
            ],
        }
        # Resolving a single token is what the /due command needs; the browser
        # must not reimplement the date grammar.
        date_value = payload.get("date")
        if date_value:
            try:
                result["date"] = resolve_date_token(str(date_value), strict=True)
            except ShorthandError as exc:
                raise HTTPException(status_code=400, detail=error_detail(exc))
        return result

    @app.post("/api/quick/resolve")
    def preview_quick(payload=Body(...)):
        """Non-writing preview of the same Quick contract used by capture."""
        from .batch_preview import PreviewInputError, context_message, review_batch
        from .quick_input import resolve_quick_input
        from .workspace_context_snapshot import WorkspaceContextUnavailable

        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Body must be a JSON object.")
        syntax = str(payload.get("syntax") or "quick")
        try:
            resolved = resolve_quick_input(
                payload.get("text"),
                syntax=syntax,
                id_key=id_key_from_config(app.state.config),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        result = {
            "mode": resolved.mode,
            "title": resolved.item.title,
            "status": resolved.item.status,
            "type": resolved.item.kind,
            "details": resolved.item.details,
            "line": item_to_line(resolved.item),
            "diagnostics": diagnostics_to_output(resolved.diagnostics),
        }
        if syntax != "todo":
            return result
        try:
            review, _items, _context = review_batch(
                result["line"] + "\n",
                app.state.paths,
                app.state.writable_path,
                app.state.config,
                app.state.read_only,
                api_item,
                startup_scope=preview_scope,
            )
        except PreviewInputError as exc:
            raise HTTPException(
                status_code=exc.status, detail={"error": exc.code}
            ) from None
        except WorkspaceContextUnavailable as exc:
            raise HTTPException(
                status_code=503,
                detail={
                    "error": "CONTEXT_UNAVAILABLE",
                    "reason": exc.reason,
                    "message": context_message(exc.reason),
                },
            ) from None
        if not review["ok"]:
            raise HTTPException(
                status_code=422,
                detail={
                    "error": "VALIDATION_ERROR",
                    "message": "todo.txt capture preview failed validation.",
                    "detail": review["diagnostics"],
                    "saved": 0,
                },
            )
        result.update(
            context_token=review["context_token"],
            source_revision=review["source_revision"],
            read_only=review["read_only"],
            review_scope=review["review_scope"],
            diagnostics=review["diagnostics"],
        )
        return result

    @app.post("/api/items/capture", status_code=201)
    def capture_item(payload=Body(...)):
        """Resolve one shared Quick input and append through the write contract."""
        from .batch_preview import PreviewInputError, review_batch
        from .quick_input import QuickInputError, resolve_quick_input
        from .workspace_context_snapshot import WorkspaceContextUnavailable

        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Body must be a JSON object.")
        syntax = str(payload.get("syntax") or "quick")
        try:
            if syntax == "todo" and (
                payload.get("type") is not None or payload.get("details") is not None
            ):
                raise QuickInputError(
                    "todo syntax cannot be combined with type or details overrides."
                )
            resolved = resolve_quick_input(
                payload.get("text"),
                syntax=syntax,
                id_key=id_key_from_config(app.state.config),
                shorthand_item=(
                    None
                    if syntax == "todo"
                    else Item("[ ]", str(payload.get("type") or "T"), "")
                ),
                extra_details=None if syntax == "todo" else payload.get("details"),
            )
            item = resolved.item
            if syntax == "todo":
                token = payload.get("context_token")
                expected = payload.get("expected_source_revision")
                if not token or not expected:
                    raise HTTPException(
                        status_code=428,
                        detail={
                            "error": "PREVIEW_REQUIRED",
                            "message": "Preview and confirm this todo.txt task before saving.",
                            "saved": 0,
                        },
                    )
                review, _items, context = review_batch(
                    item_to_line(item) + "\n",
                    app.state.paths,
                    app.state.writable_path,
                    app.state.config,
                    app.state.read_only,
                    api_item,
                    startup_scope=preview_scope,
                )
                if review["context_token"] != token:
                    raise HTTPException(
                        status_code=409,
                        detail={
                            "error": "CONTEXT_CHANGED",
                            "message": "Input or workspace changed after preview. Preview again.",
                            "saved": 0,
                        },
                    )
                if expected != context.writable_revision:
                    raise HTTPException(
                        status_code=409,
                        detail={
                            "error": "CONFLICT",
                            "message": "Writable file changed after preview. Preview again.",
                            "saved": 0,
                        },
                    )
                if not review["ok"]:
                    raise HTTPException(
                        status_code=422,
                        detail={
                            "error": "VALIDATION_ERROR",
                            "message": "todo.txt capture failed validation.",
                            "detail": review["diagnostics"],
                            "saved": 0,
                        },
                    )
            paths = auto_id_paths(app.state.paths, app.state.writable_path)
            assign_auto_id_from_paths(item, app.state.config, paths)
            existing, _diagnostics = read_life_inputs(paths, app.state.config)
            ensure_item_id(
                item,
                key=id_key_from_config(app.state.config),
                existing_ids=collect_item_ids(
                    existing, key=id_key_from_config(app.state.config)
                ),
                prefix=id_prefix_for_item(item, app.state.config),
            )
            append_item_to_file(app.state.writable_path, item)
        except QuickInputError as exc:
            raise HTTPException(
                status_code=422 if exc.diagnostics else 400,
                detail={
                    "error": "VALIDATION_ERROR",
                    "message": str(exc),
                    "detail": diagnostics_to_output(exc.diagnostics),
                },
            )
        except PreviewInputError as exc:
            raise HTTPException(
                status_code=exc.status,
                detail={"error": exc.code, "saved": 0},
            ) from None
        except WorkspaceContextUnavailable as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "error": "CONTEXT_CHANGED",
                    "reason": exc.reason,
                    "message": "Workspace changed after preview. Preview again.",
                    "saved": 0,
                },
            ) from None
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return {
            "mode": resolved.mode,
            "line": item_to_line(item),
            "item": api_item(
                item, app.state.writable_path, id_key_from_config(app.state.config)
            ),
        }

    @app.post("/api/items", status_code=201)
    def create_item(payload=Body(...)):
        try:
            item = item_from_payload(payload)
            assign_auto_id_from_paths(
                item,
                app.state.config,
                auto_id_paths(app.state.paths, app.state.writable_path),
            )
            line = append_item_to_file(app.state.writable_path, item)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return {
            "line": line,
            "item": api_item(
                item,
                app.state.writable_path,
                id_key_from_config(app.state.config),
            ),
        }

    @app.post("/api/items/raw", status_code=201)
    def create_item_raw(payload=Body(...)):
        raw = (
            payload.get("line", "") if isinstance(payload, dict) else str(payload or "")
        )
        raw = str(raw).strip()
        if not raw:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "ERROR",
                    "message": "line is required.",
                    "detail": None,
                },
            )
        text = raw.rstrip("\n") + "\n"
        parsed_items, diagnostics = parse_text(text)
        has_error = any(d.severity == "error" for d in diagnostics)
        if has_error or not parsed_items:
            raise HTTPException(
                status_code=422,
                detail={
                    "error": "VALIDATION_ERROR",
                    "message": diagnostics[0].message
                    if diagnostics
                    else "Could not parse line.",
                    "detail": diagnostics_to_output(diagnostics),
                },
            )
        writable = app.state.writable_path
        if not writable:
            raise HTTPException(
                status_code=403,
                detail={
                    "error": "READONLY",
                    "message": "No writable file configured.",
                    "detail": None,
                },
            )
        ensure_parent_dir(writable)
        existing = read_text(writable) if os.path.exists(writable) else ""
        prefix = "\n" if existing and not existing.endswith(("\n", "\r")) else ""
        write_text(writable, existing + prefix + raw + "\n")
        line_no = len(existing.splitlines()) + 1
        return {
            "line": line_no,
            "item": api_item(
                parsed_items[0], writable, id_key_from_config(app.state.config)
            ),
        }

    def _get_item_by_id_response(item_id):
        # Shared by the canonical GET /api/items/{id} route (#837) and the
        # pre-existing GET /api/items/id/{id} route: both must reuse the
        # exact same authoritative lookup/serialization path.
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        try:
            item = find_item_by_id(
                items,
                item_id,
                key=id_key_from_config(app.state.config),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        if item is None:
            raise HTTPException(
                status_code=404, detail="Item id:%s was not found." % item_id
            )
        return {
            "item": api_item(
                item,
                app.state.writable_path,
                id_key_from_config(app.state.config),
            )
        }

    @app.get("/api/items/id/{item_id}")
    def get_item_by_id(item_id):
        return _get_item_by_id_response(item_id)

    @app.put("/api/items/id/{item_id}")
    def update_item_by_id(item_id, payload=Body(...)):
        try:
            item = update_item_by_id_in_file(
                app.state.writable_path,
                item_id,
                payload,
                key=id_key_from_config(app.state.config),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return {
            "id": item_id,
            "item": api_item(
                item,
                app.state.writable_path,
                id_key_from_config(app.state.config),
            ),
        }

    @app.post("/api/items/id/{item_id}/complete")
    def complete_item_by_id(item_id, payload=Body(None)):
        # Mirror the CLI `complete` command and MCP `complete_item` tool: mark a
        # repeat-enabled task done and materialize the next occurrence so CLI,
        # Web API, and MCP stay in sync (see cli.command_complete /
        # mcp._tool_complete_item).
        key = id_key_from_config(app.state.config)
        items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
        raise_for_errors(diagnostics)
        try:
            item = find_item_by_id(items, item_id, key=key)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        if item is None:
            raise HTTPException(
                status_code=404, detail="Item id:%s was not found." % item_id
            )
        if item.status == "[x]":
            return {
                "id": item_id,
                "item": api_item(item, app.state.writable_path, key),
                "next": None,
            }
        options = payload if isinstance(payload, dict) else {}
        date_value = options.get("date")
        done_at = options.get("done_at")
        if "done_at" in options:
            try:
                completion_dt = datetime.fromisoformat(done_at)
                if completion_dt.tzinfo is not None or done_at not in (
                    completion_dt.isoformat(timespec="minutes"),
                    completion_dt.isoformat(timespec="seconds"),
                ):
                    raise ValueError
            except (TypeError, ValueError):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid done_at. Use YYYY-MM-DDTHH:MM[:SS].",
                ) from None
            completion_date = completion_dt.date()
        elif date_value:
            completion_dt = parse_date_or_datetime(str(date_value), is_end=False)
            if completion_dt is None:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid date %r. Use YYYY-MM-DD." % date_value,
                )
            completion_date = completion_dt.date()
        else:
            completion_date = timezone_today()

        next_item = None
        if item.details.get("repeat"):
            repeat_base = resolve_web_repeat_base(item, app.state.config)
            try:
                anchor_key, next_dt, _rule = next_repeat_occurrence(
                    item, repeat_base, completion_date
                )
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=error_detail(exc))
            if next_dt is not None:
                new_details = OrderedDict()
                for detail_key, values in item.details.items():
                    if detail_key in (key, "done"):
                        continue
                    new_details[detail_key] = list(values)
                if next_dt.time() == time():
                    next_value = next_dt.date().isoformat()
                else:
                    next_value = format_life_datetime(next_dt)
                new_details[anchor_key] = [next_value]
                next_item = Item("[ ]", item.kind, item.title, new_details)
                existing_ids = collect_item_ids(items, key=key)
                ensure_item_id(
                    next_item,
                    existing_ids=existing_ids,
                    key=key,
                    prefix=id_prefix_for_item(next_item, app.state.config),
                )

        details = OrderedDict((k, list(v)) for k, v in item.details.items())
        if done_at is not None or not details.get("done"):
            details["done"] = [done_at or completion_date.isoformat()]
        try:
            updated = update_item_by_id_in_file(
                app.state.writable_path,
                item_id,
                {
                    "status": "[x]",
                    "type": item.kind,
                    "title": item.title,
                    "details": details,
                },
                key=key,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))

        result = {
            "id": item_id,
            "item": api_item(updated, app.state.writable_path, key),
            "next": None,
        }
        if next_item is not None:
            append_item_to_file(app.state.writable_path, next_item)
            result["next"] = api_item(next_item, app.state.writable_path, key)
        return result

    @app.delete("/api/items/id/{item_id}")
    def delete_item_by_id(item_id):
        try:
            deleted = delete_item_by_id_from_file(
                app.state.writable_path,
                item_id,
                key=id_key_from_config(app.state.config),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return {"id": item_id, "deleted": deleted}

    @app.get("/api/items/{item_id}")
    def get_item_by_line_or_id(item_id: str):
        # Canonical exact-ID read route (#837), merged with the
        # historical by-line-number route into one handler: FastAPI path
        # parameters typed `int` do not fall through to a sibling string
        # route on a conversion failure (confirmed: a non-numeric segment
        # returns 422 immediately), so a purely-numeric segment is
        # interpreted as a 1-based line number first, exactly like the
        # original /api/items/{line_no} route did, and everything else is
        # looked up as a canonical id through the same resolver GET
        # /api/items/id/{id} already uses. A numeric segment that matches
        # no line falls back to an id lookup, since an all-digit id is
        # still a legal canonical id.
        if item_id.isdigit():
            line_no = int(item_id)
            items, diagnostics = read_life_inputs(app.state.paths, app.state.config)
            raise_for_errors(diagnostics)
            matches = [i for i in items if i.line == line_no]
            if matches:
                return {
                    "item": api_item(
                        matches[0],
                        app.state.writable_path,
                        id_key_from_config(app.state.config),
                    )
                }
        return _get_item_by_id_response(item_id)

    @app.put("/api/items/{line_no}")
    def update_item(line_no, payload=Body(...)):
        try:
            item = update_item_in_file(app.state.writable_path, int(line_no), payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return {
            "line": int(line_no),
            "item": api_item(
                item,
                app.state.writable_path,
                id_key_from_config(app.state.config),
            ),
        }

    @app.delete("/api/items/{line_no}")
    def delete_item(line_no):
        try:
            deleted = delete_item_from_file(app.state.writable_path, int(line_no))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=error_detail(exc))
        return {"line": int(line_no), "deleted": deleted}

    from .web_attachment_upload import register_upload_routes

    register_upload_routes(app)
    from .procedure_web import register_procedure_routes

    register_procedure_routes(app)
    from .procedure_run_web import register_run_routes

    register_run_routes(app)
    return app


def normalize_server_paths(paths):
    if paths is None:
        return ["life.txt"]
    if isinstance(paths, str):
        paths = [paths]
    paths = list(paths)
    return expand_paths(paths or ["life.txt"], stdin_when_empty=False) or ["life.txt"]


def auto_id_paths(paths, writable_path=None):
    candidates = normalize_server_paths(paths)
    if writable_path:
        candidates.append(writable_path)

    normalized = []
    seen = set()
    for path in candidates:
        key = os.path.abspath(path)
        if key in seen:
            continue
        seen.add(key)
        normalized.append(path)
    return normalized


def _legacy_read_life_inputs(paths, config=None):
    normalized = normalize_server_paths(paths)
    include_source = len(normalized) > 1
    id_key = id_key_from_config(config or {})
    items = []
    diagnostics = []
    for path in normalized:
        text = read_text(path)
        path_items, path_diagnostics = parse_text(
            text,
            id_key=id_key,
            check_ids=False,
            check_references=False,
        )
        generated = is_generated_path(path, config)
        for item in path_items:
            item.generated = generated
        if include_source:
            for item in path_items:
                item.source = path
            for diagnostic in path_diagnostics:
                diagnostic.source = path
        items.extend(path_items)
        diagnostics.extend(path_diagnostics)
    diagnostics.extend(duplicate_id_diagnostics(items, key=id_key))
    diagnostics.extend(reference_diagnostics(items, key=id_key))
    return items, diagnostics


def is_generated_path(path, config=None):
    if not path:
        return False
    targets = []
    sync = config_section(config or {}, "sync_ics")
    output = sync.get("output")
    if output:
        targets.append(output)
    generated_paths = sync.get("generated_paths") or []
    if isinstance(generated_paths, str):
        generated_paths = [generated_paths]
    for value in generated_paths:
        if value:
            targets.append(value)
    abs_path = os.path.abspath(path)
    return any(os.path.abspath(target) == abs_path for target in targets)


def items_response(items, diagnostics, writable_path, id_key="id"):
    return {
        "count": len(items),
        "items": [api_item(item, writable_path, id_key) for item in items],
        "diagnostics": diagnostics_to_output(diagnostics),
    }


def links_response(records, diagnostics):
    return {
        "count": len(records),
        "records": records,
        "diagnostics": diagnostics_to_output(diagnostics),
    }


def public_notification_config(config):
    notifications = config_section(config, "notifications")
    return {
        "enabled": bool(notifications.get("enabled", True)),
        "recipient": config_notification_recipient(config),
        "lookahead": notifications.get("lookahead", "0m"),
        "grace": notifications.get("grace", "2m"),
        "poll_seconds": int(notifications.get("poll_seconds") or 30),
        "state_file": notifications.get("state_file", ""),
        "snooze_default": notifications.get("snooze_default", "10m"),
        "web": bool(notifications.get("web", True)),
    }


def public_id_config(config):
    return {
        "auto": auto_ids_enabled(config),
        "key": id_key_from_config(config),
    }


WEB_THEME_KEYS = (
    "bg",
    "panel",
    "panel_2",
    "soft",
    "ink",
    "muted",
    "line",
    "line_strong",
    "accent",
    "accent_hover",
    "accent_soft",
    "accent_ink",
    "danger",
    "danger_soft",
    "warn",
    "warn_soft",
    "ok",
    "ok_soft",
    "info",
    "info_soft",
    "violet",
    "violet_soft",
    "shadow_1",
    "shadow_2",
    "shadow_3",
    "r_sm",
    "r_md",
    "r_lg",
)

DEFAULT_DASHBOARD_CARDS = ("today", "needs_attention", "completions", "projects")
KNOWN_DASHBOARD_CARDS = set(DEFAULT_DASHBOARD_CARDS)


def _int_or_default(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _string_list(value):
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    if isinstance(value, (list, tuple)):
        return [str(part).strip() for part in value if str(part).strip()]
    return []


def _nested_or_dotted(section, key):
    nested = section.get(key)
    data = OrderedDict()
    if isinstance(nested, dict):
        data.update(nested)
    prefix = key + "."
    for raw_key, value in section.items():
        if isinstance(raw_key, str) and raw_key.startswith(prefix):
            data[raw_key[len(prefix) :]] = value
    return data


def public_web_theme_config(web):
    theme = _nested_or_dotted(web, "theme")
    result = OrderedDict()
    for key in WEB_THEME_KEYS:
        if key in theme and str(theme[key]).strip():
            result[key] = str(theme[key]).strip()
    return result


def public_web_dashboard_config(web):
    dashboard = _nested_or_dotted(web, "dashboard")
    cards = _string_list(dashboard.get("cards"))
    cards = [card for card in cards if card in KNOWN_DASHBOARD_CARDS]
    if not cards:
        cards = list(DEFAULT_DASHBOARD_CARDS)
    limits = dashboard.get("limits")
    if not isinstance(limits, dict):
        limits = {}
    result_limits = OrderedDict()
    for card in DEFAULT_DASHBOARD_CARDS:
        raw = limits.get(card)
        if raw is None:
            raw = dashboard.get("limit." + card)
        value = _int_or_default(raw, 0)
        if value > 0:
            result_limits[card] = value
    return {"cards": cards, "limits": result_limits}


PRESENCE_STATE_CLASSES = (
    "p-available",
    "p-busy",
    "p-focus",
    "p-away",
    "p-off",
    "p-unknown",
)


def public_web_presence_config(web):
    """Return user-defined presence state -> class overrides.

    Config accepts `web.presence.states` as a mapping of a presence word
    (matched case-insensitively) to one of the known presence classes, letting
    teams recolor states without code changes. Values that are not known
    classes are dropped so the client cannot inject arbitrary CSS class names.
    """
    presence = _nested_or_dotted(web, "presence")
    states = presence.get("states")
    if not isinstance(states, dict):
        states = {}
        prefix = "states."
        for key, value in presence.items():
            if isinstance(key, str) and key.startswith(prefix):
                states[key[len(prefix) :]] = value
    result = OrderedDict()
    for word, cls in states.items():
        cls_name = str(cls).strip()
        if not cls_name.startswith("p-"):
            cls_name = "p-" + cls_name
        if cls_name in PRESENCE_STATE_CLASSES:
            result[str(word).strip().lower()] = cls_name
    return result


def public_web_team_config(web):
    team = _nested_or_dotted(web, "team")
    return {
        "pin": _string_list(team.get("pin")),
        "order": _string_list(team.get("order")),
    }


def _configured_web_language(web):
    return str(web.get("language", "") or "").strip().lower()


def public_web_config(config):
    from .web_clock_config import public_clock_config

    web = config_section(config, "web")
    planner = _nested_or_dotted(web, "planner")
    default_sections = ["schedule", "tasks", "habits", "notes", "journal", "review"]
    configured_sections = planner.get("sections")
    sections = [
        x for x in configured_sections or default_sections if x in default_sections
    ]
    sections = list(dict.fromkeys(str(x) for x in sections))
    sections.extend(x for x in default_sections if x not in sections)
    hidden = [
        x for x in _string_list(planner.get("hidden_sections")) if x in default_sections
    ]
    return {
        "display_refresh": _int_or_default(web.get("display_refresh"), 60),
        "notification_poll_seconds": _int_or_default(
            web.get("notification_poll_seconds"), 30
        ),
        "notification_lookahead": web.get("notification_lookahead", "0m"),
        "default_limit": web.get("default_limit", ""),
        "default_sort": web.get("default_sort", "line"),
        # Newest records are the neutral Web Items default; explicit workspace
        # configuration remains authoritative.
        "default_order": web.get("default_order", "desc"),
        "due_soon_days": _int_or_default(web.get("due_soon_days"), 3),
        "week_start": _normalize_week_start(web.get("week_start")),
        "high_contrast": _truthy_config(web.get("high_contrast")),
        "reduced_motion": _truthy_config(web.get("reduced_motion")),
        "language": _configured_web_language(web),
        "top_clock": public_clock_config(config),
        "theme": public_web_theme_config(web),
        "dashboard": public_web_dashboard_config(web),
        "presence": public_web_presence_config(web),
        "team": public_web_team_config(web),
        "planner": {
            "sections": sections,
            "hidden_sections": list(dict.fromkeys(hidden)),
            "density": str(planner.get("density") or "comfortable")
            if str(planner.get("density") or "comfortable")
            in ("comfortable", "compact")
            else "comfortable",
        },
    }


def _truthy_config(value):
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def _normalize_week_start(value):
    """Normalize a configured week-start value to 'sunday' or 'monday'.

    The Web calendar and any future week-based views honor this so kiosks and
    personal setups can pick their preferred first column. Defaults to Monday,
    matching agenda/review week bucketing elsewhere in the codebase.
    """
    text = str(value or "").strip().lower()
    if text in ("sun", "sunday", "0", "7"):
        return "sunday"
    return "monday"


def public_git_config(config):
    git = config_section(config, "git")
    return {
        "enable_api": bool(git.get("enable_api")),
        "ui_poll": bool(git.get("ui_poll", True)),
        "ui_poll_seconds": int(git.get("ui_poll_seconds") or 60),
    }


def public_views_config(config):
    views = config_section(config, "views")
    data = OrderedDict()
    for name, values in views.items():
        if isinstance(values, dict):
            data[str(name)] = OrderedDict(
                (str(key), str(value)) for key, value in values.items()
            )
    return data


def public_users_config(config):
    data = OrderedDict()
    for name, aliases in config_user_aliases(config).items():
        data[str(name)] = {"aliases": list(aliases)}
    return data


def public_teams_config(config):
    data = OrderedDict()
    members = config_team_members(config)
    aliases = config_team_aliases(config)
    for name, values in members.items():
        data[str(name)] = {
            "members": list(values),
            "aliases": list(aliases.get(name, [name])),
        }
    return data


def public_tags_config(config):
    data = OrderedDict()
    for name, aliases in config_tag_aliases(config).items():
        data[str(name)] = list(aliases)
    return data


def _legacy_sort_items(items, sort_key="line", order="asc"):
    reverse = str(order).lower() in ("desc", "descending", "-1")
    key_name = str(sort_key or "line").lower().replace("-", "_")
    supported = {
        "line",
        "status",
        "type",
        "kind",
        "title",
        "source",
        "time",
        "due",
        "from",
        "to",
        "notify_at",
        "notify_from",
        "notify_to",
        "on",
        "updated",
        "created",
    }
    if key_name not in supported:
        key_name = "line"
    keyed = [(sort_key_for_item(item, key_name), item) for item in items]
    present = [entry for entry in keyed if entry[0][0] == 0]
    missing = [entry for entry in keyed if entry[0][0] != 0]
    present.sort(key=lambda entry: entry[0], reverse=reverse)
    missing.sort(key=lambda entry: entry[0])
    return [entry[1] for entry in present + missing]


def _legacy_limit_items(items, limit):
    if limit in (None, ""):
        return items
    try:
        amount = int(limit)
    except (TypeError, ValueError):
        return items
    if amount < 0:
        return items
    return items[:amount]


def _legacy_sort_key_for_item(item, key_name):
    if key_name == "line":
        return (0, item.line if item.line is not None else 999999999)
    if key_name == "status":
        return (0, item.status or "", item.line or 0)
    if key_name in ("type", "kind"):
        return (0, item.kind or "", item.line or 0)
    if key_name == "title":
        return (0, item.title.lower(), item.line or 0)
    if key_name == "source":
        return (0, getattr(item, "source", "") or "", item.line or 0)
    if key_name == "time":
        return _detail_sort_key(
            item,
            (
                "from",
                "notify_at",
                "notify_from",
                "due",
                "do",
                "on",
                "at",
                "to",
                "notify_to",
                "updated",
                "created",
            ),
        )
    return _detail_sort_key(item, (key_name,))


def _detail_sort_key(item, keys):
    for key in keys:
        values = item.details.get(key)
        if values:
            parsed = parse_date_or_datetime(values[0])
            if parsed is not None:
                return (0, format_life_datetime(parsed), item.line or 0)
            return (0, values[0], item.line or 0)
    return (1, "", item.line or 0)


def api_item(item, writable_path=None, id_key="id"):
    data = item.to_dict()
    if item.details.get(id_key):
        data["id"] = item.details[id_key][0]
    data["line"] = item.line
    data["source"] = getattr(item, "source", None)
    data["text"] = getattr(item, "source_text", None) or item_to_line(item)
    data["generated"] = bool(getattr(item, "generated", False))
    data["editable"] = is_editable(item, writable_path)
    if getattr(item, "indent", 0):
        # A selection can omit or reorder the surrounding lines. Materialize
        # the inferred parent before lifting this record to column one.
        try:
            data["selection_text"] = dedent(item_to_line(item))
        except ValueError:
            data["selection_text"] = None
    data["markdown"] = item_markdown_payload(item)
    return data


def is_editable(item, writable_path):
    if getattr(item, "generated", False):
        return False
    if item.line is None:
        return False
    source = getattr(item, "source", None)
    if source is None:
        return True
    if writable_path is None:
        return False
    return os.path.abspath(source) == os.path.abspath(writable_path)


def item_from_payload(payload):
    item = item_from_dict(payload)
    diagnostics = validate_item(item)
    if _has_error(diagnostics):
        raise ValueError(diagnostics_to_output(diagnostics))
    return item


_PERSONAL_CONTEXT_DOMAINS = frozenset(
    ("profile", "preference", "skill", "goal", "project")
)
_PERSONAL_CONTEXT_PREVIEW_LIMIT = 25
_PERSONAL_CONTEXT_FACT_LIMIT = 500


def personal_context_preview(payload):
    """Return exact ordinary Note records for a bounded bootstrap request."""
    if not isinstance(payload, dict):
        raise ValueError("Body must be a JSON object.")
    facts = payload.get("facts")
    if not isinstance(facts, list):
        raise ValueError("facts must be a JSON array.")
    if not facts:
        raise ValueError("At least one fact is required.")
    if len(facts) > _PERSONAL_CONTEXT_PREVIEW_LIMIT:
        raise ValueError(
            "A preview supports at most %d facts." % _PERSONAL_CONTEXT_PREVIEW_LIMIT
        )

    records = []
    for index, fact in enumerate(facts):
        if not isinstance(fact, dict):
            raise ValueError("facts[%d] must be a JSON object." % index)
        domain = str(fact.get("domain") or "").strip().lower()
        if domain not in _PERSONAL_CONTEXT_DOMAINS:
            raise ValueError(
                "facts[%d].domain must be one of: %s."
                % (index, ", ".join(sorted(_PERSONAL_CONTEXT_DOMAINS)))
            )
        title = str(fact.get("fact") or "").strip()
        if not title:
            raise ValueError("facts[%d].fact is required." % index)
        if len(title) > _PERSONAL_CONTEXT_FACT_LIMIT:
            raise ValueError(
                "facts[%d].fact must be %d characters or fewer."
                % (index, _PERSONAL_CONTEXT_FACT_LIMIT)
            )
        if "\n" in title or "\r" in title:
            raise ValueError("facts[%d].fact must be a single line." % index)

        item = Item(
            "[N]",
            "N",
            title,
            OrderedDict(
                (("person", ["self"]), ("tag", [domain]), ("source", ["user"]))
            ),
        )
        create_payload = item.to_dict()
        records.append(
            OrderedDict(
                (
                    ("domain", domain),
                    ("fact", title),
                    ("line", item_to_line(item)),
                    ("payload", create_payload),
                )
            )
        )
    return OrderedDict(
        (
            ("schema", "personal-context-bootstrap-preview-v1"),
            ("count", len(records)),
            ("records", records),
        )
    )


def assign_auto_id_from_paths(item, config=None, paths=None, now=None):
    items, _diagnostics = read_life_inputs(paths, config)
    assert_unique_ids(items, key=id_key_from_config(config or {}))
    if not auto_ids_enabled(config or {}):
        assert_unique_ids(items + [item], key=id_key_from_config(config or {}))
        return None
    result = assign_auto_id(item, config=config, existing_items=items, now=now)
    assert_unique_ids(items + [item], key=id_key_from_config(config or {}))
    return result


def assign_auto_id(item, config=None, existing_items=None, now=None):
    config = config or {}
    if not auto_ids_enabled(config):
        return None
    key = id_key_from_config(config)
    if item.details.get(key):
        return item.details[key][0]
    existing = collect_item_ids(existing_items or [], key=key)
    return ensure_item_id(
        item,
        existing_ids=existing,
        key=key,
        prefix=id_prefix_for_item(item, config),
        now=now,
    )


def message_item_from_payload(payload, config=None):
    if not isinstance(payload, dict):
        raise ValueError("Message payload must be an object.")

    details = OrderedDict()
    for key, values in (payload.get("details") or {}).items():
        if isinstance(values, list):
            details[key] = list(values)
        else:
            details[key] = [values]

    for key in (
        "sender",
        "recipient",
        "user",
        "team",
        "group",
        "notify_at",
        "notify_from",
        "notify_to",
        "ack",
        "snooze_until",
        "channel",
        "service",
        "priority",
        "project",
        "tag",
        "note",
        "body",
        "url",
        "id",
        "parent",
        "ref",
        "depends_on",
        "blocks",
        "related",
        "created",
        "updated",
    ):
        if key in payload:
            _append_payload_values(details, key, payload[key])

    if "recipients" in payload:
        _append_payload_values(details, "recipient", payload["recipients"])

    if "sender" not in details:
        sender = config_section(config or {}, "message").get("default_sender")
        if not sender:
            sender = config_user_name(config or {})
        if sender:
            details["sender"] = [str(sender)]

    if "channel" not in details:
        channel = config_section(config or {}, "message").get("default_channel")
        if channel:
            details["channel"] = [str(channel)]

    title = payload.get("title", payload.get("body"))
    data = {
        "status": payload.get("status", "[ ]"),
        "type": "M",
        "title": title,
        "details": details,
    }
    return item_from_payload(data)


def message_reply_from_payload(original, original_id, payload, config=None):
    if not isinstance(payload, dict):
        raise ValueError("Message reply payload must be an object.")
    data = dict(payload)
    details = OrderedDict()
    for key, values in (payload.get("details") or {}).items():
        details[key] = list(values) if isinstance(values, list) else [values]
    details.setdefault("parent", []).append(original_id)

    if (
        "recipient" not in data
        and "recipients" not in data
        and "recipient" not in details
    ):
        sender = original.details.get("sender", [])
        if sender:
            details["recipient"] = [sender[0]]

    data["details"] = details
    return message_item_from_payload(data, config=config)


def _append_payload_values(details, key, raw_value):
    if raw_value is None:
        return
    if isinstance(raw_value, (list, tuple)):
        values = raw_value
    else:
        values = [raw_value]
    for value in values:
        if value is not None and value != "":
            details.setdefault(key, []).append(value)


def resolve_web_repeat_base(item, config):
    """Resolve effective repeat_base ('due'|'done') for the Web API complete route.

    Item-level repeat_base: overrides config defaults.repeat_base, mirroring
    cli.resolve_repeat_base and mcp._resolve_repeat_base so all surfaces agree.
    """
    values = item.details.get("repeat_base")
    repeat_base = values[0] if values else None
    if not repeat_base:
        defaults = config_section(config, "defaults")
        repeat_base = defaults.get("repeat_base") or "due"
    return str(repeat_base).strip().lower()


def _legacy_find_item_by_id(items, item_id, kind=None, key="id"):
    matches = []
    for item in items:
        if kind is not None and item.kind != kind:
            continue
        if item_id in item.details.get(key, []):
            matches.append(item)
    if not matches:
        return None
    if len(matches) > 1:
        raise ValueError("Multiple items found with id:%s." % item_id)
    return matches[0]


def read_life_inputs(paths, config=None):
    return _service_read_life_inputs(
        paths, config, normalize_server_paths, read_text, is_generated_path
    )


def sort_items(items, sort_key="line", order="asc"):
    return _service_sort_items(items, sort_key, order)


def sort_key_for_item(item, key_name):
    return _service_sort_key_for_item(item, key_name)


def limit_items(items, limit):
    return _service_limit_items(items, limit)


def find_item_by_id(items, item_id, kind=None, key="id"):
    return _service_find_item_by_id(items, item_id, kind=kind, key=key)


def append_item_to_file(path, item):
    line = item_to_line(item)
    ensure_parent_dir(path)
    existing = ""
    if os.path.exists(path):
        existing = read_text(path)
    prefix = "\n" if existing and not existing.endswith(("\n", "\r")) else ""
    write_text(path, existing + prefix + line + "\n")
    return len(existing.splitlines()) + 1


def update_item_in_file(path, line_no, payload, key="id"):
    text = read_text(path)
    raw_lines = text.splitlines(True)
    if line_no < 1 or line_no > len(raw_lines):
        raise ValueError("Line %s is out of range." % line_no)
    original_item = _find_item_starting_at_line(text, line_no)
    if original_item is None:
        raise ValueError("Line %s is not a valid life.txt item." % line_no)
    updated = merge_item_payload(original_item, payload)
    line = item_to_line(updated)
    parsed_items, diagnostics = parse_text(line + "\n")
    parsed = parsed_items[0] if parsed_items else None
    if parsed is None:
        diagnostics.append(Diagnostic("error", "E301", "Updated item did not parse."))
    if _has_error(diagnostics):
        raise ValueError(diagnostics_to_output(diagnostics))

    id_values = original_item.details.get(key) or []
    if id_values:
        from .write_operations import transform_items_text_with_native_history

        replacement_text = transform_items_text_with_native_history(
            text,
            [
                {
                    "id": str(id_values[0]),
                    "status": updated.status,
                    "type": updated.kind,
                    "title": updated.title,
                    "replace_details": updated.details,
                }
            ],
            id_key=key,
            source_revision=mutation.hash_text(text),
        )
        write_text(path, replacement_text)
    else:
        # No stable id to address: fall back to the plain line replacement
        # this command used before native-history capture existed. There is
        # no id to attach a semantic event to, so this remains an ordinary
        # edit.
        start = original_item.line - 1
        end = (
            getattr(original_item, "end_line", original_item.line) or original_item.line
        )
        _body, ending = split_line_ending(raw_lines[end - 1])
        replacement = _with_line_ending(line, ending).splitlines(True)
        raw_lines[start:end] = replacement
        write_text(path, "".join(raw_lines))

    updated.line = line_no
    updated.end_line = line_no + len(line.splitlines()) - 1
    updated.source_text = line
    return updated


def update_item_by_id_in_file(path, item_id, payload, kind=None, key="id"):
    line_no, _item = find_item_line_by_id(path, item_id, kind=kind, key=key)
    return update_item_in_file(path, line_no, payload, key=key)


def ack_message_in_file(path, message_id, payload=None, now=None, key="id"):
    payload = payload if isinstance(payload, dict) else {}
    value = payload.get("ack") or payload.get("at") or _format_now(now)
    return patch_item_details_by_id_in_file(
        path,
        message_id,
        {
            "ack": [value],
            "snooze_until": None,
            "updated": [value],
        },
        kind="M",
        key=key,
    )


def snooze_message_in_file(
    path, message_id, payload=None, config=None, now=None, key="id"
):
    payload = payload if isinstance(payload, dict) else {}
    until = payload.get("snooze_until") or payload.get("until")
    if not until:
        duration = payload.get("duration")
        if not duration:
            duration = config_section(config or {}, "notifications").get(
                "snooze_default"
            )
        duration = duration or "10m"
        until = _format_datetime(_now(now) + parse_duration(duration))
    return patch_item_details_by_id_in_file(
        path,
        message_id,
        {
            "ack": None,
            "snooze_until": [until],
            "updated": [_format_now(now)],
        },
        kind="M",
        key=key,
    )


def patch_item_details_by_id_in_file(
    path, item_id, detail_updates, kind=None, key="id"
):
    line_no, item = find_item_line_by_id(path, item_id, kind=kind, key=key)
    details = OrderedDict()
    for key, values in item.details.items():
        details[key] = list(values)
    for key, values in detail_updates.items():
        if values is None:
            details.pop(key, None)
            continue
        if isinstance(values, (list, tuple)):
            details[key] = [str(value) for value in values]
        else:
            details[key] = [str(values)]
    return update_item_in_file(
        path,
        line_no,
        {
            "status": item.status,
            "type": item.kind,
            "title": item.title,
            "details": details,
        },
    )


def delete_item_from_file(path, line_no):
    text = read_text(path)
    raw_lines = text.splitlines(True)
    if line_no < 1 or line_no > len(raw_lines):
        raise ValueError("Line %s is out of range." % line_no)
    item = _find_item_starting_at_line(text, line_no)
    if item is None:
        raise ValueError("Line %s is not a valid life.txt item." % line_no)
    start = item.line - 1
    end = getattr(item, "end_line", item.line) or item.line
    del raw_lines[start:end]
    write_text(path, "".join(raw_lines))
    return item_to_line(item)


def delete_item_by_id_from_file(path, item_id, kind=None, key="id"):
    line_no, _item = find_item_line_by_id(path, item_id, kind=kind, key=key)
    return delete_item_from_file(path, line_no)


def find_item_line_by_id(path, item_id, kind=None, key="id"):
    text = read_text(path)
    items, _diagnostics = parse_text(text)
    matches = []
    for item in items:
        if kind is not None and item.kind != kind:
            continue
        if item_id in item.details.get(key, []):
            matches.append((item.line, item))
    if not matches:
        raise ValueError("No writable item found with id:%s." % item_id)
    if len(matches) > 1:
        raise ValueError("Multiple writable items found with id:%s." % item_id)
    return matches[0]


def _find_item_starting_at_line(text, line_no):
    items, _diagnostics = parse_text(text)
    for item in items:
        if item.line == line_no:
            return item
    return None


def _with_line_ending(text, ending):
    if text.endswith(("\n", "\r")):
        return text
    return text + ending


def merge_item_payload(item, payload):
    data = item.to_dict()
    for key in ("status", "type", "title"):
        if key in payload:
            data[key] = payload[key]
    if "kind" in payload:
        data["type"] = payload["kind"]
    if "details" in payload:
        data["details"] = payload["details"]
    return item_from_payload(data)


def read_text(path):
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8-sig") as handle:
        return handle.read()


def write_text(path, text):
    ensure_parent_dir(path)
    atomic_write_text(path, text)


def ensure_parent_dir(path):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)


def split_line_ending(line):
    if line.endswith("\r\n"):
        return line[:-2], "\r\n"
    if line.endswith("\n"):
        return line[:-1], "\n"
    if line.endswith("\r"):
        return line[:-1], "\r"
    return line, ""


def _now(value=None):
    if value is None:
        value = local_now_naive()
    return value.replace(second=0, microsecond=0)


def _format_now(value=None):
    return format_life_datetime(_now(value))


def _format_datetime(value):
    return format_life_datetime(value)


def _subgraph(nodes, edges, root, depth):
    try:
        max_depth = int(depth) if depth is not None else None
    except (TypeError, ValueError):
        max_depth = None
    if max_depth is not None:
        max_depth = max(0, min(max_depth, 10))
    node_ids = {n["id"] for n in nodes}
    if root not in node_ids:
        return [], []
    reachable = set()
    queue = [(root, 0)]
    while queue:
        current, d = queue.pop(0)
        if current in reachable:
            continue
        reachable.add(current)
        if max_depth is not None and d >= max_depth:
            continue
        for edge in edges:
            if edge["source"] == current and edge["target"] not in reachable:
                queue.append((edge["target"], d + 1))
            if edge["target"] == current and edge["source"] not in reachable:
                queue.append((edge["source"], d + 1))
    filtered_nodes = [n for n in nodes if n["id"] in reachable]
    filtered_edges = [
        e for e in edges if e["source"] in reachable and e["target"] in reachable
    ]
    return filtered_nodes, filtered_edges


def _temporal_overlay_edges(nodes, edges, items, root, id_key, window_days):
    """Overlay ``root``'s bounded temporal-context neighbors onto a graph.

    Reuses :func:`lifetxt.temporal_context.temporal_context` unmodified,
    the same engine CLI ``lifetxt temporal`` and MCP ``get_temporal_context``
    already use; no due/staleness/same_day/before/after rule is duplicated
    here. Deliberately bounded to ``root``'s own neighborhood (never an
    all-pairs scan of the whole graph), matching that engine's own design.
    Every returned edge -- both the pre-existing structural ones and the
    newly added temporal ones -- gains a ``kind`` field so a client can tell
    them apart; omitting ``include_temporal`` never adds this field, so the
    default graph response is unaffected.
    """
    from .temporal_context import DEFAULT_WINDOW_DAYS, temporal_context

    for edge in edges:
        edge["kind"] = "structural"

    try:
        root_item = find_item_by_id(items, root, key=id_key)
    except ValueError:
        root_item = None
    if root_item is None:
        return nodes, edges

    try:
        window = (
            int(window_days) if window_days not in (None, "") else DEFAULT_WINDOW_DAYS
        )
    except (TypeError, ValueError):
        window = DEFAULT_WINDOW_DAYS

    context = temporal_context(
        items,
        root_item,
        timezone_today(),
        key=id_key,
        window_days=window,
    )
    node_ids = {n["id"] for n in nodes}
    for entry in context["related"]:
        target_ref = entry["target"]
        target_id = entry["target_id"] or target_ref["title"]
        if target_id not in node_ids:
            nodes.append(
                {
                    "id": target_id,
                    "title": target_ref["title"],
                    "status": target_ref["status"],
                    "type": target_ref["kind"],
                    "missing": False,
                }
            )
            node_ids.add(target_id)
        edges.append(
            {
                "source": root,
                "target": target_id,
                "relation": entry["relation"],
                "kind": "temporal",
            }
        )
    return nodes, edges


def _elapsed_to_minutes(value):
    import re

    text = str(value).strip()
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?", text)
    if m and (m.group(1) or m.group(2)):
        hours = int(m.group(1) or 0)
        minutes = int(m.group(2) or 0)
        return hours * 60 + minutes
    try:
        return int(text)
    except (ValueError, TypeError):
        return None


def _web_item_kind_filters(value):
    kinds = _csv_values(value) or []
    return [
        kind for kind in kinds if kind != "ordinary-notes"
    ], "ordinary-notes" in kinds


def _csv_values(value):
    if value is None:
        return None
    values = []
    if isinstance(value, (list, tuple)):
        source_values = value
    else:
        source_values = [value]
    for raw in source_values:
        for part in str(raw).split(","):
            part = part.strip()
            if part:
                values.append(part)
    return values or None


def _bool_query(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ("1", "true", "yes", "on", "open", "only"):
        return True
    if text in ("0", "false", "no", "off", "none", "hide", ""):
        return False
    return default


def _blocked_query_mode(value):
    text = str(value or "").strip().lower()
    if text in ("hide", "none"):
        return "hide"
    if _bool_query(value):
        return "only"
    return ""


def _has_error(diagnostics):
    for diagnostic in diagnostics:
        if isinstance(diagnostic, Diagnostic) and diagnostic.severity == "error":
            return True
    return False


def error_detail(exc):
    if exc.args:
        return exc.args[0]
    return str(exc)
