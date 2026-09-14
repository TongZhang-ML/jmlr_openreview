"""Focused source contracts for the accepted JMLR-over-Journal deltas."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site_config"
DOCS = ROOT / "docs"


def text(relative):
    return (SITE / relative).read_text(encoding="utf-8")


def settings():
    return json.loads(text("openreview.json"))["defaults"]


def test_submission_uses_journal_authors_and_required_immutable_track():
    fields = settings()["request_form"]["submission_additional_fields"]
    assert "author_list" not in fields
    assert "authorids" not in fields  # Journal owns the standard profile picker and instructions.
    assert fields["track_id"]["value"]["param"] == {
        "type": "string", "input": "select", "enum": ["Regular", "OSS", "Award", "Previous track"],
        "default": "Regular", "optional": False,
    }
    assert fields["supplementary_material"]["value"]["param"]["maxSize"] == 10
    assert fields["code"]["value"]["param"] == {
        "type": "string",
        "regex": "^https?://.+$",
        "optional": True,
        "deletable": True,
    }
    assert fields["supplementary_material"]["readers"] == [
        "JMLR",
        "JMLR/Paper${4/number}/Action_Editors",
        "JMLR/Paper${4/number}/Reviewers",
        "JMLR/Paper${4/number}/Authors",
    ]
    submission_preprocess = text("python_scripts/invitations/venue/submission/preprocess.py")
    assert "Track is immutable after submission" in submission_preprocess
    assert "previous_JMLR_submission_url" in submission_preprocess
    assert "For a resubmission, select Previous track" in submission_preprocess
    assert "if requested != PREVIOUS_TRACK:" in submission_preprocess
    assert "note.content['track_id'] = {'value': inherited}" not in submission_preprocess
    submission_process = text("python_scripts/invitations/venue/submission/process.py")
    assert "NATIVE_JOURNAL_CALLBACK:process/author_submission_process.py" in submission_process
    assert submission_process.index("_native_author_submission_process(") < submission_process.index("post_note_edit(")
    submission_postprocess = text("python_scripts/invitations/venue/submission/postprocess.py")
    assert "previous_JMLR_submission_url" in fields
    assert "previous_JMLR_submission" not in fields
    assert not re.search(r"previous_JMLR_submission(?!_)", submission_preprocess)
    assert not re.search(r"previous_JMLR_submission(?!_)", submission_postprocess)
    assert "post_note_edit(" not in submission_postprocess
    assert "ensure_previous_submission_access_for_current_ae" in submission_postprocess
    assert "get_revision_id" in text("python_scripts/invitations/venue/submission/postprocess.py")
    assert "get_camera_ready_revision_id" in text("python_scripts/invitations/venue/post_acceptance/camera_ready_guidance.py")
    assert "get_eic_revision_id" in text("python_scripts/invitations/venue/accepted/postprocess.py")
    for callback in (
        "python_scripts/invitations/venue/submission/postprocess.py",
        "python_scripts/invitations/venue/post_acceptance/camera_ready_guidance.py",
        "python_scripts/invitations/venue/accepted/postprocess.py",
    ):
        assert "pop('code'" not in text(callback)
    assert "code" not in submission_preprocess
    assert "cover_letter" not in submission_preprocess
    assert "supplementary_material" not in submission_preprocess


def test_active_eligibility_is_public_and_expired_history_is_private():
    for name in ("regular_ineligible", "track_eligible"):
        invitation = json.loads(text(f"invitations/action_editors/{name}/invitation/invitation.json"))
        assert invitation["readers"] == ["everyone"]
        preprocess = text(f"invitations/action_editors/{name}/process_functions/preprocess.py")
        assert "['JMLR/Editors_In_Chief', edge.tail] if edge.ddate else ['everyone']" in preprocess
        assert "not edge.ddate and edge.tail not in active" in preprocess


def test_assignment_delegates_native_gates_with_continuity_but_no_track_exclusion():
    assignment = text("invitations/action_editors/assignment/process_functions/preprocess.py")
    continuity = assignment.index("continuity = not edge.ddate")
    native = assignment.index("_native_ae_assignment_preprocess(")
    assert continuity < native
    assert "Regular_Ineligible" not in assignment
    assert "Track_Eligible" not in assignment
    assert assignment.count("_native_ae_assignment_preprocess(") == 1
    assert "NATIVE_JOURNAL_CALLBACK:" in assignment
    assert "openreview.journal.Journal = lambda: journal" not in assignment
    assert "get_action_editors_id" in assignment
    assert "get_ae_max_papers" not in assignment
    assert "get_ae_custom_max_papers_id" not in assignment
    postprocess = text("python_scripts/invitations/venue/submission/postprocess.py")
    assert "compute_conflicts" in postprocess
    assert "get_ae_availability_id" not in postprocess
    assert "Regular_Ineligible" not in postprocess


def test_generic_recommendation_edge_guard_is_regular_only_but_author_action_is_skipped():
    assert settings()["request_form"]["skip_ac_recommendation"] is True
    recommendation = text("invitations/action_editors/recommendation/process_functions/preprocess.py")
    assert "only collected for Regular submissions" in recommendation
    assert "not collected for resubmissions" in recommendation
    assert "Regular_Ineligible" in recommendation
    assert "Assignment_Availability" not in recommendation
    lifecycle = (DOCS / "workflow/lifecycle.md").read_text(encoding="utf-8")
    assignment = (DOCS / "workflow/assignment-pages.md").read_text(encoding="utf-8")
    assert "Authors are not required to recommend Action Editors" in lifecycle
    assert "recommend three Action Editors" not in lifecycle
    assert "No author AE recommendations are required or fabricated" in assignment


def test_only_permitted_decisions_can_use_previous_track():
    decision_fields = settings()["request_form"]["decision_additional_fields"]
    resubmission = decision_fields["resubmission_of_major_revision"]
    assert decision_fields["recommendation"]["value"]["param"]["enum"] == [
        "Accept as is", "Accept with minor revision", "Reject"
    ]
    assert resubmission["value"]["param"] == {
        "type": "string",
        "enum": ["Reject with encouragement to resubmit"],
        "input": "checkbox",
        "optional": True,
        "deletable": True,
    }
    preprocess = text("python_scripts/invitations/venue/submission/preprocess.py")
    rejected = text("invitations/venue/rejected/process_functions/process.py")
    assert "available only for Regular papers" not in preprocess
    assert "For a resubmission, select Previous track" in preprocess
    assert "does not permit resubmission" in preprocess
    assert "resubmission_of_major_revision" in preprocess
    assert "resubmission_of_major_revision" in rejected
    assert "latest_active_ae_decision" in rejected
    assert "Paper{submission.number}/-/Resubmission" not in rejected
    assert "decision_reject_with_resubmission.txt" in rejected
    assert "decision_reject_without_resubmission.txt" in rejected


def test_resubmission_uses_visible_native_field_without_custom_route():
    field = settings()["request_form"]["submission_additional_fields"][
        "previous_JMLR_submission_url"
    ]
    rejected = text("invitations/venue/rejected/process_functions/process.py")
    assert "hidden" not in field["value"]["param"]
    assert field["value"]["param"]["optional"] is True
    assert not (SITE / "global_settings/jmlr_meta.js").exists()
    assert not (SITE / "python_scripts/invitations/venue/resubmission/web.js").exists()
    assert "PYTHON_SCRIPT_JSON:invitations/venue/resubmission/web.js" not in rejected


def test_ae_removal_blocks_active_assignments_and_privatises_history():
    guard = text("invitations/venue/manage_action_editors/process_functions/preprocess.py")
    cleanup = text("invitations/venue/manage_action_editors/process_functions/process.py")
    assert "journal.is_active_submission" in guard
    assert "Reassign active papers" in guard
    assert "readers=['JMLR/Editors_In_Chief', member]" in cleanup
    assert "get_ae_availability_id" not in cleanup


def test_ae_manager_does_not_load_or_filter_availability():
    web = text("invitations/venue/manage_action_editors/web/web.js")
    assert "Assignment_Availability" not in web
    assert 'data-track="' in web
    assert "JMLR/Action_Editors/-/Track_Eligible" in web
    assert "jmlr-save" in web
    assert "jmlr-remove" in web
    assert "Webfield2.api.post" in web
    assert "/groups/edits?awaitProcess=true" in web
    assert "tracks = ['Regular']" in web
    assert "preferredEmail" in web
def test_eic_compatibility_console_uses_exact_assignment_queries_and_tabs():
    web = text("global_settings/jmlr_eic_compatibility_landing.js")

    for destination in (
        "actionEditors + '/-/Assignment'",
        "JMLR/Reviewers/-/Assignment",
        "/forum?id={{PROD_JOURNAL_ID}}",
        "JMLR/Reviewers/-/Reviewer_Report",
        "'/group/edit?id=' + encodeURIComponent(eic)",
        "'/group/edit?id=' + encodeURIComponent(reviewers)",
        "'/group/edit?id=' + encodeURIComponent(productionEditors)",
        "JMLR%2F-%2FManage_Action_Editors",
        "['Edit Action Editors', '/invitation?id=JMLR%2F-%2FManage_Action_Editors']",
        "['Edit Action Editor availability and assignments', aeBrowser]",
    ):
        assert destination in web

    assert "JMLR/Reviewers/-/Reviewer_Report" in web
    assert "Webfield2.ui.setup('#group-container'" in web
    assert "JMLR Editors-in-Chief Console" in web
    assert "tabs: ['Pending Tasks', 'All Submissions', 'Assignments', 'Recruitment', 'Role Management']" in web
    assert "Webfield2.api.getAllSubmissions(submissionInvitation, { domain: venue })" in web
    assert "Webfield2.api.get('/invitations', {" in web
    assert "invitee: eic, domain: venue, expired: false, select: 'id', stream: true" in web
    assert "Webfield2.api.get('/edges', { invitation: aeAssignment, domain: venue, stream: true })" in web
    assert "Webfield2.api.get('/edges', { invitation: reviewerAssignment, domain: venue, stream: true })" in web
    assert "invitation: publicationState, label: 'Ready', domain: venue, stream: true" in web
    assert "invitation: publicationState, label: 'Published', domain: venue, stream: true" in web
    assert "states[0].label === 'Published' ? 'Published' : 'Camera Ready'" in web
    assert "missing, duplicate, or invalid publication state" in web
    assert "jmlr-assignment-search" in web
    assert "jmlr-stage-filter" in web
    assert "data-stage" in web
    assert "No Editors-in-Chief tasks require action" in web
    assert "Webfield2.ui.done()" in web
    assert "Manage Action Editor availability" not in web

    for forbidden in (
        "prefix:",
        "$.get",
        "fetch(",
        "Active Papers",
        "Proposed Action Editor assignments",
        "'/assignments?group='",
        '"/assignments?group=',
        "list-inline mb-0",
    ):
        assert forbidden not in web


def test_production_is_private_explicit_state_edge():
    postprocess = text("python_scripts/invitations/venue/accepted/postprocess.py")
    invitation = json.loads(text("invitations/venue/publication_state/invitation/invitation.json"))
    edge = json.loads(text("invitations/venue/publication_state/edge/edge.json"))
    readers = ["JMLR/Editors_In_Chief", "JMLR/Production_Editors"]
    assert invitation["readers"] == readers
    assert invitation["writers"] == ["JMLR"]
    assert invitation["invitees"] == ["JMLR", *readers]
    assert edge["readers"] == readers
    assert edge["writers"] == readers
    assert "client.post_message" not in postprocess
    assert "grant_production_editor_final_file_access" in postprocess
    assert "Publication_State" in postprocess
    assert "Publication_Status" not in postprocess
    assert "get_jmlr_publication_metadata" in postprocess
    assert "Publication_Metadata" in postprocess


def test_active_publication_docs_use_explicit_state_and_root_file_terms():
    owners = (
        "index.md", "workflow/lifecycle.md", "workflow/actions/publication.md",
        "workflow/actions/publication-controls.md",
        "workflow/consoles/production-editor.md", "roles/production-editors.md",
    )
    active = {name: (DOCS / name).read_text(encoding="utf-8") for name in owners}
    for name, body in active.items():
        lowered = " ".join(body.lower().split())
        for occurrence in re.finditer(r"\bbundle\b", lowered):
            prefix = lowered[max(0, occurrence.start() - 120):occurrence.start()]
            assert re.search(r"\b(?:no|not|without|never|neither)\b[^.]{0,100}$", prefix), (
                f"{name} retains positive bundle wording"
            )
    combined = "\n".join(active.values())
    assert "Publication_State" in combined
    assert "accepted root" in combined
    assert "publication.json" in combined


def test_publication_state_edge_binds_accepted_root_to_venue():
    edge = json.loads(text("invitations/venue/publication_state/edge/edge.json"))
    assert edge["head"]["param"]["withInvitation"] == "JMLR/-/Submission"
    assert edge["tail"] == {"param": {"type": "group", "const": "JMLR"}}
    assert edge["label"]["param"]["enum"] == ["Ready", "Published"]
    preprocess = text("python_scripts/invitations/venue/publication_state/preprocess.py")
    assert "submission = client.get_note(edge.head)" in preprocess
    assert "journal.accepted_venue_id" in preprocess
    assert "client.get_edges" in preprocess


def test_no_publication_projection_or_track_website_alias_remains():
    config = settings()
    assert all("publication" not in track for track in config["tracks"].values())

    postprocess = text("python_scripts/invitations/venue/accepted/postprocess.py")
    assert "publication_metadata.py" not in postprocess
    assert "TRACK_PUBLICATION_POLICY_JSON" not in postprocess


def test_every_python_delta_compiles():
    for path in SITE.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "openreview.journal.Journal()" not in source
        compile(source, str(path), "exec")


def test_a_jmlr_submission_is_never_released_publicly_on_openreview():
    """Publication happens on jmlr.org; the OpenReview record stays restricted.

    ``release_submission_after_acceptance`` defaults to True in
    ``openreview.journal``, which would publish the accepted note and rewrite
    every review to ``everyone`` at acceptance.
    """
    request_form = settings()["request_form"]
    assert request_form["submission_public"] is False
    assert request_form["release_submission_after_acceptance"] is False
