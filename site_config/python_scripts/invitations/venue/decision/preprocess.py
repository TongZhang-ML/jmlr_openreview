def process(client, edit, invitation):
    """Preserve native validation; localize only its hard-coded criteria name."""
    try:
        return _native_decision_preprocess(client, edit, invitation)
    except openreview.OpenReviewException as error:
        if len(error.args) == 1 and isinstance(error.args[0], str):
            message = error.args[0]
            if 'TMLR criteria' in message:
                raise openreview.OpenReviewException(
                    message.replace('TMLR criteria', 'JMLR criteria')
                ) from error
        raise


# {{NATIVE_JOURNAL_CALLBACK:process/submission_decision_pre_process.py:process:_native_decision_preprocess}}
