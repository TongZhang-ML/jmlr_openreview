"""Unit coverage for the JMLR-owned camera-ready metadata helper."""

import datetime
import pytest
from types import SimpleNamespace
from pathlib import Path


SITE = Path(__file__).resolve().parents[2] / "site_config"
SOURCE = SITE / "python_scripts/invitations/venue/camera_ready_template_fields.py"
AUTHOR_GUIDANCE = SITE / "python_scripts/invitations/venue/post_acceptance/camera_ready_guidance.py"
VERIFICATION_CALLBACK = SITE / "python_scripts/invitations/venue/camera_ready_revision/postprocess.py"
VERIFICATION_TEMPLATE = SITE / "message_templates/ae/camera_ready_verification_checklist.txt"
AUTHOR_GUIDANCE_TEMPLATE = SITE / "message_templates/author/camera_ready_guidance.txt"
NAMESPACE = {}
exec(SOURCE.read_text(encoding="utf-8"), NAMESPACE)
get_camera_ready_template_fields = NAMESPACE["get_camera_ready_template_fields"]
get_jmlr_submission_dates = NAMESPACE["get_jmlr_submission_dates"]
get_jmlr_publication_metadata = NAMESPACE["get_jmlr_publication_metadata"]
get_latest_accepted_decision = NAMESPACE["get_latest_accepted_decision"]


def millis(year, month, day):
    value = datetime.datetime(year, month, day, tzinfo=datetime.timezone.utc)
    return int(value.timestamp() * 1000)


def note(note_id, number, created, previous=None):
    content = {"authors": {"value": ["Jane O’Brien", "Alex A&B"]}}
    if previous:
        content["previous_JMLR_submission_url"] = {
            "value": f"https://openreview.net/forum?id={previous}"
        }
    return SimpleNamespace(
        id=note_id, forum=note_id, domain="JMLR", number=number, cdate=created, tcdate=created, content=content
    )


def camera_ready_context(current, ancestors=(), members=("~Handling_Editor1",)):
    paper_group = f"JMLR/Paper{current.number}/Action_Editors"
    profile = SimpleNamespace(content={"names": [
        {"fullname": "Earlier Name"},
        {"fullname": "Renée D_Example", "preferred": True},
    ]})
    client = SimpleNamespace(
        get_group=lambda group_id: {paper_group: SimpleNamespace(members=list(members))}[group_id],
        get_profile=lambda profile_id: {"~Handling_Editor1": profile}[profile_id],
        get_note=lambda note_id: {note.id: note for note in ancestors}[note_id],
    )
    journal = SimpleNamespace(
        short_name="JMLR",
        get_action_editors_id=lambda number: f"JMLR/Paper{number}/Action_Editors",
    )
    return client, journal


def test_fields_follow_submission_chain_and_pad_paper_number():
    original = note("original", 17, millis(2024, 5, 2))
    current = note("current", 6727, millis(2026, 3, 9), previous="original")
    decision = SimpleNamespace(cdate=millis(2026, 8, 15), tcdate=millis(2026, 8, 15))
    decision.signatures = ["JMLR/Editors_In_Chief"]
    client, journal = camera_ready_context(current, [original])

    assert get_camera_ready_template_fields(client, journal, current, decision) == {
        "camera_ready_submitted": "5/24",
        "camera_ready_revised": "3/26",
        "camera_ready_accepted": "8/26",
        "camera_ready_accepted_year": 2026,
        "camera_ready_publication_year": 2026,
        "camera_ready_published": "9/26",
        "camera_ready_volume": 27,
        "camera_ready_editor": "Renée D_Example",
        "camera_ready_publication_id": "26-06727",
        "camera_ready_public_url": "https://www.jmlr.org/papers/v27/26-06727.html",
        "camera_ready_dates_block": (
            r"\jmlrheading{27}{2026}{1-\pageref{LastPage}}"
            r"{5/24; Revised 3/26}{9/26}{26-06727}{Jane O’Brien and Alex A\&B}"
            "\n"
            r"\editor{Renée D\_Example}"
        ),
    }


