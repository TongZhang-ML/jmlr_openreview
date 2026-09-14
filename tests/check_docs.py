"""Check repository-local Markdown link targets in public documentation."""

from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def main():
    failures = []
    paths = [ROOT / 'README.md', *sorted((ROOT / 'docs').rglob('*.md')),
             *sorted((ROOT / 'plans').rglob('*.md'))]
    for path in paths:
        text = path.read_text()
        text = re.sub(r'```.*?```', '', text, flags=re.DOTALL)
        for target in re.findall(r'\[[^\]]*\]\(([^\s)]+)\)', text):
            url = urlsplit(target.strip('<>'))
            if url.scheme or not url.path:
                continue
            resolved = path.parent / unquote(url.path)
            if not resolved.exists():
                failures.append(f'{path.relative_to(ROOT)}: missing {target}')
    if failures:
        print('\n'.join(failures))
        return 1
    print('Documentation link targets passed')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
