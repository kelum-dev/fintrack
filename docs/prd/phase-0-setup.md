# Phase 0 PRD: Setup

**Status:** approved 2026-12-19

## Problem

FinTrack needs a public home where every change is proposed, inspected and recorded before it becomes part of the project. Those habits are much easier to start with than to add later.

## Outcome

- The project is public on GitHub, and `main` changes only through pull requests.
- Work is tracked in GitHub Issues, with a readable local copy that builds up into a project history.

## Requirements

### Repository

1. A public GitHub repository named `fintrack`, with `main` as its default branch.
2. One direct first commit containing:
   - `.gitignore` for Python, Node, `.env` files and private local notes
   - `README.md` with the project's purpose, planned stack and current status
   - MIT `LICENSE`, copyright `kelum-dev`
   - the glossary, this PRD and `skills-lock.json`
3. Before that commit, the list of files is checked for private notes and secrets.

### Rules for `main`

4. Changes arrive by pull request. Zero approvals are required, because GitHub does not let authors approve their own pull requests.
5. Force-pushes and deletion are blocked, and the rules apply to administrators too.
6. Pull requests are squash-merged, and their branches are deleted after merging.
7. Required status checks are added in Phase 1, once there are checks to run.

### Secret protection

8. GitHub secret scanning and push protection are on.

### Issues

9. One milestone for each phase, 0 to 8.
10. Labels: `feature`, `bug`, `chore` and `docs`. GitHub's other default labels are removed.

### Issue export

11. A Python script, run by hand, writes every issue to a local `issues/` folder that git ignores.
12. Each issue becomes one Markdown file named by number and title, such as `0001-export-issues.md`. It contains the status, labels, milestone, dates, link, description and comments.
13. Open and closed issues are both included. Pull requests are not.
14. GitHub is the only place issues are edited. Each run replaces the local copies, and renaming an issue does not leave its old file behind.
15. The script only changes files it created, and leaves anything else in `issues/` alone.
16. If GitHub cannot be reached, the script explains the problem and leaves the existing files unchanged.

## Out of scope

- Application code, which starts in Phase 1
- Continuous integration (step 1.4)
- Sending local edits back to GitHub
- Running the export automatically
- An AWS account (Phase 7)

## Order of work

The repository has to exist before it can hold issues, so requirements 1–10 are carried out directly. The export is the first piece of work to follow the normal process:

| Issue | Label | Covers |
|---|---|---|
| Export GitHub Issues to local Markdown files | `feature` | 11–16 |

## Done when

- The first commit is on GitHub and contains no private files.
- A direct push to `main` is rejected.
- The export pull request has been inspected and merged, and the issue it closed appears in `issues/` as closed.
