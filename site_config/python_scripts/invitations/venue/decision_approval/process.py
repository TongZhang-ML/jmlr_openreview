def process(client, edit, invitation):
    """Run native approval with JMLR-private release wording."""
    journal = openreview.journal.JournalRequest.get_journal(
        client, "{{PROD_JOURNAL_ID}}"
    )
    return _native_submission_decision_approval_process(
        PrivateDecisionApprovalMessageClient(client, journal), edit, invitation
    )


# {{NATIVE_JOURNAL_CALLBACK:process/submission_decision_approval_process.py:process:_native_submission_decision_approval_process}}


class PrivateDecisionApprovalMessageClient:
    """Change only the native AE approval notice; delegate every other operation."""

    def __init__(self, client, journal):
        self.client = client
        self.journal = journal

    def __getattr__(self, name):
        return getattr(self.client, name)

    def post_message(self, **kwargs):
        subject = kwargs.get('subject', '')
        message = kwargs.get('message', '')
        prefix = f'[{self.journal.short_name}] Decision approved for submission '
        if isinstance(subject, str) and subject.startswith(prefix):
            public_sentence = 'The decision is now public.'
            if not isinstance(message, str) or public_sentence not in message:
                raise openreview.OpenReviewException(
                    'Native decision-approval notice wording changed; refusing an unreviewed JMLR notice.'
                )
            private_sentence = "{{EMAIL_TEMPLATE_JSON:ae/decision_approved_visibility.txt}}".strip()
            kwargs['message'] = message.replace(public_sentence, private_sentence, 1)
        return getattr(self.client, 'post_message')(**kwargs)
