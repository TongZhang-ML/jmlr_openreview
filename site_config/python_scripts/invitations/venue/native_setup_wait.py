"""Bounded waits for resources created concurrently by native Journal callbacks."""


def _is_native_setup_not_found(error):
    status = getattr(error, 'status_code', None)
    if status is None:
        status = getattr(getattr(error, 'response', None), 'status_code', None)
    structured = error.args[0] if len(error.args) == 1 else None
    if status is None and isinstance(structured, dict):
        status = structured.get('status')
    name = structured.get('name') if isinstance(structured, dict) else None
    return status == 404 and name in (None, 'NotFoundError')


def _wait_for_native_resources(
    client, resource_ids, getter_name, timeout_message, timeout=30, poll_interval=1
):
    import time

    ordered_ids = list(dict.fromkeys(resource_ids))
    pending_ids = list(ordered_ids)
    resources = {}
    getter = getattr(client, getter_name)
    deadline = time.monotonic() + timeout
    while pending_ids:
        for resource_id in list(pending_ids):
            try:
                resources[resource_id] = getter(resource_id)
            except Exception as error:
                if not _is_native_setup_not_found(error):
                    raise
                continue
            pending_ids.remove(resource_id)
        if not pending_ids:
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise openreview.OpenReviewException(timeout_message)
        time.sleep(min(poll_interval, remaining))
    return [resources[resource_id] for resource_id in ordered_ids]


def wait_for_native_invitation(
    client, invitation_id, timeout_message, timeout=30, poll_interval=1
):
    return _wait_for_native_resources(
        client, [invitation_id], 'get_invitation', timeout_message,
        timeout, poll_interval,
    )[0]


def wait_for_native_groups(
    client, group_ids, timeout_message, timeout=30, poll_interval=1
):
    return _wait_for_native_resources(
        client, group_ids, 'get_group', timeout_message, timeout, poll_interval,
    )
