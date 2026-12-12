# Habits

Detail for the short rules in SKILL.md. Each rule has the reason, so you can judge edge cases.

## Outward commands, one per call

An outward command changes GitHub or a remote: `git push`, `gh pr create`, `gh pr edit`, `gh pr ready`, `gh pr merge`, and comments. Run each in its own Bash call. Do not chain them with `&&`, `;`, pipes or local steps such as checks and file writes.

- Auto mode denies chained outward commands as too complex to verify, or as an unrequested action. The same commands run one per call go through.
- Several single-command calls can go in one message. Read-only lookups can still be batched.
- Do what was asked, report, and name any follow-up (mark ready, edit the body). Ask before doing a follow-up the user did not ask for.
- Put this rule in subagent briefs too. Do not bundle "push, then mark ready" into one instruction.

## Push, then ready

A push and `gh pr ready` in the same second start two CI runs in one concurrency group. The run for the draft event skips its job but still cancels the real run. A rerun replays the old event, and the merge box keeps reading the newest (skipped) run. The PR then stays blocked.

- Wait for the push's CI run to appear before `gh pr ready`. Or mark ready first and push after.
- A PR already stuck this way needs a new commit (or close and reopen). A rerun does not help.
- Do not propose changing the workflow's `concurrency` settings. Order the commands instead.

## Closing keywords

Never write `fix`, `fixes`, `close`, `closes`, `resolve`, `resolves` (or their past tenses) directly before `#N` in a commit message that lands on the default branch. GitHub closes issue or PR N. A roadmap commit that said "main fix #95" closed an unmerged fix PR and left the base broken. Write "PR #95" or "see #95". Check every subject and body that names a number before you push.

## Rework goes on the same PR

When a PR needs a redo, push the redo to that PR's own branch. Reset it onto the base, then force-push with `--force-with-lease`. Update the title and body. Do not open a second PR for the same work. In a worker prompt, give the old PR's head branch.

Conflicts on a branch that already has an open PR are resolved on that branch: merge the base into it and push. Run `gh pr list --head <branch>` first. Do not make a new branch and a second PR for the merge.

## One request, one PR

Small related chores the user asks for in one message go on one PR. Two PRs that both edit a lockfile conflict with each other. Split only when the parts target different branches (a base bug fix and release work), or when the user asks. "One concern per PR" applies to feature and roadmap work, not to a single chore request.

## Fix it where it belongs

In a stack of PRs, commit a fix on the branch that first added the thing it touches, then rebase the branches above it (`--update-refs`). Do not commit on whichever branch is checked out. Find the owner with `git log --oneline -S '<symbol>'` across the stack. A change that spans several PRs is split so each part lands in its own PR. Switching branches for this is allowed. Pushing the rebased stack needs force-pushes, so ask first.

## The base failing blocks the PR

CI runs the full suite. A test that also fails on the base fails your PR, so do not mark it ready while the base is red. Fix the failure in its own PR into the base, then sync the branches that depend on it. If the base's CI is already red, say so to the user.

## Stay on the current branch

Default: work on the branch that is checked out. Do not switch branches or create new ones unless the request says to. A request for a pull request counts as asking for a branch. Other sessions and agents may use the user's checkout, so an unasked switch can disturb their tree. When the work belongs on another branch, ask first. Exceptions: the current branch is already merged and the next roadmap node starts from the base. Moving a fix to its owner branch in a stack is also allowed. A repo's own rules or the user's request win over this default.

## Check before you claim state

Before saying commits are pushed or unpushed, a PR is open, or a branch is in sync, run `git fetch` and compare: `git rev-list --count origin/<branch>..<branch>`. The user often pushes on their own, and the state you remember is old.

## Link repos by URL

Committed text (briefs, PR bodies, docs, debates) links other repositories by GitHub URL, with a commit SHA for code read at a point in time. Never write a path on a machine, such as `~/Documents/GitHub/<repo>`, or a scratchpad path. They are dead links for everyone else. A worker prompt may give a local clone path to read, but the committed text uses the URL.

## No stash

`git stash` is shared by every worktree and session. For before/after checks, use a scratch worktree at the base, `git show <base>:<path>`, or a WIP commit. The shell is zsh. It does not split an unquoted `$VAR` into words, so a command built from one can fail and leave a later `git stash apply $(...)` with an empty ref. An empty ref means `stash@{0}`, which may be another session's work. Never pass `apply` or `drop` a ref you did not check is non-empty. Put "WIP commit or scratch worktree, never the stash" in subagent briefs.

## Merging a release branch into the base

Do not resolve a conflict by taking the base's side of a file wholesale. Every change on the incoming branch must land, adapted to the base's code. A dropped input guard from a release branch shipped in later releases and became a high-severity advisory.

- Before resolving, list `git log <base>..<branch>` and `git diff $(git merge-base <base> <branch>) <branch>`.
- Port each hunk by hand. Take "ours" for a whole file only when every hunk of the branch is already there.
- After resolving, grep the merge for the guard strings and messages the branch added, and run the branch's regression tests on the merged tree.
- If a change looks obsolete, say so in the merge message and ask the user before dropping it.
