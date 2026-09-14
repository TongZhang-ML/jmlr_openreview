from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site_config"
WEB = SITE / "global_settings/production_editor_console_webfield.js"


def source():
    return WEB.read_text(encoding="utf-8")


def test_worklist_has_ready_and_published_tabs_with_one_completion_action():
    web = source()
    assert "tabs: ['Ready', 'Published']" in web
    assert web.count('>Mark published</button>') == 1
    assert "Download publication.json" in web
    assert "JMLR publication page" not in web
    assert "jmlr_publication_url" not in web
    assert "Download publication.json" in web


def test_ready_is_derived_from_explicit_state_label():
    web = source()
    assert "stateByHead[paper.id].label === 'Ready'" in web
    assert "venueid" in web
    assert "Publication_Status" not in web
    assert "statusFor" not in web


def test_published_is_derived_from_explicit_state_label():
    web = source()
    assert "stream: true" in web
    assert "var active = function (edge) { return edge && !edge.ddate; };" in web
    assert "stateByHead[paper.id].label === 'Published'" in web
    assert "accepted paper has missing publication state" in web.lower()


def test_downloads_are_lazy_authenticated_and_root_owned():
    web = source()
    assert "var apiUrl = '{{API_URL}}'" in web
    assert "papersById[tr.attr('data-paper-id')]" in web
    assert "apiUrl + '/pdf?id=' + encodeURIComponent(paper.id)" in web
    assert "apiUrl + '/attachment?id=' + encodeURIComponent(paper.id)" in web
    assert "paper.content && paper.content.pdf" in web
    assert "paper.content && paper.content.supplementary_material" in web
    assert "return fetch(url, {credentials: 'include'})" in web
    assert "URL.createObjectURL(blob)" in web
    assert "setTimeout(function () { URL.revokeObjectURL(objectUrl); }, 1000)" in web
    assert "venue + '/-/Publication_Metadata'" in web
    assert "JSON.parse(edge.label)" in web
    assert "JSON.stringify(metadata, null, 2)" in web
    # Identity, dates, and the expected URL belong to publication.json and the
    # paper footer; the worklist row must not repeat them.
    for field in ("Submitted / Revised / Accepted", "Publication ID", "Expected JMLR paper URL"):
        assert field not in web
    assert "Publication metadata is unavailable." in web


def test_optional_supplement_requires_a_stored_value_not_only_field_metadata():
    web = source()
    assert "if (field && typeof field === 'object')" in web
    assert "Object.prototype.hasOwnProperty.call(field, 'value') ? field.value : fallback" in web
    assert "var supplement = value(paper.content && paper.content.supplementary_material, '');" in web


def test_mark_published_updates_same_edge_and_validates_write_response():
    web = source()
    lookup = "Webfield2.api.get('/edges', {invitation: stateInvitation, head: paperId, tail: venue, label: 'Ready'})"
    post = "Webfield2.api.post('/edges'"
    assert lookup in web
    assert post in web
    assert web.index(lookup) < web.index(post)
    assert "existing.length !== 1 || existing[0].id !== state.id" in web
    assert "id: state.id, invitation: stateInvitation" in web
    assert "label: 'Published'" in web
    assert "publishedState.id !== state.id" in web
    assert "publishedState.head !== paperId" in web
    assert "publishedState.tail !== venue" in web
    assert "publishedState.label !== 'Published'" in web
    assert "getAllEdges(stateInvitation, 'Ready')" in web
    assert "getAllEdges(stateInvitation, 'Published')" in web


def test_public_design_owns_presence_semantics_and_root_downloads():
    paths = (
        "docs/roles/production-editors.md",
        "docs/workflow/consoles/production-editor.md",
        "docs/workflow/actions/publication.md",
        "docs/workflow/actions/camera-ready-revision.md",
        "docs/workflow/actions/publication-controls.md",
    )
    bodies = [(ROOT / path).read_text(encoding="utf-8") for path in paths]
    combined = "\n".join(bodies)
    assert "Publication_State" in combined
    assert "accepted root" in combined
    assert "Ready" in combined and "Published" in combined
    for obsolete in ("Publication_Status", "downloads publication metadata"):
        assert obsolete not in combined
    assert "publication.json" in combined
    assert "worklist row does not repeat the metadata values" in combined
    assert "final OpenReview record restricted" in combined
    assert "worklist displays the values" not in combined
