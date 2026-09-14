"""Executable contracts for native-form JMLR resubmission validation."""

from pathlib import Path
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site_config"
SOURCE = SITE / "python_scripts/invitations/venue/submission/preprocess.py"


class OpenReviewException(Exception):
    pass


class Journal:
    venue_id = "JMLR"
    rejected_venue_id = "JMLR/Rejected"

    def get_author_submission_id(self):
        return "JMLR/-/Submission"

    def get_authors_id(self, number):
        return f"JMLR/Paper{number}/Authors"

    def get_ae_decision_id(self, number):
        return f"JMLR/Paper{number}/-/Decision"


def content(**values):
    return {key: {"value": value} for key, value in values.items()}


def record(**values):
    return SimpleNamespace(**values)


def decision(note_id, *, tcdate, permitted=True, recommendation="Reject", ddate=None):
    return record(
        id=note_id,
        tcdate=tcdate,
        ddate=ddate,
        content=content(
            recommendation=recommendation,
            resubmission_of_major_revision=(
                "Reject with encouragement to resubmit" if permitted else None
            ),
        ),
    )


class Client:
    def __init__(self):
        self.journal = Journal()
        self.previous = record(
            id="previous",
            number=6,
            domain="JMLR",
            invitations=["JMLR/-/Submission"],
            content=content(venueid="JMLR/Rejected", track_id="Regular"),
        )
        self.current = None
        self.authors = ["~Author1"]
        self.decisions = [decision("decision-1", tcdate=10)]

    def get_note(self, note_id):
        if self.current is not None and note_id == self.current.id:
            return self.current
        if note_id == self.previous.id:
            return self.previous
        raise RuntimeError("not found")

    def get_group(self, group_id):
        if group_id == "JMLR/Tracks":
            return record(content={"tracks": {"value": "[]"}})
        assert group_id == "JMLR/Paper6/Authors"
        return record(members=list(self.authors))

    def get_notes(self, invitation):
        assert invitation == "JMLR/Paper6/-/Decision"
        return list(self.decisions)


def load_process(client):
    rendered = SOURCE.read_text(encoding="utf-8")
    marker = "# {{PYTHON_SCRIPT_FILE:"
    while marker in rendered:
        prefix, remainder = rendered.split(marker, 1)
        include, suffix = remainder.split("}}", 1)
        rendered = (
            prefix
            + (SITE / "python_scripts" / include).read_text(encoding="utf-8")
            + suffix
        )
    openreview = record(
        OpenReviewException=OpenReviewException,
        journal=record(
            JournalRequest=record(get_journal=lambda *_args: client.journal)
        ),
    )
    namespace = {"openreview": openreview}
    exec(compile(rendered, str(SOURCE), "exec"), namespace)
    return namespace["process"]


def run(client, *, url="https://dev.openreview.net/forum?id=previous",
        actor="~Author1", track="Previous track", note_id=None, include_url=True,
        signatures=()):
    note_content = content(track_id=track)
    if include_url:
        note_content["previous_JMLR_submission_url"] = {"value": url}
    edit = record(
        tauthor=actor,
        signatures=list(signatures),
        note=record(id=note_id, content=note_content),
    )
    load_process(client)(client, edit, record())


@pytest.mark.parametrize(
    "url",
    [
        "not-a-url",
        "http://openreview.net/forum?id=previous",
        "https://example.org/forum?id=previous",
        "https://openreview.net/forum?id=previous&x=1",
        "https://openreview.net/forum?id=previous#fragment",
        " https://openreview.net/forum?id=previous",
    ],
)
def test_previous_link_requires_exact_canonical_forum_url(url):
    with pytest.raises(OpenReviewException, match="must be an OpenReview forum URL"):
        run(Client(), url=url)


def test_previous_link_must_resolve_to_a_jmlr_submission():
    client = Client()
    client.previous.domain = "Other"
    with pytest.raises(OpenReviewException, match="does not resolve to a JMLR"):
        run(client)


def test_only_a_previous_paper_author_may_link_it():
    client = Client()
    with pytest.raises(OpenReviewException, match="Only an author"):
        run(client, actor="~Other1")

    run(client, actor=None, signatures=("~Author1",))
    with pytest.raises(OpenReviewException, match="Only an author"):
        run(client, actor=None, signatures=("JMLR/Authors",))


def test_previous_paper_must_be_rejected():
    client = Client()
    client.previous.content["venueid"] = {"value": "JMLR/Under_Review"}
    with pytest.raises(OpenReviewException, match="not in the Rejected state"):
        run(client)


def test_latest_active_decision_is_deterministic_and_must_permit_resubmission():
    client = Client()
    client.decisions = [
        decision("decision-old", tcdate=9, permitted=True),
        decision("decision-z", tcdate=10, permitted=False),
        decision("decision-a", tcdate=10, permitted=True),
        decision("decision-deleted", tcdate=99, permitted=True, ddate=100),
    ]
    with pytest.raises(OpenReviewException, match="does not permit resubmission"):
        run(client)

    client.decisions[-3] = decision("decision-z", tcdate=10, permitted=True)
    run(client)


def test_previous_track_accepts_regular_or_managed_inheritance():
    client = Client()
    client.previous.content["track_id"] = {"value": "OSS"}
    run(client)

    with pytest.raises(OpenReviewException, match="select Previous track"):
        run(client, track="OSS")


def test_previous_track_requires_previous_url_and_url_requires_sentinel():
    with pytest.raises(OpenReviewException, match="requires the previous submission URL"):
        run(Client(), include_url=False)
    with pytest.raises(OpenReviewException, match="select Previous track"):
        run(Client(), track="Regular")


def test_previous_link_and_track_are_immutable_after_creation():
    client = Client()
    client.current = record(
        id="current",
        content=content(
            track_id="Regular",
            previous_JMLR_submission_url=(
                "https://dev.openreview.net/forum?id=previous"
            ),
        ),
    )
    run(client, note_id="current", track="Regular", include_url=False)

    with pytest.raises(OpenReviewException, match="Previous link is immutable"):
        run(
            client,
            note_id="current",
            url="https://openreview.net/forum?id=different", track="Regular",
        )
    with pytest.raises(OpenReviewException, match="Track is immutable"):
        run(client, note_id="current", track="OSS", include_url=False)


def test_valid_link_is_not_rewritten():
    client = Client()
    exact = "https://openreview.net/forum?id=previous"
    run(client, url=exact)
    assert client.previous.id == "previous"
