"""Executable contract for seating the current AE in the previous round's group."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[2]
HELPER = (
    ROOT
    / "site_config/python_scripts/invitations/venue/previous_submission_ae_membership.py"
)
SUBMISSION_POSTPROCESS = (
    ROOT / "site_config/python_scripts/invitations/venue/submission/postprocess.py"
)
AE_ASSIGNMENT_PROCESS = (
    ROOT / "site_config/invitations/action_editors/assignment/process_functions/process.py"
)
INCLUDE = "# {{PYTHON_SCRIPT_FILE:invitations/venue/previous_submission_ae_membership.py}}"
RESOLVER_INCLUDE = "{{PYTHON_SCRIPT_FILE:invitations/venue/previous_submission.py}}"


class Journal:
    venue_id = "JMLR"

    def get_action_editors_id(self, number=None):
        return "JMLR/Action_Editors" if number is None else f"JMLR/Paper{number}/Action_Editors"

    def get_author_submission_id(self):
        return "JMLR/-/Submission"


def load_helper():
    resolver = ROOT / "site_config/python_scripts/invitations/venue/previous_submission.py"
    source = resolver.read_text(encoding="utf-8") + "\n" + HELPER.read_text(encoding="utf-8")
    namespace = {}
    exec(compile(source, str(HELPER), "exec"), namespace)
    return namespace["ensure_previous_submission_access_for_current_ae"]


def submission(note_id, number, previous_url=None, *, domain="JMLR", invitations=None):
    content = {}
    if previous_url is not None:
        content["previous_JMLR_submission_url"] = {"value": previous_url}
    return SimpleNamespace(
        id=note_id, number=number, domain=domain,
        invitations=invitations or ["JMLR/-/Submission"], content=content,
    )


class Client:
    def __init__(self, previous=None, *, members=()):
        self.previous = previous
        self.members = list(members)
        self.writes = []

    def get_note(self, note_id):
        if self.previous is None or note_id != self.previous.id:
            raise RuntimeError("unreadable")
        return self.previous

    def get_group(self, group_id):
        return SimpleNamespace(id=group_id, members=list(self.members))

    def add_members_to_group(self, group_id, members):
        self.writes.append((group_id, list(members)))


def test_current_ae_group_is_seated_in_the_immediate_previous_round():
    client = Client(submission("prior", 1))
    load_helper()(
        client, Journal(), submission("current", 2, "https://dev.openreview.net/forum?id=prior")
    )
    assert client.writes == [("JMLR/Paper1/Action_Editors", ["JMLR/Paper2/Action_Editors"])]


def test_seating_is_idempotent():
    client = Client(submission("prior", 1), members=["JMLR/Paper2/Action_Editors"])
    load_helper()(
        client, Journal(), submission("current", 2, "https://dev.openreview.net/forum?id=prior")
    )
    assert client.writes == []


@pytest.mark.parametrize(
    "previous_url",
    [
        None,
        "",
        "not-a-url",
        "http://dev.openreview.net/forum?id=prior",
        "https://example.org/forum?id=prior",
        "https://dev.openreview.net/group?id=prior",
        "https://dev.openreview.net/forum?id=one&id=two",
    ],
)
def test_missing_or_malformed_history_seats_nobody(previous_url):
    client = Client(submission("prior", 1))
    load_helper()(client, Journal(), submission("current", 2, previous_url))
    assert client.writes == []


def test_unreadable_or_foreign_previous_round_seats_nobody():
    unreadable = Client(previous=None)
    load_helper()(
        unreadable, Journal(),
        submission("current", 2, "https://dev.openreview.net/forum?id=prior"),
    )
    assert unreadable.writes == []

    foreign = Client(submission("prior", 1, domain="Other"))
    load_helper()(
        foreign, Journal(),
        submission("current", 2, "https://dev.openreview.net/forum?id=prior"),
    )
    assert foreign.writes == []

    wrong_invitation = Client(submission("prior", 1, invitations=["JMLR/-/Other"]))
    load_helper()(
        wrong_invitation, Journal(),
        submission("current", 2, "https://dev.openreview.net/forum?id=prior"),
    )
    assert wrong_invitation.writes == []


def test_a_self_referencing_link_seats_nobody():
    client = Client(submission("current", 2))
    load_helper()(
        client, Journal(),
        submission("current", 2, "https://dev.openreview.net/forum?id=current"),
    )
    assert client.writes == []


def test_shared_resolver_has_no_dedicated_self_link_policy():
    resolver = ROOT / "site_config/python_scripts/invitations/venue/previous_submission.py"
    namespace = {}
    exec(compile(resolver.read_text(encoding="utf-8"), str(resolver), "exec"), namespace)
    current = submission("current", 2, "https://dev.openreview.net/forum?id=current")
    client = Client(current)

    assert namespace["resolve_previous_submission"](client, Journal(), current) is current
    assert "reject_self" not in resolver.read_text(encoding="utf-8")


def test_only_the_immediate_previous_round_is_reached():
    """Round three seats itself in round two and never walks back to round one."""
    round_two = submission("round-two", 2, "https://dev.openreview.net/forum?id=round-one")
    client = Client(round_two)
    load_helper()(
        client, Journal(),
        submission("round-three", 3, "https://dev.openreview.net/forum?id=round-two"),
    )
    assert client.writes == [("JMLR/Paper2/Action_Editors", ["JMLR/Paper3/Action_Editors"])]


def test_both_owners_include_the_membership_rule():
    assert INCLUDE in SUBMISSION_POSTPROCESS.read_text(encoding="utf-8")
    assert INCLUDE in AE_ASSIGNMENT_PROCESS.read_text(encoding="utf-8")


def test_membership_and_reviewer_policy_share_one_strict_resolver_owner():
    resolver = ROOT / "site_config/python_scripts/invitations/venue/previous_submission.py"
    reviewer_policy = (
        ROOT
        / "site_config/python_scripts/invitations/venue/under_review/previous_submission_reviewer_policy.py"
    )

    assert resolver.is_file()
    for owner in (SUBMISSION_POSTPROCESS, AE_ASSIGNMENT_PROCESS):
        assert RESOLVER_INCLUDE in owner.read_text(encoding="utf-8")
    reviewer_owners = (
        ROOT / "site_config/invitations/reviewers/assignment/process_functions/preprocess.py",
        ROOT / "site_config/invitations/reviewers/assignment/process_functions/process.py",
    )
    for owner in reviewer_owners:
        assert RESOLVER_INCLUDE in owner.read_text(encoding="utf-8")
    for dependent in (HELPER, reviewer_policy):
        source = dependent.read_text(encoding="utf-8")
        assert "urlsplit" not in source
        assert "parse_qsl" not in source


def test_no_prior_round_note_is_edited_for_access():
    source = HELPER.read_text(encoding="utf-8")
    assert "post_note_edit" not in source
    assert "readers" not in source
