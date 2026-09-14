import re
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SITE_CONFIG = ROOT / "site_config"
GUIDE = ROOT / "docs/site_config/architecture.md"

CATEGORY = re.compile(r"^\*\*(.+) — ([\d,]+) files?\*\*$")
ENTRY = re.compile(r"^(.+\.(?:py|js))$")
FEATURE_ROW = re.compile(r"^\| ([^|*]+) \| ([\d,]+) \|")


def parse_file_list():
    text = GUIDE.read_text(encoding="utf-8")
    file_list = text.split("## Files by category", 1)[1].split(
        "Reproduce the source inventory", 1
    )[0]
    categories = {}
    entries = []
    current = None
    in_text_block = False

    for line in file_list.splitlines():
        category = CATEGORY.fullmatch(line)
        if category:
            current = category.group(1)
            categories[current] = {
                "declared": int(category.group(2).replace(",", "")),
                "entries": [],
            }
            continue
        if line == "```text":
            in_text_block = True
            continue
        if line == "```":
            in_text_block = False
            continue
        if in_text_block and line:
            match = ENTRY.fullmatch(line)
            assert match, f"invalid file-list entry: {line!r}"
            assert current is not None
            path = match.group(1)
            categories[current]["entries"].append(path)
            entries.append((current, path))

    return text, categories, entries


def test_file_list_is_complete_unique_and_current():
    text, categories, entries = parse_file_list()
    feature_totals = {
        match.group(1).strip(): int(match.group(2).replace(",", ""))
        for line in text.splitlines()
        if (match := FEATURE_ROW.match(line))
    }

    assert {name: data["declared"] for name, data in categories.items()} == (
        feature_totals
    )
    assert len(entries) == 49
    path_counts = Counter(path for _category, path in entries)
    assert {path: count for path, count in path_counts.items() if count != 1} == {}

    documented = set(path_counts)
    actual = {
        str(path.relative_to(SITE_CONFIG))
        for path in SITE_CONFIG.rglob("*")
        if path.is_file() and path.suffix in {".py", ".js"}
    }
    assert documented == actual

    for data in categories.values():
        assert len(data["entries"]) == data["declared"]
    assert sum(data["declared"] for data in categories.values()) == 49

    for _category, relative in entries:
        path = SITE_CONFIG / relative
        assert path.is_file()
        assert path.resolve().is_relative_to(SITE_CONFIG.resolve())

    ownership = {relative: category for category, relative in entries}
    assert ownership[
        "python_scripts/invitations/venue/revision_fields.py"
    ] == "Shared revision-field handling"
    assert ownership[
        "python_scripts/invitations/venue/post_acceptance/camera_ready_guidance.py"
    ] == "Publication-ready"
    assert ownership[
        "python_scripts/invitations/venue/decision_approval/postprocess.py"
    ] == "Publication-ready"
    assert ownership[
        "python_scripts/invitations/venue/decision_approval/process.py"
    ] == "Publication-ready"
    for publication_owner in (
        "python_scripts/invitations/venue/camera_ready_revision/postprocess.py",
        "python_scripts/invitations/venue/accepted_review_readers.py",
        "python_scripts/invitations/venue/publication_state/preprocess.py",
        "python_scripts/invitations/venue/production_editor_final_files.py",
    ):
        assert ownership[publication_owner] == "Publication-ready"
    assert ownership[
        "python_scripts/invitations/venue/desk_rejection_settlement.py"
    ] == "Automatic EIC approval"
    assert not (
        SITE_CONFIG / "python_scripts/invitations/venue/native_journal_process.py"
    ).exists()
    assert ownership[
        "invitations/action_editors/assignment/process_functions/process.py"
    ] == "Resubmission and continuity"
    assert ownership[
        "invitations/reviewers/assignment/process_functions/process.py"
    ] == "Resubmission and continuity"
    for shared_continuity_owner in (
        "python_scripts/invitations/venue/previous_submission.py",
        "python_scripts/invitations/venue/assignment_template_client.py",
    ):
        assert ownership[shared_continuity_owner] == "Resubmission and continuity"
    assert not (SITE_CONFIG / "python_scripts/invitations/venue/profile_identity_helpers.py").exists()
    assert ownership[
        "invitations/venue/review/content_process_functions/process.py"
    ] == "Review lifecycle processing"

    assert "AE assignment and management" not in categories
    assert "Review form and identity" not in categories
    assert "Shared callback infrastructure" not in categories


def test_public_guide_is_plain_and_explains_the_file_split():
    text, _categories, _entries = parse_file_list()

    assert text.startswith("# JMLR Site Configuration Guide")
    assert "AE means Action Editor. EIC means Editor in Chief." in text
    assert "## What JMLR adds" in text
    assert "## Keeping files easy to change" in text
    assert "Each Python or JavaScript file should have one clear job." in text
    assert "## Files by category" in text
    assert "## Is the current file split good?" in text
    assert "Mostly, yes." in text
    assert "review_approval/process.py" in text
    assert "jmlr_eic_compatibility_landing.js" in text
    assert "accepted/postprocess.py" in text
    assert "publication_state/preprocess.py" in text
    assert "production_editor_final_files.py" in text
    assert "native_setup_wait.py" in text
    assert "cleanup opportunities, not required rewrites" in text
    assert "## Checking changes" in text
    assert "tests/source/test_site_config_architecture_map.py" in text
    assert "single console and all lazy row downloads" in text
    assert "sends the first-bundle message" not in text
    assert "Reproduce the line count" not in text
    assert not re.search(r"\.py — \d+|\.js — \d+", text)

    for jargon in (
        "Authorization Boundary",
        "Characterization And Duplicate Risk",
        "Durable disposition",
        "Exclusive Path Manifest",
        "Ownership Boundary",
        "Resolved Architecture Decisions",
    ):
        assert jargon.lower() not in text.lower()
