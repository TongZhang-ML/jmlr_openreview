def process(client, edit, invitation):
    # JMLR delta: Journal has no EIC preparation action before native matching.
    if edit.signatures != ['JMLR/Editors_In_Chief']:
        raise openreview.OpenReviewException('Only Editors-in-Chief may prepare an AE batch.')
    if edit.note.id:
        raise openreview.OpenReviewException('Submit a new preparation request; existing requests cannot be edited.')
