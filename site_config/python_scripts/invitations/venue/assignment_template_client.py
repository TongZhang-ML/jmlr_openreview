"""Override one Journal assignment group's email template for one call."""


class AssignmentTemplateGroup:
    def __init__(self, group, template):
        self._group = group
        self.content = dict(group.content or {})
        self.content['assignment_email_template_script'] = {'value': template}

    def __getattr__(self, name):
        return getattr(self._group, name)


class AssignmentTemplateClient:
    def __init__(self, client, group_id, template):
        self._client = client
        self._group_id = group_id
        self._template = template

    def get_group(self, group_id=None, *args, **kwargs):
        if group_id is None:
            if 'id' not in kwargs:
                raise TypeError("get_group() requires a group id")
            resolved_group_id = kwargs['id']
            group = self._client.get_group(*args, **kwargs)
        else:
            resolved_group_id = group_id
            group = self._client.get_group(group_id, *args, **kwargs)
        if resolved_group_id == self._group_id:
            return AssignmentTemplateGroup(group, self._template)
        return group

    def __getattr__(self, name):
        return getattr(self._client, name)