@pytest.mark.parametrize("accepted_month,published", [(1,"2/26"), (2,"3/26"), (11,"12/26"), (12,"1/27")])
def test_printed_publication_month_follows_acceptance(accepted_month, published):
    current = note("paper", 17, millis(2025, 12, 1))
    client, journal = camera_ready_context(current)
    decision = SimpleNamespace(tcdate=millis(2026, accepted_month, 28))
    fields = get_camera_ready_template_fields(client, journal, current, decision)
    volume = 28 if accepted_month == 12 else 27
    year = 2027 if accepted_month == 12 else 2026
    assert fields["camera_ready_accepted"] == f"{accepted_month}/26"
    assert fields["camera_ready_dates_block"].startswith(rf"\jmlrheading{{{volume}}}{{{year}}}")
    paper_id = "27-00017" if accepted_month == 12 else "26-00017"
    assert fields["camera_ready_publication_id"] == paper_id
    assert f"{{{published}}}{{{paper_id}}}" in fields["camera_ready_dates_block"]
    assert fields["camera_ready_public_url"].endswith(f"/v{volume}/{paper_id}.html")


def test_first_submission_uses_submission_month_as_revised_month():
    current = note("current", 123456, millis(2026, 3, 9))
    decision = SimpleNamespace(cdate=millis(2026, 8, 15), tcdate=millis(2026, 8, 15))
    client, journal = camera_ready_context(current)

    fields = get_camera_ready_template_fields(client, journal, current, decision)
    assert fields["camera_ready_submitted"] == "3/26"
    assert fields["camera_ready_revised"] == "3/26"
    assert fields["camera_ready_accepted_year"] == 2026
    assert fields["camera_ready_volume"] == 27
    assert fields["camera_ready_publication_id"] == "26-23456"


@pytest.mark.parametrize("members", [[], ["~Editor_A1", "~Editor_B1"]])
def test_missing_or_ambiguous_editor_does_not_generate_an_incorrect_credit(members):
    current = note("current", 42, millis(2026, 3, 9))
    client, journal = camera_ready_context(current, members=members)
    with pytest.raises(ValueError, match="handling Action Editor"):
        get_camera_ready_template_fields(client, journal, current, current)


def test_multiple_ae_group_members_use_the_assigned_editor_on_the_submission():
    current = note("current", 42, millis(2026, 3, 9))
    current.content["assigned_action_editor"] = {"value": "~Handling_Editor1"}
    client, journal = camera_ready_context(current, members=["~Other_Editor1", "~Handling_Editor1"])
    fields = get_camera_ready_template_fields(client, journal, current, current)
    assert fields["camera_ready_editor"] == "Renée D_Example"


def test_previous_link_with_reordered_query_preserves_original_submission_date():
    original = note("original", 17, millis(2024, 5, 2))
    current = note("current", 18, millis(2026, 3, 9))
    current.content["previous_JMLR_submission_url"] = {
        "value": "https://openreview.net/forum?noteId=reply&id=original"
    }
    decision = SimpleNamespace(tcdate=millis(2026, 8, 15))
    client = SimpleNamespace(get_note=lambda note_id: {"original": original}[note_id])
    result = get_jmlr_submission_dates(client, SimpleNamespace(short_name="JMLR"), current, decision)
    assert result["submitted"] == "5/24"


@pytest.mark.parametrize("attribute,value", [("forum","other-root"), ("domain","OtherJournal")])
def test_previous_link_must_resolve_to_a_submission_root_in_the_same_venue(attribute, value):
    previous = note("original", 1, millis(2024, 1, 1))
    setattr(previous, attribute, value)
    current = note("current", 2, millis(2026, 1, 1), previous="original")
    client, journal = camera_ready_context(current, [previous])
    with pytest.raises(ValueError, match="previous submission original"):
        get_jmlr_submission_dates(client, journal, current, current)


def test_unreadable_earlier_round_blocks_metadata_until_lookup_succeeds():
    original = note("original", 1, millis(2024, 1, 1))
    middle = note("middle", 2, millis(2025, 1, 1), previous="original")
    current = note("current", 3, millis(2026, 1, 1), previous="middle")
    available = {"middle": middle}
    client = SimpleNamespace(get_note=available.__getitem__)
    journal = SimpleNamespace(short_name="JMLR")
    with pytest.raises(RuntimeError, match="previous submission original linked from middle"):
        get_jmlr_publication_metadata(client, journal, current, current)
    available["original"] = original
    assert get_jmlr_publication_metadata(client, journal, current, current)["submitted"] == "1/24"


