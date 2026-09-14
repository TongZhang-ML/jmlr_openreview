"""Credential lookup is offline, home-only, nonexecuting and shared by operators."""
import builtins
import importlib.util
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import openreview

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('operator_auth_test_common', ROOT/'scripts/helpers/auth.py')
common = importlib.util.module_from_spec(spec)
spec.loader.exec_module(common)
API = 'https://api2.dev.openreview.net'


@pytest.fixture
def auth(monkeypatch, tmp_path):
    for name in ('OPENREVIEW_TOKEN','OPENREVIEW_USERNAME','OPENREVIEW_PASSWORD'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(common.Path, 'home', lambda: tmp_path)
    factory = Mock(return_value=SimpleNamespace(token='new-test-token',
        user={'profile':{'id':'~Fixture_User1'}}, get_profile=Mock(return_value=object())))
    monkeypatch.setattr(common.openreview.api, 'OpenReviewClient', factory)
    def unexpected_prompt(*args):
        raise AssertionError('Unexpected authentication prompt')
    monkeypatch.setattr(builtins, 'input', unexpected_prompt)
    monkeypatch.setattr(common.getpass, 'getpass', unexpected_prompt)
    monkeypatch.setattr(common.sys, 'stdin', SimpleNamespace(isatty=lambda:False))
    return tmp_path, factory


def write_env(home, text):
    path = home/'.env'
    path.write_text(text)
    path.chmod(0o600)
    return path


def test_environment_token_wins_without_reading_home(auth, monkeypatch):
    home, factory = auth
    write_env(home, 'OPENREVIEW_TOKEN=file-token\n').chmod(0o644)
    monkeypatch.setenv('OPENREVIEW_TOKEN','environment-token')
    monkeypatch.setattr(common.Path,'home',lambda:pytest.fail('home must not be inspected'))
    common.connect(API)
    factory.assert_called_once_with(baseurl=API,token='environment-token')


@pytest.mark.parametrize('text',[
    'OPENREVIEW_TOKEN=home-token\n',
    "OPENREVIEW_TOKEN='home-token'\n",
    'export OPENREVIEW_TOKEN="home-token" # note\n',
    '# comment\nOPENREVIEW_TOKEN = home-token\n',
])
def test_dotenv_forms(auth, text):
    home,factory=auth;write_env(home,text)
    common.connect(API)
    factory.assert_called_once_with(baseurl=API,token='home-token')


def test_only_token_is_used_without_expansion_or_environment_mutation(auth,monkeypatch):
    home,factory=auth
    monkeypatch.setenv('AUTH_TEST_SECRET','not-the-token')
    write_env(home,'OPENREVIEW_TOKEN=${AUTH_TEST_SECRET}\nOTHER_KEY=unused\nOPENREVIEW_PASSWORD=ignored\n')
    before=dict(os.environ)
    common.connect(API)
    factory.assert_called_once_with(baseurl=API,token='${AUTH_TEST_SECRET}')
    assert dict(os.environ)==before


@pytest.mark.parametrize('contents',[None,'# unrelated\nOTHER_KEY=value\n',
                                   'OPENREVIEW_TOKEN=\n','OPENREVIEW_TOKEN\n'])
def test_no_home_token_falls_back_to_existing_password_login(auth,monkeypatch,contents):
    home,factory=auth
    if contents is not None:write_env(home,contents)
    monkeypatch.setenv('OPENREVIEW_USERNAME','fixture-user')
    monkeypatch.setenv('OPENREVIEW_PASSWORD','fixture-password')
    common.connect(API)
    factory.assert_called_once_with(baseurl=API,username='fixture-user',password='fixture-password')


def test_existing_interactive_login_is_preserved(auth,monkeypatch):
    home,factory=auth
    username=Mock(return_value='fixture-user');password=Mock(return_value='fixture-password')
    monkeypatch.setattr(builtins,'input',username)
    monkeypatch.setattr(common.getpass,'getpass',password)
    common.connect(API)
    username.assert_called_once();password.assert_called_once()
    factory.assert_called_once_with(baseurl=API,username='fixture-user',password='fixture-password')


def test_project_dotenv_is_not_searched(auth,monkeypatch):
    home,factory=auth;project=home/'project';project.mkdir()
    write_env(project,'OPENREVIEW_TOKEN=wrong-project-token\n')
    monkeypatch.chdir(project)
    monkeypatch.setenv('OPENREVIEW_USERNAME','fixture-user')
    monkeypatch.setenv('OPENREVIEW_PASSWORD','fixture-password')
    common.connect(API)
    assert factory.call_args.kwargs.get('token') is None


@pytest.mark.skipif(os.name!='posix',reason='POSIX permission check')
def test_insecure_token_file_is_rejected_without_disclosing_token(auth,capsys):
    home,factory=auth
    write_env(home,'OPENREVIEW_TOKEN=private-test-token\n').chmod(0o644)
    with pytest.raises(ValueError,match='chmod 600') as error:common.connect(API)
    assert 'private-test-token' not in str(error.value)
    assert not factory.called
    captured=capsys.readouterr();assert not captured.out and not captured.err


@pytest.mark.parametrize('kind',['directory','fifo'])
def test_nonregular_home_env_is_rejected_without_blocking(auth,kind):
    home,factory=auth
    if kind=='directory':(home/'.env').mkdir()
    elif hasattr(os,'mkfifo'):os.mkfifo(home/'.env',0o600)
    else:pytest.skip('FIFO not supported')
    with pytest.raises(ValueError):common.connect(API)
    assert not factory.called


def test_shell_text_is_not_executed(auth):
    home,factory=auth;sentinel=home/'must-not-exist'
    command=f'$(touch {sentinel})'
    write_env(home,f"OPENREVIEW_TOKEN='{command}'\n")
    assert common.home_env_token()==command
    assert not sentinel.exists() and not factory.called


def test_invalid_token_whitespace_is_rejected_without_display(auth):
    home,factory=auth;write_env(home,"OPENREVIEW_TOKEN='private test token'\n")
    with pytest.raises(ValueError,match='without whitespace') as error:common.connect(API)
    assert 'private test token' not in str(error.value)
    assert not factory.called


def test_insecure_remote_url_is_rejected_before_reading_credentials(auth,monkeypatch):
    home,factory=auth
    monkeypatch.setattr(common.Path,'home',lambda:pytest.fail('must validate API first'))
    with pytest.raises(ValueError,match='HTTPS'):common.connect('http://example.invalid')
    assert not factory.called


@pytest.mark.parametrize('script',['ae_matching','archive','production','screening','deskreject'])
@pytest.mark.parametrize('flag',['-h','--help'])
def test_scripts_show_shared_authentication_help_without_login(auth,monkeypatch,capsys,script,flag):
    with monkeypatch.context() as patch:
        patch.setitem(sys.modules,'helpers.auth',common)
        spec=importlib.util.spec_from_file_location(f'helpers.{script}',ROOT/'scripts/helpers'/f'{script}.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    monkeypatch.setattr(sys,'argv',[script,flag])
    with pytest.raises(SystemExit) as error:module.main()
    assert error.value.code==0
    output=capsys.readouterr().out
    assert common.AUTH_HELP.strip() in output
    assert '~/.env' in output and 'chmod 600' in output
    assert not auth[1].called


def interactive(auth,monkeypatch,answer):
    monkeypatch.setattr(common.sys,'stdin',SimpleNamespace(isatty=lambda:True))
    monkeypatch.setattr(builtins,'input',Mock(return_value=answer))
    monkeypatch.setenv('OPENREVIEW_USERNAME','fixture-user')
    monkeypatch.setenv('OPENREVIEW_PASSWORD','fixture-password')


@pytest.mark.parametrize('answer',['','n','no','anything else'])
def test_save_requires_explicit_yes(auth,monkeypatch,answer):
    home,factory=auth;interactive(auth,monkeypatch,answer)
    client=common.connect(API)
    assert client is factory.return_value
    assert not (home/'.env').exists()


@pytest.mark.parametrize('answer',['y','yes',' YES '])
def test_successful_login_offers_private_token_save_without_password(auth,monkeypatch,capsys,answer):
    home,factory=auth;interactive(auth,monkeypatch,answer)
    common.connect(API)
    assert common.home_env_token()=='new-test-token'
    assert (home/'.env').stat().st_mode & 0o777==0o600
    assert 'fixture-password' not in (home/'.env').read_text()
    output=capsys.readouterr()
    assert output.out=='' and '[y/N]' in output.err
    assert 'new-test-token' not in output.err and 'fixture-password' not in output.err


def test_noninteractive_login_never_saves(auth,monkeypatch):
    home,factory=auth
    monkeypatch.setenv('OPENREVIEW_USERNAME','fixture-user')
    monkeypatch.setenv('OPENREVIEW_PASSWORD','fixture-password')
    common.connect(API)
    assert not (home/'.env').exists()


def test_token_save_preserves_other_entries_comments_and_replaces_duplicates(auth):
    home,factory=auth
    original='# preserve\nOTHER="keep this"\nOPENREVIEW_TOKEN=old\nexport OPENREVIEW_TOKEN=duplicate\nLAST=last'
    write_env(home,original)
    common.save_home_token('new-token')
    text=(home/'.env').read_text()
    assert '# preserve\nOTHER="keep this"\n' in text and 'LAST=last' in text
    assert 'old' not in text and 'duplicate' not in text
    assert common.dotenv_values(home/'.env',interpolate=False)=={
        'OTHER':'keep this','OPENREVIEW_TOKEN':'new-token','LAST':'last'}


@pytest.mark.parametrize('token',["quoted'token",r'back\slash-token'])
def test_saved_token_round_trips_without_corrupting_existing_values(auth,token):
    home,factory=auth;write_env(home,'OTHER=value\n')
    common.save_home_token(token)
    assert common.home_env_token()==token


def test_symlink_saving_is_refused_without_changing_target(auth):
    home,factory=auth;target=home/'other-env';target.write_text('OTHER=keep\n')
    (home/'.env').symlink_to(target)
    with pytest.raises(ValueError,match='symlink'):common.save_home_token('new-token')
    assert target.read_text()=='OTHER=keep\n' and (home/'.env').is_symlink()


def test_concurrent_env_edit_is_not_overwritten(auth,monkeypatch):
    home,factory=auth;path=write_env(home,'OTHER=old\n');set_key=common.set_key
    def concurrent(*args,**kwargs):
        result=set_key(*args,**kwargs);path.write_text('OTHER=changed-by-user\n');return result
    monkeypatch.setattr(common,'set_key',concurrent)
    with pytest.raises(ValueError,match='changed while saving'):common.save_home_token('new-token')
    assert path.read_text()=='OTHER=changed-by-user\n'
    assert not list(home.glob('.env-token-*'))


def test_new_env_created_by_another_process_is_not_overwritten(auth,monkeypatch):
    home,factory=auth;link=common.os.link
    def concurrent(source,destination):
        Path(destination).write_text('OTHER=created-by-user\n');link(source,destination)
    monkeypatch.setattr(common.os,'link',concurrent)
    with pytest.raises(FileExistsError):common.save_home_token('new-token')
    assert (home/'.env').read_text()=='OTHER=created-by-user\n'
    assert not list(home.glob('.env-token-*'))


def test_save_failure_does_not_abort_successful_login_or_disclose_token(auth,monkeypatch,capsys):
    home,factory=auth;interactive(auth,monkeypatch,'y')
    def fail(*args):raise OSError('do not print error detail')
    monkeypatch.setattr(common,'save_home_token',fail)
    assert common.connect(API) is factory.return_value
    output=capsys.readouterr()
    assert 'current login is still valid' in output.err
    assert 'do not print error detail' not in output.err and 'new-test-token' not in output.err


@pytest.mark.parametrize('detail',[{'status':401,'name':'TokenExpiredError'},
                                 {'status':401,'name':'UnauthorizedError'},
                                 {'name':'TokenExpiredError'}])
def test_expired_or_rejected_token_logs_in_again_and_offers_replacement(auth,monkeypatch,capsys,detail):
    home,factory=auth;write_env(home,'OTHER=keep\nOPENREVIEW_TOKEN=expired-test-token\n')
    interactive(auth,monkeypatch,'yes')
    expired=SimpleNamespace(user={'id':'~Fixture_User1'},
        get_profile=Mock(side_effect=openreview.OpenReviewException(detail)))
    fresh=factory.return_value;factory.side_effect=[expired,fresh]
    assert common.connect(API) is fresh
    assert factory.call_args_list[0].kwargs=={'baseurl':API,'token':'expired-test-token'}
    assert factory.call_args_list[1].kwargs=={'baseurl':API,'username':'fixture-user','password':'fixture-password'}
    assert common.home_env_token()=='new-test-token'
    assert common.dotenv_values(home/'.env')['OTHER']=='keep'
    captured=capsys.readouterr()
    assert 'log in again' in captured.err and 'expired-test-token' not in captured.err


def test_expired_token_prompts_for_password_when_not_supplied(auth,monkeypatch):
    home,factory=auth;write_env(home,'OPENREVIEW_TOKEN=expired-test-token\n')
    monkeypatch.setattr(common.sys,'stdin',SimpleNamespace(isatty=lambda:True))
    username_and_save=Mock(side_effect=['fixture-user','n']);password=Mock(return_value='entered-password')
    monkeypatch.setattr(builtins,'input',username_and_save)
    monkeypatch.setattr(common.getpass,'getpass',password)
    factory.side_effect=[openreview.OpenReviewException({'status':401}),factory.return_value]
    common.connect(API)
    password.assert_called_once_with('OpenReview password: ')
    assert username_and_save.call_count==2
    assert common.home_env_token()=='expired-test-token'


@pytest.mark.parametrize('detail',[{'status':403},{'status':404},{'status':429},
                                 {'status':503},{'status':503,'name':'TokenExpiredError'}])
def test_non_authentication_failures_do_not_trigger_login_or_save(auth,monkeypatch,detail):
    home,factory=auth;write_env(home,'OPENREVIEW_TOKEN=test-token\n')
    failure=openreview.OpenReviewException(detail)
    factory.return_value.get_profile.side_effect=failure
    with pytest.raises(openreview.OpenReviewException) as error:common.connect(API)
    assert error.value is failure and factory.call_count==1
    assert common.home_env_token()=='test-token'


def test_password_login_failure_never_offers_save(auth,monkeypatch):
    home,factory=auth
    monkeypatch.setenv('OPENREVIEW_USERNAME','fixture-user');monkeypatch.setenv('OPENREVIEW_PASSWORD','wrong-password')
    factory.side_effect=openreview.OpenReviewException({'status':401})
    with pytest.raises(openreview.OpenReviewException):common.connect(API)
    assert not (home/'.env').exists()


def test_saved_refresh_does_not_silently_override_expired_environment_token(auth,monkeypatch,capsys):
    home,factory=auth;interactive(auth,monkeypatch,'y')
    monkeypatch.setenv('OPENREVIEW_TOKEN','expired-environment-token')
    factory.side_effect=[openreview.OpenReviewException({'status':401}),factory.return_value]
    common.connect(API)
    assert os.environ['OPENREVIEW_TOKEN']=='expired-environment-token'
    assert common.home_env_token()=='new-test-token'
    output=capsys.readouterr()
    assert 'Update or unset OPENREVIEW_TOKEN' in output.err
    assert 'expired-environment-token' not in output.err
