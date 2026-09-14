"""Seat this round's Action Editors in the immediately previous round's AE group."""
#
# Journal scopes each round's reviews, decision, reviewer assignments and
# anonymous reviewer groups to that round's paper Action Editor group, so a
# resubmission's Action Editor can otherwise read prior reviews without learning
# which reviewer wrote which one. Membership grants exactly the prior round's
# Action Editor read access; it never confers an anonymous Action Editor
# signature, so no prior-round decision, approval, or comment can be signed
# through it.
#


def ensure_previous_submission_access_for_current_ae(client, journal, submission):
    """Add this paper's Action Editor group to the previous paper's AE group."""
    previous = resolve_previous_submission(client, journal, submission)
    if not previous:
        return
    current_ae_group_id = journal.get_action_editors_id(number=submission.number)
    previous_ae_group_id = journal.get_action_editors_id(number=previous.number)
    if current_ae_group_id == previous_ae_group_id:
        return
    previous_group = client.get_group(previous_ae_group_id)
    if current_ae_group_id in (getattr(previous_group, 'members', None) or []):
        return
    client.add_members_to_group(previous_ae_group_id, [current_ae_group_id])