@pytest.mark.parametrize("query", ["noteId=reply", "id=current", "id=one&id=two"])
def test_invalid_or_cyclic_previous_link_blocks_metadata(query):
    current = note("current", 3, millis(2026, 1, 1))
    current.content["previous_JMLR_submission_url"] = {"value": f"https://openreview.net/forum?{query}"}
    client, journal = camera_ready_context(current)
    with pytest.raises(ValueError, match="previous submission"):
        get_jmlr_submission_dates(client, journal, current, current)


def test_dates_use_oldest_link_current_round_and_final_acceptance():
    original = note("original", 1, millis(2023, 2, 1))
    middle = note("middle", 2, millis(2024, 6, 2), previous="original")
    current = note("current", 3, millis(2026, 4, 3), previous="middle")
    accepted = SimpleNamespace(
        cdate=millis(2026, 8, 4), tcdate=millis(2026, 8, 4)
    )
    notes = {"original": original, "middle": middle}
    client = SimpleNamespace(get_note=lambda note_id: notes[note_id])
    journal = SimpleNamespace(short_name="JMLR")

    assert get_jmlr_submission_dates(
        client, journal, current, accepted
    ) == {
        "submitted": "2/23",
        "revised": "4/26",
        "accepted": "8/26",
    }

    assert get_jmlr_publication_metadata(
        client, journal, current, accepted
    ) == {
        "submitted": "2/23",
        "revised": "4/26",
        "accepted": "8/26",
        "id": "26-00003",
        "public_urls": {
            "abstract": "https://www.jmlr.org/papers/v27/26-00003.html"
        },
    }


def test_latest_accepted_decision_ignores_rejections_and_uses_last_acceptance():
    submission = note("current", 3, millis(2026, 4, 3))
    rejected = SimpleNamespace(
        tcdate=millis(2026, 5, 1), cdate=millis(2026, 5, 1),
        content={"recommendation": {"value": "Reject"}},
    )
    first_accept = SimpleNamespace(
        tcdate=millis(2026, 6, 1), cdate=millis(2026, 6, 1),
        content={"recommendation": {"value": "Accept with minor revision"}},
    )
    last_accept = SimpleNamespace(
        tcdate=millis(2026, 7, 1), cdate=millis(2026, 7, 1),
        content={"recommendation": {"value": "Accept as is"}},
    )
    client = SimpleNamespace(
        get_notes=lambda **_kwargs: [first_accept, rejected, last_accept]
    )
    journal = SimpleNamespace(
        get_ae_decision_id=lambda number: f"JMLR/Paper{number}/-/Decision"
    )

    assert get_latest_accepted_decision(
        client, journal, submission
    ) is last_accept


def test_jmlr_callbacks_embed_deployable_camera_ready_helper():
    helper = SOURCE
    expected_include = "PYTHON_SCRIPT_FILE:invitations/venue/camera_ready_template_fields.py"

    assert "get_camera_ready_template_fields" in helper.read_text(encoding="utf-8")
    for relative in (
        "python_scripts/invitations/venue/post_acceptance/camera_ready_guidance.py",
        "python_scripts/invitations/venue/camera_ready_revision/postprocess.py",
    ):
        callback = (SITE / relative).read_text(encoding="utf-8")
        assert expected_include in callback
        assert "openreview.journal.get_camera_ready_template_fields" not in callback
        assert "template_field_namespace" not in callback


def test_camera_ready_helper_private_name_is_safe_for_direct_assembly():
    camera_fields = SOURCE.read_text(encoding="utf-8")

    assert "def _camera_ready_content_value" in camera_fields
    assert "def _content_value" not in camera_fields


def test_exact_fields_stay_on_jmlr_owned_invitation_descriptions():
    author = (SITE / "python_scripts/invitations/venue/post_acceptance/camera_ready_guidance.py").read_text()
    verification = VERIFICATION_TEMPLATE.read_text()
    callback = VERIFICATION_CALLBACK.read_text()

    assert "camera_ready_dates_block" in author
    assert "{dates_block}" in verification
    for marker in ("camera_ready_submitted", "camera_ready_revised", "camera_ready_published"):
        assert marker in callback
    assert "{paper_url}" in verification
    assert "MESSAGE_TEMPLATE_JSON:ae/camera_ready_verification_checklist.txt" in callback


