"""Runs the export command the way a person would, with only `gh` faked."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "export_issues.py"

# Copies the real tool's defaults: open issues only, and at most 30 of them.
FAKE_GH = """#!{python}
import json, sys
from pathlib import Path

here = Path(__file__).parent
if (here / "offline").exists():
    sys.exit("error connecting to api.github.com")

args = sys.argv[1:]
def option(name, default):
    return args[args.index(name) + 1] if name in args else default

issues = json.loads((here / "issues.json").read_text())
if option("--state", "open") != "all":
    issues = [issue for issue in issues if issue["state"] == "OPEN"]
issues = issues[: int(option("--limit", "30"))]
fields = option("--json", "").split(",")
print(json.dumps([{{field: issue[field] for field in fields}} for issue in issues]))
"""


def make_issue(number=1, title="Add login", **changes):
    return {
        "number": number,
        "title": title,
        "state": "OPEN",
        "labels": [{"name": "feature"}],
        "milestone": {"title": "Phase 2: Auth and core API"},
        "createdAt": "2026-12-19T16:24:12Z",
        "updatedAt": "2026-12-20T09:00:00Z",
        "closedAt": None,
        "url": f"https://github.com/kelum-dev/fintrack/issues/{number}",
        "body": "Users need to sign in.",
        "comments": [],
    } | changes


class Export:
    def __init__(self, tmp_path):
        self.bin = tmp_path / "bin"
        self.bin.mkdir()
        self.output = tmp_path / "issues"
        gh = self.bin / "gh"
        gh.write_text(FAKE_GH.format(python=sys.executable))
        gh.chmod(0o755)

    def github_has(self, *issues):
        (self.bin / "issues.json").write_text(json.dumps(issues))

    def github_is_unreachable(self):
        (self.bin / "offline").touch()

    def run(self, path=None):
        return subprocess.run(
            [sys.executable, SCRIPT, self.output],
            check=False,
            env=os.environ | {"PATH": str(path or self.bin)},
            capture_output=True,
            text=True,
        )

    def files(self):
        return sorted(file.name for file in self.output.iterdir())

    def read(self, name):
        return (self.output / name).read_text()


@pytest.fixture
def export(tmp_path):
    return Export(tmp_path)


def test_writes_an_issue_to_a_file_named_by_number_and_title(export):
    export.github_has(make_issue(number=7, title="Add login & logout!"))

    result = export.run()

    assert result.returncode == 0, result.stderr
    assert export.files() == ["0007-add-login-logout.md"]


def test_file_contains_the_details_description_and_comments(export):
    export.github_has(
        make_issue(
            title='Fix "total" for café',
            state="CLOSED",
            labels=[{"name": "bug"}, {"name": "docs"}],
            closedAt="2026-12-21T10:00:00Z",
            comments=[
                {
                    "author": {"login": "kelum-dev"},
                    "createdAt": "2026-12-20T08:30:00Z",
                    "body": "Found the cause.",
                }
            ],
        )
    )

    export.run()

    assert export.read("0001-fix-total-for-caf.md") == (
        "---\n"
        "exported_by: scripts/export_issues.py\n"
        'title: "Fix \\"total\\" for café"\n'
        "status: closed\n"
        'labels: ["bug", "docs"]\n'
        'milestone: "Phase 2: Auth and core API"\n'
        "created: 2026-12-19\n"
        "updated: 2026-12-20\n"
        "closed: 2026-12-21\n"
        "url: https://github.com/kelum-dev/fintrack/issues/1\n"
        "---\n"
        "\n"
        '# #1 Fix "total" for café\n'
        "\n"
        "Users need to sign in.\n"
        "\n"
        "## Comments\n"
        "\n"
        "### kelum-dev on 2026-12-20\n"
        "\n"
        "Found the cause.\n"
    )


def test_leaves_out_details_the_issue_does_not_have(export):
    export.github_has(make_issue(milestone=None, labels=[], body=""))

    export.run()

    text = export.read("0001-add-login.md")
    assert "milestone:" not in text
    assert "closed:" not in text
    assert "## Comments" not in text
    assert "labels: []" in text


def test_a_title_without_latin_letters_still_gets_a_file(export):
    export.github_has(make_issue(title="ගිණුම්"))

    export.run()

    assert export.files() == ["0001-issue.md"]


def test_includes_closed_issues(export):
    export.github_has(make_issue(1), make_issue(2, state="CLOSED"))

    export.run()

    assert export.files() == ["0001-add-login.md", "0002-add-login.md"]


def test_includes_every_issue_in_a_long_project(export):
    export.github_has(*[make_issue(number) for number in range(1, 251)])

    export.run()

    assert len(export.files()) == 250


def test_running_again_picks_up_changes(export):
    export.github_has(make_issue(body="Old text"))
    export.run()
    export.github_has(make_issue(body="New text"))

    export.run()

    assert "New text" in export.read("0001-add-login.md")
    assert "Old text" not in export.read("0001-add-login.md")


def test_renaming_an_issue_removes_its_old_file(export):
    export.github_has(make_issue(title="Add login"))
    export.run()
    export.github_has(make_issue(title="Add sign-in"))

    export.run()

    assert export.files() == ["0001-add-sign-in.md"]


def test_leaves_files_it_did_not_create_alone(export):
    export.output.mkdir()
    (export.output / "my-notes.md").write_text("mine")
    (export.output / "0099-idea.md").write_text("also mine")
    export.github_has(make_issue())

    export.run()

    assert export.files() == ["0001-add-login.md", "0099-idea.md", "my-notes.md"]
    assert export.read("my-notes.md") == "mine"
    assert export.read("0099-idea.md") == "also mine"


def test_stops_rather_than_overwrite_a_file_it_did_not_create(export):
    export.output.mkdir()
    (export.output / "0001-add-login.md").write_text("mine")
    export.github_has(make_issue(1), make_issue(2))

    result = export.run()

    assert result.returncode == 1
    assert "0001-add-login.md" in result.stderr
    assert "Traceback" not in result.stderr
    assert export.files() == ["0001-add-login.md"]
    assert export.read("0001-add-login.md") == "mine"


def test_keeps_existing_files_when_github_cannot_be_reached(export):
    export.github_has(make_issue())
    export.run()
    before = export.read("0001-add-login.md")
    export.github_is_unreachable()

    result = export.run()

    assert result.returncode == 1
    assert "error connecting to api.github.com" in result.stderr
    assert "Traceback" not in result.stderr
    assert export.read("0001-add-login.md") == before


def test_explains_when_the_github_tool_is_missing(export, tmp_path):
    result = export.run(path=tmp_path / "empty")

    assert result.returncode == 1
    assert "gh" in result.stderr
    assert "Traceback" not in result.stderr


def test_reports_how_many_issues_were_exported(export):
    export.github_has(make_issue(1), make_issue(2))

    result = export.run()

    assert result.stdout.strip().endswith(": 2")
