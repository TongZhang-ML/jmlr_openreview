"""Role checks shared by the paper-operation commands."""


def require_role(client, venue, roles):
    if venue != 'JMLR':
        raise ValueError('These commands support the JMLR venue only.')
    identity = getattr(getattr(client, 'profile', None), 'id', None)
    if not identity:
        raise ValueError('Sign in with a named OpenReview account.')
    groups = {'eic': 'Editors_In_Chief', 'pe': 'Production_Editors'}
    for role in roles:
        if client.get_groups(id=f'{venue}/{groups[role]}', member=identity):
            return identity
    raise ValueError('This account does not have the required journal role.')
