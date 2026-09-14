"""JMLR paper operations: screening, desk rejection, matching, production and archive."""
import argparse
import importlib
import sys

from helpers.auth import AUTH_HELP

COMMANDS = {
    'screening': 'List and download unassigned submissions (EIC)',
    'deskreject': 'Preview and submit desk rejections (EIC)',
    'ae_matching': 'Prepare, run, inspect and deploy AE matching (EIC)',
    'production': 'List and download accepted papers (PE or EIC)',
    'archive': 'Preview and archive completed assignments (EIC)',
}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description=__doc__, epilog=AUTH_HELP,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    for command, description in COMMANDS.items():
        commands.add_parser(command, help=description, add_help=False)
    # Each workflow owns its options and nested actions. Parse only the first
    # token here so --help after a command reaches that workflow's parser.
    args = parser.parse_args(argv[:1])
    return importlib.import_module(f'helpers.{args.command}').main(argv[1:])


if __name__ == '__main__':
    main()
