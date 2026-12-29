---
name: wrap-up
description: >
  End a Claude Code session cleanly: improve skills based on session learnings, log significant work,
  capture noteworthy ideas, handle git changes, and remind the user to clear the session. Use when finishing work, ending a
  session, or user says 'wrap up', 'done for now', 'end session'.
license: MIT
---

# Wrap Up

End a Claude Code session cleanly. Runs four steps in order, each conditional on whether there's anything worth doing.

## Setup

Before first use, configure where wrap-up writes to. Create a file at `~/.claude/wrap-up-config.md` with:

```markdown
# Wrap Up Config

## To-Do File
Path: ~/path/to/your/to-do/YYYY-MM-DD.md

## Ideas File
Path: ~/path/to/your/ideas/
```

If no config file exists, ask the user where they want to-do items and ideas logged. Remember their answer for the session and remind them to create the config file.

## Workflow

Execute in order:

1. **[Improve Skills](improve-skills.md)** (conditional)
2. **[Log Done](log-done.md)** (conditional)
3. **[Noteworthy Ideas](noteworthy-ideas.md)** (conditional)
4. **Git Operations + Clear Session** (see below)

## Git Operations

**Ask the user before any command that changes the repository or the remote:** pull, rebase, commit and push.

**Find the default branch first. Never assume `main`.** Run `git symbolic-ref --short refs/remotes/origin/HEAD`, or `gh repo view --json defaultBranchRef -q .defaultBranchRef.name`. It is `<default>` below.

**Then decide whether to sync.** Check the current branch and whether it has an open pull request (`gh pr view --json number,state`):

- **On the default branch:** offer to sync before the commit. With a yes, run `git fetch origin <default>`, then `git pull --ff-only origin <default>`, or `git pull --rebase origin <default>` when local commits are ahead. Stop and ask the user if there are conflicts.
- **On a feature branch with an open pull request:** do not rebase, because rewriting history under review muddles the diff for reviewers. Check that the branch is pushed. Rebase only if the user asks or the pull request reports a merge conflict.
- **On a feature branch with no pull request:** syncing is optional. Offer it.

Check `git status` for uncommitted changes.

**If this session changed no file in the repository,** do not ask about git. The uncommitted changes and unpushed commits belong to other work, and pushing them would publish work this session cannot vouch for. Tell the user they are there and leave them.

**If there is nothing to commit,** check that nothing is left unpushed. Compare with the branch's own upstream (`git rev-list --count @{u}..HEAD`), not with `origin/<default>`. Ask whether to push local commits, or say that everything is on the remote.

**If there are changes,** use `AskUserQuestion`:
- **Question:** "How should I handle the git changes?"
- **Options:**
  1. "Commit and push (Recommended)"
  2. "Commit and create PR"
  3. "Commit only"
  4. "Skip"

**Stage only the files this session changed.** Another session may have uncommitted work in the same folder, so never use `git add -A` or `git add .`. Leave other paths out and mention them.

**Check your own files against HEAD.** Another session may already have committed a file that this session wrote, so it does not show in `git status`. When `git diff HEAD -- <path>` is empty and `git ls-files --error-unmatch <path>` succeeds, it is committed: say so.

After a push, confirm that the commit is on the remote (`git status -sb` shows nothing ahead). In a worktree the remote-tracking ref of a new branch may be missing even though the push worked; create the pull request with `gh pr create --head <branch>`.

Show the results (commit hash, pull request link).

## Clear Session

Inform the user: "Session wrapped up. Run `/clear` to start fresh."

Do NOT automatically run /clear.

## Rules

- Never skip user confirmation for git operations, ideas, or skill improvements
- If any step fails, report the error and continue to the next step
- Keep all output concise
