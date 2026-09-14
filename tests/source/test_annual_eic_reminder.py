"""Exercise the scheduled callback without installing jobs or sending email."""

from copy import deepcopy
import datetime
from pathlib import Path
from types import SimpleNamespace

import openreview
import pytest


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'site_config/python_scripts/invitations/venue/annual_eic_archive_reminder.py'
INVITATION_ID = 'JMLR/-/Annual_EIC_Archive_Reminder'


@pytest.fixture
def reminder(monkeypatch):
    namespace = {}
    exec(SOURCE.read_text(), namespace)
    current = openreview.api.Invitation(id=INVITATION_ID, content={
        'enabled': {'value': True}, 'message': {'value': 'Review the EIC archive instructions.'},
        'subject': {'value': '[JMLR] Annual AE assignment refresh {year}'}})
    messages, reads, journal_reads = [], [], []
    history = []
    def get_invitation(id):
        assert id == INVITATION_ID
        reads.append(id)
        return current
    def get_messages(**kwargs):
        assert kwargs['subject'].startswith('[JMLR] Annual AE assignment refresh ')
        assert kwargs['limit'] == 1
        return history
    def post_message(**kwargs):
        messages.append(kwargs)
    client = SimpleNamespace(get_invitation=get_invitation,
                             get_messages=get_messages, post_message=post_message)
    journal = SimpleNamespace(
        venue_id='JMLR', contact_info='editors@example.invalid',
        get_editors_in_chief_id=lambda: 'JMLR/Editors_In_Chief',
        get_meta_invitation_id=lambda: 'JMLR/-/Edit',
        get_message_sender=lambda: {'fromName': 'JMLR', 'fromEmail': 'jmlr-notifications@openreview.net'})
    def get_journal(actual_client, request_id):
        assert actual_client is client and request_id == '{{PROD_JOURNAL_ID}}'
        journal_reads.append(request_id)
        return journal
    monkeypatch.setattr(openreview.journal.JournalRequest, 'get_journal', get_journal)
    return SimpleNamespace(process=namespace['process'], current=current,
                           client=client, journal=journal, history=history,
                           messages=messages, reads=reads, journal_reads=journal_reads)


@pytest.mark.parametrize('enabled', [False, None, 'true', 'false', 1, {}, []])
def test_only_explicit_boolean_true_enables_email(reminder, enabled):
    reminder.current.content['enabled']['value'] = enabled
    assert reminder.process(reminder.client, reminder.current) == 'disabled'
    assert not reminder.messages and not reminder.journal_reads


def test_missing_switch_defaults_disabled(reminder):
    reminder.current.content.pop('enabled')
    assert reminder.process(reminder.client, reminder.current) == 'disabled'
    assert not reminder.messages


def test_live_disable_wins_over_stale_scheduled_payload(reminder):
    stale = deepcopy(reminder.current)
    reminder.current.content['enabled']['value'] = False
    assert reminder.process(reminder.client, stale) == 'disabled'
    assert reminder.reads == [INVITATION_ID] and not reminder.messages


@pytest.mark.parametrize('field', ['ddate', 'expdate'])
def test_deleted_or_expired_invitation_never_sends(reminder, field):
    setattr(reminder.current, field, 1)
    assert reminder.process(reminder.client, reminder.current) == 'inactive'
    assert not reminder.messages and not reminder.journal_reads


def test_enabled_reminder_uses_current_eic_group_and_native_message_authority(reminder):
    reminder.current.content['recipients'] = {'value': ['everyone']}
    assert reminder.process(reminder.client, reminder.current) == 'sent'
    assert len(reminder.messages) == 1
    message = reminder.messages[0]
    assert message['recipients'] == ['JMLR/Editors_In_Chief']
    assert message['invitation'] == 'JMLR/-/Edit'
    assert message['signature'] == 'JMLR'
    assert message['replyTo'] == 'editors@example.invalid'
    assert message['message'] == reminder.current.content['message']['value']
    assert reminder.journal_reads == ['{{PROD_JOURNAL_ID}}']


def test_existing_yearly_message_suppresses_routine_duplicate(reminder):
    reminder.history.append({'subject': 'existing'})
    assert reminder.process(reminder.client, reminder.current) == 'already_sent'
    assert not reminder.messages


@pytest.mark.parametrize('field', ['venue', 'eic_group'])
def test_wrong_journal_scope_never_sends(reminder, field):
    if field == 'venue':
        reminder.journal.venue_id = 'Other'
    else:
        reminder.journal.get_editors_in_chief_id = lambda: 'JMLR/Authors'
    with pytest.raises(ValueError, match='EIC group'):
        reminder.process(reminder.client, reminder.current)
    assert not reminder.messages


def test_wrong_invitation_never_reads_or_sends(reminder):
    with pytest.raises(ValueError, match='Unexpected'):
        reminder.process(reminder.client, SimpleNamespace(id='Other/-/Reminder'))
    assert not reminder.reads and not reminder.messages


