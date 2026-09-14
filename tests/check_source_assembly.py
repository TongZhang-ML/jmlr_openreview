#!/usr/bin/env python3
"""Check public `site_config/` source roots and template references."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SITE_CONFIG = ROOT / "site_config"
OPENREVIEW_PY = Path(
    os.environ.get("JMLR_OPENREVIEW_PY_ROOT", ROOT.parent / "openreview-py")
).resolve()
JOURNAL = OPENREVIEW_PY / "openreview" / "journal"

PLACEHOLDER_RE = re.compile(r"\{\{([A-Z_]+):([^}]*)\}\}")


def text_files() -> list[Path]:
    return sorted(path for path in SITE_CONFIG.rglob("*") if path.is_file())


def check_reference(kind: str, payload: str, path: Path) -> str | None:
    value = payload
    if kind == "MESSAGE_TEMPLATE_JSON":
        targets = [SITE_CONFIG / "message_templates" / value]
    elif kind == "WEB_FRAGMENT_JSON":
        targets = [SITE_CONFIG / "web_fragments" / value]
    elif kind == "EMAIL_TEMPLATE_JSON":
        targets = [SITE_CONFIG / "email_templates" / value]
    elif kind == "PYTHON_SCRIPT_JSON":
        targets = [SITE_CONFIG / "python_scripts" / value, SITE_CONFIG / value]
    elif kind == "PYTHON_SCRIPT_FILE":
        targets = [SITE_CONFIG / "python_scripts" / value, SITE_CONFIG / value]
    elif kind == "PYTHON_SCRIPT_CHUNK_FILE":
        parts = payload.rsplit(":", 2)
        if len(parts) != 3 or not all(part.isdigit() for part in parts[1:]):
            return f"{path.relative_to(ROOT)} has malformed {kind}: {payload}"
        value = parts[0]
        targets = [SITE_CONFIG / "python_scripts" / value, SITE_CONFIG / value]
    elif kind == "NATIVE_JOURNAL_CALLBACK":
        parts = payload.rsplit(":", 2)
        if len(parts) != 3:
            return f"{path.relative_to(ROOT)} has malformed {kind}: {payload}"
        value, callback_name, rendered_name = parts
        relative = Path(value)
        if (
            not value
            or relative.is_absolute()
            or ".." in relative.parts
            or relative.parts[:1] != ("process",)
            or relative.suffix != ".py"
            or not callback_name.isidentifier()
            or not rendered_name.isidentifier()
        ):
            return f"{path.relative_to(ROOT)} has malformed {kind}: {payload}"
        target = JOURNAL / relative
        if not target.is_file():
            return (
                f"{path.relative_to(ROOT)} references missing {kind} target: "
                f"{value}"
            )
        declarations = re.findall(
            rf"^def {re.escape(callback_name)}\(",
            target.read_text(encoding="utf-8"),
            re.MULTILINE,
        )
        if len(declarations) != 1:
            return (
                f"{path.relative_to(ROOT)} references missing or ambiguous "
                f"{kind} function: {value}:{callback_name}"
            )
        return None
    elif kind in {"GLOBAL_SETTING_JS_JSON", "GLOBAL_SETTING_JS_FILE"}:
        targets = [SITE_CONFIG / "global_settings" / value]
    else:
        return f"{path.relative_to(ROOT)} uses unknown placeholder kind: {kind}"
    if not value or ":" in value:
        return f"{path.relative_to(ROOT)} has malformed {kind}: {payload}"
    if not any(target.exists() for target in targets):
        return f"{path.relative_to(ROOT)} references missing {kind} target: {value}"
    return None


def check_template_references() -> list[str]:
    failures: list[str] = []
    for path in text_files():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for match in PLACEHOLDER_RE.finditer(text):
            failure = check_reference(match.group(1), match.group(2), path)
            if failure:
                failures.append(failure)
    return failures


def check_required_source_roots() -> list[str]:
    """Source areas JMLR must always own.

    JMLR runs on openreview.journal, so most of a venue has no JMLR source at
    all. Global settings, invitations, Python callbacks, and UI helpers are not
    universally required; they belong only when a documented JMLR policy cannot
    be expressed as a Journal setting. Requiring every area would encourage a
    copy of Journal rather than validate the public delta.

    What remains required is what journal cannot supply: the venue settings, and
    JMLR's own wording.
    """
    failures: list[str] = []
    for relative in [
        "openreview.json",
        "message_templates",
        "email_templates",
    ]:
        if not (SITE_CONFIG / relative).exists():
            failures.append(f"missing required source area: site_config/{relative}")
    return failures


def main() -> int:
    failures = []
    failures.extend(check_required_source_roots())
    failures.extend(check_template_references())
    if failures:
        for failure in failures:
            print(f"ERROR: {failure}", file=sys.stderr)
        return 1
    print("Source assembly checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
