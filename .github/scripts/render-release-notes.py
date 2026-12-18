"""Render reviewed candidate notes without changing any verified assets."""
import os
from pathlib import Path
import re
import sys

START = '<!-- downloads -->'
END = '<!-- /downloads -->'


def check_product(product, beta_version):
    marker = f'<!-- candidate: {beta_version} -->'
    if not beta_version or product.count('<!-- candidate:') != 1 or not product.rstrip().endswith(marker):
        raise ValueError('Unreviewed candidate scope')
    if not product.startswith("## What's new\n") or not re.search(r'^### .+ · (?:PR `#[1-9][0-9]*`|[Dd]irect (?:DEV )?change)$', product, re.M):
        raise ValueError('Missing product notes or PR inventory')
    return product.rstrip().removesuffix(marker).rstrip() + '\n\n'


def render(notes, channel, version, tag, run, repository, beta_version):
    if notes.count(START) != 1 or notes.count(END) != 1:
        raise ValueError('Expected one download section')
    product, downloads = notes.split(START)
    product = check_product(product, beta_version)
    if not re.fullmatch(re.escape(version) + r'-beta\.[1-9][0-9]*', beta_version):
        raise ValueError('Invalid candidate')
    if not downloads.rstrip().endswith(END) or '## Download\n' not in downloads:
        raise ValueError('Invalid download table')
    stable_url = f'https://github.com/{repository}/releases/download/v{version}/'
    links = re.findall(r'\]\((https://github\.com/[^)]+/releases/download/[^)]+)\)', downloads)
    files = {f'DSHark-{version}-{name}' for name in (
        'win-x64.exe', 'mac-arm64.zip', 'linux-amd64.deb', 'linux-x86_64.AppImage')}
    files.add('SHA256SUMS.txt')
    if sorted(links) != sorted(stable_url + name for name in files):
        raise ValueError('Unexpected installer or checksum links')
    if channel == 'stable' and tag == 'v' + version:
        return product + START + downloads
    match = re.fullmatch(r'v' + re.escape(version) + r'-beta\.([1-9][0-9]*)', tag)
    if channel != 'beta' or tag != 'v' + beta_version or not match or not run.isdecimal():
        raise ValueError('Unexpected publication target')
    beta_url = f'https://github.com/{repository}/releases/download/{tag}/'
    preface = f'DSHark {version} Beta {match[1]} (verified candidate build {run}).'
    return f'{preface}\n\n{product}{START}{downloads.replace(stable_url, beta_url)}'


if __name__ == '__main__':
    try:
        if sys.argv[1:2] == ['--check']:
            product = Path(sys.argv[2]).read_text(encoding='utf-8').partition('\n')[2].lstrip()
            check_product(product, os.environ['BETA_VERSION'])
            sys.exit(0)
        source, output = map(Path, sys.argv[1:])
        result = render(
            source.read_text(encoding='utf-8'), os.environ['CHANNEL'],
            os.environ['VERSION'], os.environ['RELEASE_TAG'],
            os.environ['BUILD_RUN_ID'], os.environ['GITHUB_REPOSITORY'], os.environ['BETA_VERSION'],
        )
        output.write_text(result, encoding='utf-8')
    except (OSError, ValueError, KeyError):
        sys.exit('RELEASE_NOTES_BLOCKED')
