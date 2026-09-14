"""Exercise unified command routing and authorization without API access."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

from helpers import access, production, ae_matching

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('papers_cli_test', ROOT / 'scripts/papers.py')
papers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(papers)


@pytest.mark.parametrize('command', papers.COMMANDS)
def test_routes_exact_arguments(command, monkeypatch):
    calls = []
    module = SimpleNamespace(main=lambda argv: calls.append(argv))
    def load(name):
        assert name == f'helpers.{command}'
        return module
    monkeypatch.setattr(papers.importlib, 'import_module', load)
    papers.main([command, '--base-url', 'https://api2.dev.openreview.net', 'list'])
    assert calls == [['--base-url', 'https://api2.dev.openreview.net', 'list']]


@pytest.mark.parametrize('command', papers.COMMANDS)
def test_command_help_needs_no_login(command, capsys):
    with pytest.raises(SystemExit) as error:
        papers.main([command, '--help'])
    assert error.value.code == 0
    assert 'OPENREVIEW_TOKEN' in capsys.readouterr().out


@pytest.mark.parametrize('args', [[], ['unknown'], ['../auth'], ['--base-url', 'url']])
def test_invalid_route_exits_before_import(args, monkeypatch):
    monkeypatch.setattr(papers.importlib, 'import_module', lambda name: pytest.fail('unexpected import'))
    with pytest.raises(SystemExit) as error:
        papers.main(args)
    assert error.value.code == 2


@pytest.mark.parametrize('role', ['pe', 'eic'])
def test_production_accepts_both_roles(role, monkeypatch, capsys):
    group = 'Production_Editors' if role == 'pe' else 'Editors_In_Chief'
    client = SimpleNamespace(profile=SimpleNamespace(id='~Operator1'),
        get_groups=lambda **kwargs: [object()] if kwargs['id'] == f'JMLR/{group}' else [],
        get_all_notes=lambda **kwargs: [])
    monkeypatch.setattr(production, 'connect', lambda url: client)
    production.main(['--base-url', 'https://api2.dev.openreview.net', 'list'])
    assert capsys.readouterr().out.strip() == '[]'


def test_matching_rejects_pe_before_preparation(monkeypatch):
    client = SimpleNamespace(profile=SimpleNamespace(id='~PE1'), get_groups=lambda **kwargs: [])
    monkeypatch.setattr(ae_matching, 'connect', lambda url: client)
    monkeypatch.setattr(ae_matching.openreview.journal.JournalRequest, 'get_journal',
                        lambda *args: SimpleNamespace(venue_id='JMLR'))
    monkeypatch.setattr(ae_matching, 'prepare', lambda *args, **kwargs: pytest.fail('unexpected preparation'))
    with pytest.raises(ValueError, match='required journal role'):
        ae_matching.main(['--base-url', 'https://api2.dev.openreview.net', '--request-id', 'request',
                          '--record', 'unused', 'prepare', '--label', 'batch'])


def test_other_venue_rejected():
    with pytest.raises(ValueError, match='JMLR venue only'):
        access.require_role(SimpleNamespace(), 'Other', ('eic',))
