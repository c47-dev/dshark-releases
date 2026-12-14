"""Render verified notes for the release page without changing candidate assets."""

import os
from pathlib import Path
import sys

DOWNLOADS_START = '<!-- downloads -->'
DOWNLOADS_END = '<!-- /downloads -->'


def render(notes, channel, version, tag, run, repository):
    if channel == 'stable':
        return notes
    if channel != 'beta':
        raise ValueError('Invalid channel')
    start = notes.index(DOWNLOADS_START)
    end = notes.index(DOWNLOADS_END, start) + len(DOWNLOADS_END)
    stable_url = f'https://github.com/{repository}/releases/download/v{version}/'
    beta_url = f'https://github.com/{repository}/releases/download/{tag}/'
    downloads = notes[start:end]
    if stable_url not in downloads:
        raise ValueError('Missing versioned GitHub download links')
    preface = f'DSHark {tag.removeprefix("v")} (verified candidate build {run}).'
    return f'{preface}\n\n{notes[:start]}{downloads.replace(stable_url, beta_url)}{notes[end:]}'


if __name__ == '__main__':
    try:
        source, output = map(Path, sys.argv[1:])
        result = render(
            source.read_text(encoding='utf-8'), os.environ['CHANNEL'],
            os.environ['VERSION'], os.environ['RELEASE_TAG'],
            os.environ['BUILD_RUN_ID'], os.environ['GITHUB_REPOSITORY'],
        )
        output.write_text(result, encoding='utf-8')
    except (OSError, ValueError, KeyError):
        sys.exit('RELEASE_NOTES_BLOCKED')
