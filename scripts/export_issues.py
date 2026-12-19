"""Copy every GitHub Issue into local Markdown files.

Usage: python scripts/export_issues.py [folder]

The folder defaults to issues/. GitHub is the only place issues are edited:
each run replaces the local copies.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
# Marks a file as ours, so that a run never changes or deletes anything else.
MARKER = "---\nexported_by: scripts/export_issues.py\n"
FIELDS = "number,title,state,labels,milestone,createdAt,updatedAt,closedAt,url,body,comments"


def file_name(issue):
    slug = re.sub(r"[^a-z0-9]+", "-", issue["title"].lower())[:60].strip("-")
    return f"{issue['number']:04d}-{slug or 'issue'}.md"


def quoted(value):
    # JSON strings and lists are also valid YAML.
    return json.dumps(value, ensure_ascii=False)


def to_markdown(issue):
    details = [
        f"title: {quoted(issue['title'])}",
        f"status: {issue['state'].lower()}",
        f"labels: {quoted([label['name'] for label in issue['labels']])}",
    ]
    if issue["milestone"]:
        details.append(f"milestone: {quoted(issue['milestone']['title'])}")
    details.append(f"created: {issue['createdAt'][:10]}")
    details.append(f"updated: {issue['updatedAt'][:10]}")
    if issue["closedAt"]:
        details.append(f"closed: {issue['closedAt'][:10]}")
    details.append(f"url: {issue['url']}")

    sections = [f"# #{issue['number']} {issue['title']}"]
    if issue["body"].strip():
        sections.append(issue["body"].strip())
    if issue["comments"]:
        sections.append("## Comments")
    for comment in issue["comments"]:
        sections.append(f"### {comment['author']['login']} on {comment['createdAt'][:10]}")
        sections.append(comment["body"].strip())

    return MARKER + "\n".join(details) + "\n---\n\n" + "\n\n".join(sections) + "\n"


def fetch_issues():
    command = ["gh", "issue", "list", "--state", "all", "--limit", "10000", "--json", FIELDS]
    try:
        reply = subprocess.run(command, check=False, cwd=PROJECT, capture_output=True, text=True)
    except FileNotFoundError:
        sys.exit("The GitHub command line tool, gh, is not installed. Nothing was changed.")
    if reply.returncode != 0:
        sys.exit(f"Could not read issues from GitHub. Nothing was changed.\n{reply.stderr.strip()}")
    return json.loads(reply.stdout)


def was_exported(file):
    return file.read_text(errors="replace").startswith(MARKER)


def export(issues, output):
    pages = {output / file_name(issue): to_markdown(issue) for issue in issues}

    # Look for name clashes before changing anything, so a clash never causes a partial export.
    for file in pages:
        if file.exists() and not was_exported(file):
            sys.exit(
                f"{file} was not created by this script. Move or rename it. Nothing was changed."
            )

    output.mkdir(exist_ok=True)
    for file in output.glob("*.md"):
        if file not in pages and was_exported(file):
            file.unlink()
    for file, text in pages.items():
        file.write_text(text)


def main():
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else PROJECT / "issues"
    issues = fetch_issues()
    export(issues, output)
    print(f"Issues exported to {output}: {len(issues)}")


if __name__ == "__main__":
    main()
