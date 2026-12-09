#!/usr/bin/env python3
"""Update the profile README with language totals from public, non-fork repos."""

from collections import defaultdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

USERNAME = os.environ.get("GITHUB_USERNAME", "ANIKETDEO07")
TOKEN = os.environ.get("GITHUB_TOKEN")
README = Path("README.md")
START = "<!--START_SECTION:languages-->"
END = "<!--END_SECTION:languages-->"
DATE_START = "<!--PROFILE_LAST_UPDATED-->"
DATE_END = "<!--/PROFILE_LAST_UPDATED-->"


def github_get(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "github-profile-readme-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    request = Request(url, headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_repositories():
    repos = []
    page = 1
    while True:
        url = (
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?type=owner&per_page=100&page={page}&sort=updated"
        )
        batch = github_get(url)
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


def main():
    if not README.exists():
        raise SystemExit("README.md was not found. Run this script from the repository root.")

    repos = fetch_repositories()
    totals = defaultdict(int)
    included = 0

    for repo in repos:
        if repo.get("fork") or repo.get("archived") or repo.get("disabled"):
            continue
        if repo.get("name", "").lower() == USERNAME.lower():
            continue

        language_url = repo.get("languages_url")
        if not language_url:
            continue

        language_bytes = github_get(language_url)
        if language_bytes:
            included += 1
            for language, byte_count in language_bytes.items():
                totals[language] += int(byte_count)

    total_bytes = sum(totals.values())
    if total_bytes == 0:
        generated = "_No language data was returned by GitHub yet. The workflow will try again on its next run._"
    else:
        rows = ["| Language | Share of bytes |", "|---|---:|"]
        for language, byte_count in sorted(totals.items(), key=lambda item: item[1], reverse=True)[:8]:
            percentage = byte_count / total_bytes * 100
            bar = "█" * max(1, round(percentage / 5))
            rows.append(f"| {language} | `{bar}` {percentage:.1f}% |")
        generated = "\n".join(rows)
        generated += f"\n\n<sub>Based on {included} public, non-fork repositories.</sub>"

    content = README.read_text(encoding="utf-8")
    if START not in content or END not in content:
        raise SystemExit("Language section markers are missing from README.md.")

    before, remainder = content.split(START, 1)
    _, after = remainder.split(END, 1)
    content = before + START + "\n" + generated + "\n" + END + after

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    if DATE_START in content and DATE_END in content:
        before, remainder = content.split(DATE_START, 1)
        _, after = remainder.split(DATE_END, 1)
        content = before + DATE_START + updated + DATE_END + after

    README.write_text(content, encoding="utf-8")
    print(f"Updated language statistics from {included} repositories.")


if __name__ == "__main__":
    main()