@pytest.mark.parametrize('message', ['', ' ', None, 4])
def test_invalid_message_never_sends(reminder, message):
    reminder.current.content['message']['value'] = message
    with pytest.raises(ValueError, match='message is missing'):
        reminder.process(reminder.client, reminder.current)
    assert not reminder.messages


@pytest.mark.parametrize('subject', ['', 'No year', None, 4])
def test_subject_requires_a_year_to_keep_annual_messages_distinct(reminder, subject):
    reminder.current.content['subject']['value'] = subject
    with pytest.raises(ValueError, match='subject must include'):
        reminder.process(reminder.client, reminder.current)
    assert not reminder.messages


@pytest.mark.parametrize('operation', ['get_invitation', 'get_messages', 'post_message'])
def test_api_failure_is_propagated_without_retry_or_archiving(reminder, operation):
    calls = []
    def fail(*args, **kwargs):
        calls.append(operation)
        raise RuntimeError('service failure')
    setattr(reminder.client, operation, fail)
    with pytest.raises(RuntimeError, match='service failure'):
        reminder.process(reminder.client, reminder.current)
    assert calls == [operation] and not reminder.messages


@pytest.fixture
def utc_clock(monkeypatch):
    """Accelerate callback invocations, not the platform's cron scheduler."""
    real_datetime = datetime.datetime
    clock = SimpleNamespace(current=real_datetime(2030, 1, 1, 9, tzinfo=datetime.timezone.utc))
    class ControlledUTC(real_datetime):
        @classmethod
        def now(cls, tz=None):
            assert tz is datetime.timezone.utc
            return clock.current
    monkeypatch.setattr(datetime, 'datetime', ControlledUTC)
    return clock


def persistent_messages(reminder):
    """Keep isolated API-shaped delivery records between actual callback ticks."""
    def query(*, subject, limit):
        assert limit == 1
        return [m for m in reminder.history if m['subject'] == subject][:limit]
    def post(**message):
        reminder.messages.append(deepcopy(message))
        reminder.history.append(dict(subject=message['subject'], status='sent'))
    reminder.client.get_messages = query
    reminder.client.post_message = post


def test_accelerated_utc_ticks_deduplicate_and_roll_to_new_year(reminder, utc_clock):
    persistent_messages(reminder)
    stale_payload = deepcopy(reminder.current)
    results = []
    for instant in ['2030-01-01T09:00:00+00:00', '2030-01-01T09:00:01+00:00',
                    '2030-12-31T23:59:59+00:00', '2031-01-01T00:00:00+00:00',
                    '2031-01-01T09:00:00+00:00']:
        utc_clock.current = datetime.datetime.fromisoformat(instant)
        results.append(reminder.process(reminder.client, stale_payload))
    assert results == ['sent', 'already_sent', 'already_sent', 'sent', 'already_sent']
    assert [m['subject'] for m in reminder.messages] == [
        '[JMLR] Annual AE assignment refresh 2030', '[JMLR] Annual AE assignment refresh 2031']
    assert all(m['recipients'] == ['JMLR/Editors_In_Chief'] for m in reminder.messages)
    assert len(reminder.reads) == 5


def test_disable_and_reenable_are_freshly_read_between_ticks(reminder, utc_clock):
    persistent_messages(reminder)
    stale_payload = deepcopy(reminder.current)
    reminder.current.content['enabled']['value'] = False
    assert reminder.process(reminder.client, stale_payload) == 'disabled'
    assert not reminder.history
    reminder.current.content['enabled']['value'] = True
    assert reminder.process(reminder.client, stale_payload) == 'sent'
    reminder.current.content['enabled']['value'] = False
    utc_clock.current = datetime.datetime(2031, 1, 1, tzinfo=datetime.timezone.utc)
    assert reminder.process(reminder.client, stale_payload) == 'disabled'
    reminder.current.content['enabled']['value'] = True
    assert reminder.process(reminder.client, stale_payload) == 'sent'
    assert len(reminder.messages) == 2


@pytest.mark.parametrize('committed', [False, True])
def test_failed_or_uncertain_send_has_no_internal_retry_and_next_tick_uses_history(
        reminder, utc_clock, committed):
    persistent_messages(reminder)
    normal_post = reminder.client.post_message
    attempts = []
    def fail(**message):
        attempts.append(message['subject'])
        if committed:
            normal_post(**message)
        raise TimeoutError('isolated response lost' if committed else 'isolated service unavailable')
    reminder.client.post_message = fail
    with pytest.raises(TimeoutError):
        reminder.process(reminder.client, reminder.current)
    assert len(attempts) == 1
    reminder.client.post_message = normal_post
    assert reminder.process(reminder.client, reminder.current) == ('already_sent' if committed else 'sent')
    assert len(reminder.messages) == 1


def test_utc_expiration_boundary_prevents_send(reminder, utc_clock):
    persistent_messages(reminder)
    reminder.current.expdate = int(utc_clock.current.timestamp() * 1000)
    assert reminder.process(reminder.client, reminder.current) == 'inactive'
    assert not reminder.messages and not reminder.journal_reads
