#!/usr/bin/env python3
"""Print facts that workers often get wrong, for a list of GitHub repos or npm packages.

Usage: check_repos.py owner/repo npm:package gitlab:group/project ...

GitHub: stars, archived, last push, latest release, license (uses `gh api` if
available, else the public API, which is rate-limited to 60 requests/hour).
npm: last-month downloads and latest version. GitLab: stars, last activity.
These cover star counts and "archived / dead" claims only. Whether an incumbent
already does the thing is a docs question: read its docs or changelog.
"""
import json, shutil, subprocess, sys, urllib.parse, urllib.request


def get(url, gh_path=None):
    if gh_path and shutil.which("gh"):
        r = subprocess.run(["gh", "api", gh_path], capture_output=True, text=True)
        if r.returncode == 0:
            return json.loads(r.stdout)
        if "Not Found" in r.stdout + r.stderr:
            return None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "swarm-check"}), timeout=20) as f:
            return json.loads(f.read())
    except Exception as e:  # noqa: BLE001 - report and continue
        return {"_error": str(e)}


def github(repo):
    r = get(f"https://api.github.com/repos/{repo}", f"repos/{repo}")
    if not r or "_error" in r:
        return f"{repo}: NOT FOUND {r.get('_error', '') if r else ''}"
    rel = get(f"https://api.github.com/repos/{repo}/releases/latest", f"repos/{repo}/releases/latest") or {}
    lic = (r.get("license") or {}).get("spdx_id")
    return (f"{repo}: {r['stargazers_count']:,} stars, archived={r['archived']}, pushed {r['pushed_at'][:10]}, "
            f"release {rel.get('tag_name', '-')} {(rel.get('published_at') or '')[:10]}, license {lic}")


def npm(pkg):
    q = urllib.parse.quote(pkg, safe="@")
    dl = get(f"https://api.npmjs.org/downloads/point/last-month/{q}") or {}
    meta = get(f"https://registry.npmjs.org/{q}/latest") or {}
    if "_error" in meta and "_error" in dl:
        return f"npm:{pkg}: NOT FOUND"
    return f"npm:{pkg}: {dl.get('downloads', '?'):,} downloads/month, latest {meta.get('version', '?')}" \
        if isinstance(dl.get("downloads"), int) else f"npm:{pkg}: downloads ?, latest {meta.get('version', '?')}"


def gitlab(proj):
    r = get(f"https://gitlab.com/api/v4/projects/{urllib.parse.quote(proj, safe='')}") or {}
    if "_error" in r or "id" not in r:
        return f"gitlab:{proj}: NOT FOUND"
    return f"gitlab:{proj}: {r.get('star_count')} stars, last activity {r.get('last_activity_at', '')[:10]}, archived={r.get('archived')}"


for arg in sys.argv[1:]:
    if arg.startswith("npm:"):
        print(npm(arg[4:]))
    elif arg.startswith("gitlab:"):
        print(gitlab(arg[7:]))
    else:
        print(github(arg.removeprefix("https://github.com/").strip("/")))
