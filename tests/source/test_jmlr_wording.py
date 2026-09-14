"""JMLR names must not change native decision validity or unrelated failures."""
import itertools
import json
import os
import re
from pathlib import Path
from types import SimpleNamespace

import openreview
import pytest

ROOT = Path(__file__).resolve().parents[2]
NATIVE = Path(os.environ.get('JMLR_OPENREVIEW_PY_ROOT', ROOT.parent / 'openreview-py')) / 'openreview/journal/process/submission_decision_pre_process.py'
SOURCE = ROOT / 'site_config/python_scripts/invitations/venue/decision/preprocess.py'


def functions():
    namespace = {'openreview': openreview}
    exec(NATIVE.read_text().replace('def process(', 'def _native_decision_preprocess(', 1), namespace)
    exec(SOURCE.read_text(), namespace)
    return namespace


@pytest.mark.parametrize('recommendation,claims,audience,certifications', list(itertools.product(
    ['Reject', 'Accept as is', 'Accept with minor revision'], ['Yes', 'No'], ['Yes', 'No'], [[], ['test']])))
def test_native_validation_is_identical_except_journal_name(recommendation, claims, audience, certifications):
    namespace = functions()
    content = dict(recommendation=recommendation, claims_and_evidence=claims,
                   audience=audience, certifications=certifications)
    edit = SimpleNamespace(note=SimpleNamespace(content={k: {'value': v} for k,v in content.items()}))
    try:
        namespace['_native_decision_preprocess'](None, edit, None)
    except openreview.OpenReviewException as expected:
        with pytest.raises(openreview.OpenReviewException) as actual:
            namespace['process'](None, edit, None)
        assert str(actual.value) == str(expected).replace('TMLR criteria', 'JMLR criteria')
    else:
        assert namespace['process'](None, edit, None) is None


def test_structured_service_errors_are_not_rewritten():
    namespace = functions()
    error = openreview.OpenReviewException({'status': 503, 'message': 'TMLR criteria'})
    def fail(*args):
        raise error
    namespace['_native_decision_preprocess'] = fail
    with pytest.raises(openreview.OpenReviewException) as actual:
        namespace['process'](None, None, None)
    assert actual.value is error


def test_jmlr_website_urls_do_not_point_to_tmlr():
    config = json.loads((ROOT / 'site_config/openreview.json').read_text())
    urls = config['defaults']['request_form']['website_urls']
    assert urls['editorial_policies'] == 'https://jmlr.org/author-info.html'
    assert all('/tmlr' not in value.lower() for value in urls.values())


def test_decision_preprocessor_is_wired():
    config = json.loads((ROOT / 'site_config/invitations/venue/decision/invitation/invitation.json').read_text())
    assert config['content']['preprocess_script']['value'] == '{{PYTHON_SCRIPT_JSON:invitations/venue/decision/preprocess.py}}'


def test_owned_sources_have_no_unreviewed_tmlr_identity():
    allowed = {
        ROOT/'scripts/helpers/auth.py': ("name: 'TMLR Resubmission'",),
        SOURCE: ('TMLR criteria',),
    }
    for tree in (ROOT/'site_config', ROOT/'scripts'):
        for path in tree.rglob('*'):
            if path.is_file() and path.suffix in {'.py','.js','.json','.txt','.html'}:
                text = path.read_text()
                checked = text
                for literal in allowed.get(path, ()):
                    checked = checked.replace(literal, '<native localization input>')
                assert not re.search(r'\btmlr\b|transactions on machine learning', checked, re.I), str(path.relative_to(ROOT))
                if path.suffix in {'.py','.js'}:
                    assert 'update_solicit_review(' not in text


def test_onboarding_matches_jmlr_policy_not_tmlr_defaults():
    overlay = json.loads((ROOT/'site_config/invitations/reviewers/responsibility_acknowledgement/invitation/invitation.json').read_text())
    fields = overlay['edit']['invitation']['edit']['note']['content']
    assert set(fields) == {'paper_assignment','review_process','submissions','acceptance_criteria','action_editor_visibility'}
    texts = {k:v['value']['param']['enum'][0] for k,v in fields.items()}
    assert 'deadline shown in my assignment' in texts['review_process']
    assert 'recommendation' not in texts['review_process']
    assert 'may consider substantive extensions' in texts['submissions']
    assert 'significance' in texts['acceptance_criteria']
    assert 'authors are visible to reviewers' in texts['action_editor_visibility']
    assert 'configured anonymity' in texts['action_editor_visibility']
    assert 'not anonymous' not in json.dumps(fields)
    assert 'double blind' not in json.dumps(fields)


def test_stored_form_copy_links_to_configured_jmlr_guidance():
    forms = json.loads((ROOT/'site_config/global_settings/journal_forms.json').read_text())
    config = json.loads((ROOT/'site_config/openreview.json').read_text())
    urls = config['defaults']['request_form']['website_urls']
    assert set(forms) == {'Acknowledgement of reviewer responsibility','Reviewer Report'}
    for text in forms.values():
        assert 'JMLR' in text and urls['editorial_board'] in text
        assert not re.search(r'\btmlr\b',text,re.I)
    intro = forms['Acknowledgement of reviewer responsibility']
    for key in ('reviewer_guide','editorial_policies','faq'):
        assert urls[key] in intro


def test_review_approval_localizes_guidance_without_changing_native_controls():
    overlay = json.loads((ROOT/'site_config/invitations/venue/review_approval/invitation/invitation.json').read_text())
    guidance = overlay['edit']['invitation']['edit']['note']['content']
    assert guidance == {'under_review': {'description':
        "Determine whether this submission is appropriate for review at JMLR or should be desk rejected. "
        "Consider JMLR's submission requirements and the paper's scope and suitability for review."}}
    assert set(overlay['edit']) == {'invitation'}
    assert set(overlay['edit']['invitation']) == {'edit'}
    assert set(overlay['edit']['invitation']['edit']) == {'note'}
    assert set(overlay['edit']['invitation']['edit']['note']) == {'content'}
