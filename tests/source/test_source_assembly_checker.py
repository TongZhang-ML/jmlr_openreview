"""Protect public build-placeholder validation."""

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "journal_classical_source_assembly_checker",
    ROOT / "scripts/check_source_assembly.py",
)
assert SPEC and SPEC.loader
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


SOURCE = checker.ROOT / "site_config/python_scripts/invitations/venue/decision/process.py"


def test_current_native_journal_callback_markers_resolve():
    failures = checker.check_template_references()
    assert not failures


def test_unknown_placeholder_kind_fails():
    failure = checker.check_reference("UNKNOWN_INCLUDE", "value.txt", SOURCE)
    assert failure and "unknown placeholder kind" in failure


def test_malformed_native_callback_fails():
    failure = checker.check_reference(
        "NATIVE_JOURNAL_CALLBACK", "process/review_process.py:process", SOURCE
    )
    assert failure and "malformed" in failure


def test_native_callback_must_resolve_inside_pinned_journal():
    missing_file = checker.check_reference(
        "NATIVE_JOURNAL_CALLBACK",
        "process/does_not_exist.py:process:_native_process",
        SOURCE,
    )
    assert missing_file and "missing" in missing_file

    missing_function = checker.check_reference(
        "NATIVE_JOURNAL_CALLBACK",
        "process/review_process.py:does_not_exist:_native_process",
        SOURCE,
    )
    assert missing_function and "missing or ambiguous" in missing_function


def test_native_callback_rejects_path_escape():
    failure = checker.check_reference(
        "NATIVE_JOURNAL_CALLBACK", "../templates.py:value:_native_value", SOURCE
    )
    assert failure and "malformed" in failure