def test_consumers_use_shared_identity_fields_without_local_constructors():
    consumers = {
        name: (SITE / name).read_text(encoding="utf-8")
        for name in (
            "python_scripts/invitations/venue/post_acceptance/camera_ready_guidance.py",
            "python_scripts/invitations/venue/camera_ready_revision/postprocess.py",
        )
    }

    assert "camera_ready_dates_block" in consumers[
        "python_scripts/invitations/venue/post_acceptance/camera_ready_guidance.py"
    ]
    for name in ("python_scripts/invitations/venue/camera_ready_revision/postprocess.py",):
        assert "camera_ready_publication_year" in consumers[name]
        assert "camera_ready_volume" in consumers[name]
        assert "camera_ready_publication_id" in consumers[name]
    for source in consumers.values():
        assert "dates_block = (" not in source
        assert "publication_id = f'" not in source
        assert "accepted_year = datetime.datetime.fromtimestamp" not in source


def test_author_guidance_formatter_preserves_exact_paper_specific_instructions():
    source = AUTHOR_GUIDANCE.read_text().replace(
        '"{{MESSAGE_TEMPLATE_JSON:author/camera_ready_guidance.txt}}"',
        repr(AUTHOR_GUIDANCE_TEMPLATE.read_text(encoding="utf-8")),
    )
    namespace = {}
    exec(compile(source, str(AUTHOR_GUIDANCE), "exec"), namespace)

    description = namespace["build_author_camera_ready_description"](
        "Upload the final PDF.",
        "https://www.jmlr.org/format/authors-guide.html",
        r"\jmlrheading{example}" + "\n" + r"\editor{Casey Editor}",
    )

    assert description.startswith("Upload the final PDF.\n\n**Prepare your PDF**")
    assert "Follow the instructions on this form for any details that differ from the guide." in description
    assert "https://www.jmlr.org/format/format.html#template-section" in description
    assert "https://www.jmlr.org/format/authors-guide.html" in description
    assert "lastpage" in description
    assert "```latex\n" + r"\jmlrheading{example}" + "\n" + r"\editor{Casey Editor}" + "\n```" in description
    assert "Do not write a manual" not in description


def test_ae_verification_guidance_formatter_preserves_the_complete_checklist():
    fields = {
        "camera_ready_accepted_year": 2026,
        "camera_ready_publication_year": 2026,
        "camera_ready_published": "9/26",
        "camera_ready_volume": 27,
        "camera_ready_publication_id": "26-00007",
        "camera_ready_dates_block": "DATES BLOCK",
        "camera_ready_submitted": "1/25",
        "camera_ready_revised": "2/26",
        "camera_ready_accepted": "8/26",
    }

    template = VERIFICATION_TEMPLATE.read_text()
    description = template.format(
        recommendation="Accept with minor revision",
        title="Accepted title",
        editor="Casey Editor",
        author_guidelines_url="https://www.jmlr.org/format/authors-guide.html",
        dates_block=fields["camera_ready_dates_block"],
        volume=fields["camera_ready_volume"],
        publication_year=fields["camera_ready_publication_year"],
        submitted=fields["camera_ready_submitted"],
        revised=fields["camera_ready_revised"],
        published=fields["camera_ready_published"],
        paper_id=fields["camera_ready_publication_id"],
        paper_url="http://jmlr.org/papers/v27/26-00007.html",
    ).rstrip("\n")
    assert not description.endswith("\n")

    for expected in (
        "Decision: Accept with minor revision",
        "Accepted OpenReview title: Accepted title",
        "DATES BLOCK",
        "Journal of Machine Learning Research 27 (2026)",
        "Submitted 1/25; Revised 2/26; Published 9/26",
        "Publication identifier is 26-00007",
        "http://jmlr.org/papers/v27/26-00007.html",
        "Casey Editor",
        "Camera-ready revision summary Official Comment",
    ):
        assert expected in description
