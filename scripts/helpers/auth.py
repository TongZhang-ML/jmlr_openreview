"""Authentication and private local records for JMLR operator scripts."""

import getpass
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from urllib.parse import urlparse

import openreview
from dotenv import dotenv_values, set_key


AUTH_HELP = """Authentication (JMLR operator scripts):
  1. Use a nonempty OPENREVIEW_TOKEN environment variable.
  2. Otherwise read OPENREVIEW_TOKEN from ~/.env (for example:
     OPENREVIEW_TOKEN='your-token'). Protect that file with chmod 600 ~/.env.
  3. Without a token, use OPENREVIEW_USERNAME / OPENREVIEW_PASSWORD from the
     environment, or enter them at the prompts (password input is hidden).

Only the home-directory .env is checked; no project .env search is performed.
The file is parsed as data, not executed. Variable expansion is disabled and
other keys are ignored; the process environment is not modified.
Expired/rejected tokens trigger password login before running the command.
After password login, interactive sessions ask to save only the new token to
~/.env [y/N], replacing OPENREVIEW_TOKEN but preserving other entries. Saving
is optional, atomic, and uses mode 600; passwords are never saved. Noninteractive
runs never save automatically. Tokens are never displayed. Symlink saves are
refused. No operation is automatically replayed after a mid-command failure.
Avoid concurrent edits to ~/.env while saving a token.
Use an EIC account for screening, desk rejection, matching and archiving.
Production downloads accept PE or EIC accounts. Server permissions still apply.
To switch accounts, override OPENREVIEW_TOKEN in the environment.
Always choose the intended API with --base-url. Never commit credentials.
"""


def _env_snapshot(path, *, reject_symlinks=False):
    """Read a regular file through its descriptor, optionally rejecting links."""
    if reject_symlinks and path.is_symlink():
        raise ValueError('Refusing to replace a symlink at ~/.env.')
    flags = os.O_RDONLY | getattr(os, 'O_NONBLOCK', 0)
    if reject_symlinks:
        flags |= getattr(os, 'O_NOFOLLOW', 0)
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        return None, ''
    except OSError:
        raise ValueError('Cannot read ~/.env; check its access permissions.') from None
    metadata = os.fstat(fd)
    if not stat.S_ISREG(metadata.st_mode):
        os.close(fd)
        raise ValueError('~/.env must be a regular file.')
    with os.fdopen(fd, encoding='utf-8') as stream:
        return metadata, stream.read()


def home_env_token():
    """Read only the token from a regular ~/.env; never source shell code."""
    metadata, text = _env_snapshot(Path.home() / '.env')
    token = dotenv_values(stream=io.StringIO(text), interpolate=False).get('OPENREVIEW_TOKEN')
    if token and os.name == 'posix' and metadata.st_mode & 0o077:
        raise ValueError('Protect the token file with chmod 600 ~/.env.')
    return token


def _file_identity(metadata):
    if metadata is None:
        return None
    # Reading may update atime; it is not a conflicting modification.
    return tuple(getattr(metadata, name) for name in (
        'st_dev','st_ino','st_mode','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns'))


def save_home_token(token):
    """Atomically update only the token after explicit consent; preserve other keys."""
    if not isinstance(token, str) or not token or any(c.isspace() for c in token):
        raise ValueError('Cannot save an invalid token.')
    path = Path.home() / '.env'
    before, original = _env_snapshot(path, reject_symlinks=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix='.env-token-')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(original)
        set_key(temporary, 'OPENREVIEW_TOKEN', token, quote_mode='always')
        os.chmod(temporary, 0o600)
        expected = dotenv_values(stream=io.StringIO(original), interpolate=False)
        expected['OPENREVIEW_TOKEN'] = token
        if dotenv_values(temporary, interpolate=False) != expected:
            raise ValueError('Could not safely update the token entry.')
        current, text = _env_snapshot(path, reject_symlinks=True)
        if _file_identity(current) != _file_identity(before) or text != original:
            raise ValueError('~/.env changed while saving; try again.')
        if before is None:
            # Create only if still absent; never overwrite a newly created file.
            os.link(temporary, path)
        else:
            os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def ask(message):
    """Keep interactive prompts out of machine-readable result output."""
    print(message, file=sys.stderr, end='', flush=True)
    return input()


def offer_token_save(token):
    if not sys.stdin.isatty():
        return
    try:
        answer = ask('Save the new token to ~/.env (replaces OPENREVIEW_TOKEN) [y/N]? ')
    except EOFError:
        return
    if answer.strip().lower() not in ('y', 'yes'):
        return
    try:
        save_home_token(token)
    except (OSError, ValueError):
        print('Could not save the token; check ~/.env and its permissions. '
              'The current login is still valid.', file=sys.stderr)
    else:
        print('Token saved to ~/.env.', file=sys.stderr)
        if os.environ.get('OPENREVIEW_TOKEN'):
            print('Update or unset OPENREVIEW_TOKEN in your environment before '
                  'the next run; it takes precedence over ~/.env.', file=sys.stderr)


def token_client(base_url, token):
    client = openreview.api.OpenReviewClient(baseurl=base_url, token=token)
    # The SDK catches token/profile errors in its constructor. Make an explicit
    # read-only probe here so expiry cannot remain hidden until a later write.
    user = getattr(client, 'user', None)
    profile = user.get('profile') if isinstance(user, dict) else None
    identity = (profile.get('id') if isinstance(profile, dict) else None) or (
        user.get('id') if isinstance(user, dict) else None)
    if not isinstance(identity, str) or not identity:
        raise openreview.OpenReviewException({'status': 401, 'name': 'InvalidTokenError'})
    client.profile = client.get_profile(identity)
    return client


def localize_eic_console(web):
    """Correct only the native resubmission action label; preserve all logic."""
    return web.replace("name: 'TMLR Resubmission'", "name: 'JMLR Resubmission'")


def connect(base_url):
    url = urlparse(base_url)
    if url.scheme != 'https' and not (
        url.scheme == 'http' and url.hostname in ('localhost', '127.0.0.1')
    ):
        raise ValueError('Use HTTPS for remote OpenReview accounts.')
    token = os.environ.get('OPENREVIEW_TOKEN') or home_env_token()
    if token:
        if any(character.isspace() for character in token):
            raise ValueError('OPENREVIEW_TOKEN must be a single value without whitespace.')
        try:
            return token_client(base_url, token)
        except openreview.OpenReviewException as error:
            detail = error.args[0] if error.args and isinstance(error.args[0], dict) else {}
            if not (detail.get('status') == 401 or (
                    detail.get('name') == 'TokenExpiredError' and detail.get('status') is None)):
                raise
            print('The supplied token expired or was rejected. Please log in again.', file=sys.stderr)
    username = os.environ.get('OPENREVIEW_USERNAME') or ask('OpenReview username: ')
    password = os.environ.get('OPENREVIEW_PASSWORD') or getpass.getpass('OpenReview password: ')
    client = openreview.api.OpenReviewClient(baseurl=base_url, username=username, password=password)
    offer_token_save(client.token)
    return client


def value(note, key, default=None):
    return (note.content or {}).get(key, {}).get('value', default)


def save_record(path, payload, *, create=False):
    """Keep private records atomic; initial creation refuses an existing run."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(payload, indent=2, sort_keys=True) + '\n'
    if create:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as stream:
            stream.write(data)
        return
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name + '.')
    try:
        with os.fdopen(fd, 'w') as stream:
            stream.write(data)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
