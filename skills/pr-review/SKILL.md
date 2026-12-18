---
name: pr-review
description: Review a pull request or a local branch with evidence. First challenges the premise: is the problem real, does the change treat its cause, would a smaller design or an existing feature do. Writes down what a complete change would include before reading the diff, then lists what is missing. Finds docs and flags that still mention what the change removed. For fixes, reproduce the problem on the target branch and prove the change fixes it. For features, check the change answers a roadmap goal, or start a feedback loop on its value. Runs the project's checks locally and weighs simplicity and cost. Posts non-blocking comment reviews itself, and approves clean PRs when the user is the maintainer. Use this skill whenever the user asks to review a PR, look at a pull request, check a branch before merging, self-review work before opening a PR, or decide whether a PR can be approved, even if they only paste a PR number or link.
---

# PR review

A review answers four questions with evidence, not opinion:

0. Is this the right change? The problem is real, the change treats its cause at the right layer, and nothing smaller or already in the repo does the same job. See `references/premise.md`.
1. Does the change do what it claims? For a fix, the problem exists on the target branch and is gone on the PR branch. For a feature, it meets its acceptance criteria.
2. Is it worth what it costs? Simplicity, runtime, size, dependencies, API surface, maintenance.
3. Does it pass what the project requires before merging? Lint, typecheck, build, tests.

Question 0 comes first. A review that only lists line-level findings has not done its job: if the approach is wrong, every nit on its lines is wasted work for the author.

Then it reports without blocking anyone. Feedback goes out as comments, never as "request changes". Approval is the maintainer's call. When the user who asked for the review is the maintainer, their request is that call, and a clean PR gets approved.

## Inputs and modes

- **GitHub PR**: a number or URL. Needs `gh`.
- **Local branch**: two refs, for self-review before a PR exists and for the pr-author skill. Pass them as `pr_info.py --local --base <ref> --head <ref>` and `worktrees.py prepare --base <ref> --head <ref>`. Nothing is posted in this mode; findings go back to the caller.

## Scripts

All scripts are in `scripts/` and need only Python 3 and git (plus `gh` for GitHub PRs).

```bash
python3 <skill>/scripts/pr_info.py 42                       # PR facts, type hint, maintainer, CI, roadmap nodes
python3 <skill>/scripts/pr_info.py --local --base main --head fix/x
python3 <skill>/scripts/pr_info.py 42 --blind                # the same, without the changed files
python3 <skill>/scripts/branch_policy.py --type feature --base main    # does this kind of change belong on that base?
python3 <skill>/scripts/ownership.py                         # does the user own the target repo? (fork-aware)
python3 <skill>/scripts/worktrees.py prepare --pr 42         # base and head side by side in .git/review-worktrees/
python3 <skill>/scripts/repro.py <base> <head> --copy <test> -- <command>   # fails on base, passes on head?
python3 <skill>/scripts/size_diff.py <base> <head> --glob 'dist/**/*.js'     # build output size, raw and gzip
python3 <skill>/scripts/surface.py --base <base> --head <head>               # mentions outside the diff of what it removed or changed
python3 <skill>/scripts/worktrees.py cleanup pr-42
```

Work in the review worktrees, never in the user's own checkout. The user may be working there, and the review must not change their files.

## Repos the user does not own

The user's own skills set rules for the user's repos. In someone else's repo, the maintainers set the rules. `pr_info.py` reports `own_repo` (`ownership.py` alone gives the same answer). It is true when the user owns the target repo or has admin or maintain permission on it. When it is false, only the repo's own conventions count. These are its CONTRIBUTING file, PR template, lint and format config, CI, and the style of its existing code, tests, docs and changesets.

So in a repo the user does not own, these are never findings:

- **Prose style.** The PR's changesets, docs, comments, commit messages and description are not checked against plain-writing. Word choice, em-dashes and sentence length in someone else's text are the author's call. Flag text only when it is wrong, unclear to a user of the package, or breaks the repo's own documented rules.
- **Changeset content.** A missing changeset is still a finding when the repo uses changesets. Its wording and bump level follow the repo's past changesets, not the changesets skill.
- **Code style.** ts-style and ui-style do not apply. The repo's linter and formatter decide.
- **Test level.** A test weaker than the test-strategy pick is a nit at most, never should-fix. Missing tests for changed behavior are still should-fix when the repo has tests for that code.
- **Roadmap.** No roadmap node or `GOAL.md` check. The same holds in the user's own repo when it has no roadmap setup. Never write "no roadmap node", "node" or "brief" in review text there. Say "no linked issue covers this" instead. A feature is judged against a linked issue or a maintainer's agreement in the thread, not against the user's roadmap.
- **Perf numbers.** Ask for measurements only when the repo has benchmarks or a size limit, or you measured a loss.
- **Risk block.** Rate the risk for the summary, but do not ask the PR for a Risk section the repo's template does not have.

Proof, correctness, the premise check and the required checks apply in every repo. Write the review text itself by plain-writing: it is the user's own voice. When `own_repo` is null, gh could not tell. Treat the repo as not owned and say so in the summary.

## Steps

### 1. Gather

Run `pr_info.py --blind`. Read the title, body, linked issues and the roadmap brief, but not the diff or the changed files yet (step 2b). Decide the type from the claim: **fix**, **feature**, or **other** (refactor, docs, dependency update, chore). The type hint is a starting point; the diff confirms it in step 3. A PR that does two things is two reviews, and the comment should say it would be easier to merge as two PRs.

Check the base. `pr_info.py` reports `expected_base` and `base_ok` from the repo's branch policy (`branch_policy.py`): trunk-based repos send everything to the default branch, while gitflow-style repos send features and fixes to `dev` (or `develop`), hotfixes to the default branch, and promote `dev -> next -> main`. A PR against the wrong base is a blocking finding, because merging it would ship work to the wrong stage. The fix is quick: `gh pr edit <n> --base <expected>`. A hotfix against the default branch also needs back-merge PRs into the other integration branches; check they exist or are planned.

Check the repo's visibility. On a private repo, never trigger, re-run or wait on GitHub Actions: CI minutes are billed. Run the checks locally instead. Reading existing check results with `gh pr checks` is fine.

### 2. Prepare

`worktrees.py prepare` puts the base (the merge base the PR was written against) and the head side by side. Use `--tip` to test against the current tip of the base branch when the base has moved a lot since the PR was opened.

Both worktrees get the gitignored files that `.worktreeinclude` names (such as `.env`), copied from the current checkout and listed under `copied`. A check that fails in both worktrees for lack of a gitignored file is not the PR's fault. Report the missing file and suggest adding its pattern to `.worktreeinclude`.

Install dependencies in each worktree only when a step needs to run code (scoped-checks' `checks.py --install`). Installs are slow, so do it once per worktree.

### 2b. Expect

Read `references/blind-review.md` and `references/premise.md`. Before you open the diff, write `expectations.md` in the `notes` folder from `worktrees.py prepare`. Read only the claim (title, body, issue, brief and its acceptance criteria) and the base worktree's docs, examples and public API for that area. Start it with a `## Premise` section. Write the goal in one sentence, whether the problem is shown to be real, and where it comes from in the base code. List the options (do nothing, use what exists, the smallest change, a change at another layer) and pick one. Search the base for existing code that already does the job before you write that none exists. Then list what a complete change would include: behavior, edge cases, callers, public surface, docs, tests, release notes, and what it should not touch. Do not edit the file after you read the diff.

When a caller gives you the claim first and the branch later, write the file and reply before asking for the branch.

### 3. Evaluate by type

Now read the diff (`gh pr diff` or `git diff <merge-base>..<head>`). Before you judge any line, compare the PR's approach with your Premise pick (see "Comparing your design with the PR's" in `references/premise.md`). A shown symptom-only fix, an unproven problem, or an existing feature that does the same job is blocking. A smaller design you can sketch is should-fix. A goal or cost only the maintainer can decide is a question for them. Then mark each expectation `met`, `missing` or `not needed`. List what the diff does that no expectation covers (see "Comparing the diff against them" in `references/blind-review.md`). Run `surface.py --base <base> --head <head>` and check each stale or changed mention. A missing acceptance criterion is blocking. A missing doc, changeset or test for changed behavior, or a stale mention in docs, is a should-fix finding. So is a test weaker than the level the test-strategy skill picks for the change, in a repo the user owns (see "Repos the user does not own"). `audit_tests.py <head> --changed <base>` lists the gaps.

When the risk rating (step 5) is medium or high, or the change touches the public API or its docs, have the docs tested from outside: a new agent that sees only the docs and public signatures writes and runs tests (see "Docs tests" in `references/blind-review.md`). You have read the code, so do not write them yourself. A subagent reviewer reports "docs tests needed" to its caller instead.

Read `references/evaluation.md` for the full criteria and how to measure cost.

**Fix.**

1. Find the problem statement: the PR body, the linked issue, the commit message.
2. Reproduce it on the base. Prefer the test the PR adds: `repro.py base head --copy <that test> -- <command to run it>`. If the PR adds no test, write the smallest reproduction you can (a test file or a script in the review worktree, not committed) and run it the same way.
3. Read the verdict:
   - `proven`: fails on base, passes on head. The fix works for that case.
   - `not-reproduced`: the base passes too. The PR does not show the problem. Do not recommend approval. Before writing the comment, spend a few minutes looking for inputs that do produce the reported symptom (see "When the problem does not reproduce" in `references/evaluation.md`). A found cause turns the comment from "please send a reproduction" into "the real cause is X, shown by this input".
   - `not-fixed`: the head fails too. The fix does not work.
   - `inconclusive`: the command could not run. Fix the setup and try again before judging.
4. Check that the fix addresses the cause, not only the one reproduced case. Look at the other callers of the changed code. A fix that passes `repro.py` can still be at the wrong place. Examples: a retry around a race, a cache over a call made in a loop, a null check where the null should never exist. `proven` only means the reported case is gone.

**Feature.**

In a repo the user does not own, skip the roadmap. Look for a linked issue or a maintainer's agreement instead. Without one, judge value as in item 3, but propose no roadmap entry.

1. Find its roadmap node. `pr_info.py` lists nodes whose brief the body links to, or whose owned paths cover the changed files.
2. **When a node matches**: the goal is agreed, so do not reopen it. Still question the approach. When the brief asks for a workaround, or for something the repo already has, ask the maintainer. Check every acceptance criterion in the brief, and run its `verify` command if it has one. Check the diff stays inside the node's owned paths. Then evaluate simplicity and cost as for any change.
3. **When no node matches**: the feature has not been agreed yet. Judge its value (see `references/features.md`) and lean toward feedback: the comment proposes it as a roadmap addition, with a suggested priority, size and the questions the maintainer must answer. Do not recommend approval until the feature has a node or the maintainer accepts it in the thread. This is the same loop the parallel-roadmap skill uses for ideas that arrive mid-roadmap.

**Other.** Refactors must not change behavior: run the tests on both sides and compare. Dependency updates need the changelog read for breaking changes. Docs need to match the code they describe.

### 4. Required checks (every PR)

Run `python3 <skills>/scoped-checks/scripts/checks.py <head> --run --install --changed <base>`. It runs each check on the PR's changed files only (see the scoped-checks skill), and in full when a config file changed. Run without `--changed` only when no CI runs the full set before merge (a private repo, or no check workflow) and the change touches a module other packages import. Every detected check must pass: lint, format, typecheck, build, tests. When a check also fails on the base, say so; it is not this PR's fault, but it still blocks a clean merge.

On a public repo where CI already ran, `gh pr checks` results count, but still run the checks locally when CI is missing, failed for an unclear reason, or does not cover a kind of check.

### 5. Cost and simplicity

Measure what can be measured, and give numbers: build size with `size_diff.py`, benchmarks when the repo has them and the change touches a hot path, new dependencies with their size and license. Then judge simplicity: is there a smaller change that does the same? Rate the risk with the rubric under "Risk" in `references/evaluation.md`, and check the PR's own Risk block against it.

### 6. Decide

Sort every finding into one of three kinds. Premise findings are sorted the same way and go first:

- **Blocking**: the change does not work, is not proven, breaks a check, breaks compatibility without saying so, or costs clearly more than it gives. Any blocking finding means no approval recommendation.
- **Should fix**: real problems that are small. Two or more of these, or one that touches behavior, also hold back approval.
- **Nit**: style, naming, wording. Nits never hold back approval.

When a premise finding is blocking, keep the rest short: list only the problems that would survive a redesign, and drop nits.

Bugs you find on the base that the PR did not cause and does not touch are not findings against the PR. Mention them under a separate heading ("Found on `<base>`, not caused by this PR") and suggest a separate fix PR against the base branch, so the fix can ship on its own and this PR is not held up. A vulnerability on the base never goes in the review. Report it only to the user, who fixes it with the security-fix skill.

Then:

- **Clean** (no blocking or should-fix findings): no review comment is needed. Hand the approval to the maintainer (step 7). Mention nits only if the author would clearly want them, as one optional comment.
- **Not clean**: post one comment review that says why it cannot be approved yet, with each finding and what would resolve it. Use the format in `references/review-format.md`.

### 6b. Prove your own claims before you write them

Your findings and your suggested code need the same proof the PR's fix does. This holds for the posted review, for answers in chat, and for every later round on the same PR. Before a finding or a suggested fix goes into any text:

1. **Reproduce the problem through the real mechanism.** A stand-in proves nothing until you show it behaves like the real case. Stand-ins include a mock, a manual hold and a forced flag. When you cannot run the real case, say the finding is unproven.
2. **Show the test can fail for the reason you claim.** It fails on the code you call wrong. It passes on known-good code, such as the base. Its assertion checks the stated cause. A test that passes on every version proves nothing.
3. **Run your suggested fix like a PR.** It passes your reproduction and the PR's own tests. The project's checks pass on every file it touches. Apply it to every file with the same pattern, not only the first.
4. **Write the limits in the same message.** List what is proven and what is not before you send it, not when asked.

Until all four are done, label the code a sketch and the finding a question. Never call it a fix. Details and examples are in "Proving your own findings" in `references/evaluation.md`.

### 7. Post and hand off

Reviews are non-blocking: post with `gh pr review <n> --comment --body-file <file>`, never with `--request-changes`.

A request to review a GitHub PR is the go-ahead to post. Run the `gh` commands yourself, without asking first. Never hand the user a command to post or approve by hand. Ask before posting only when the user said to hold the review back (for example "don't post" or "just tell me").

A roadmap with an `auto` merge policy lets the orchestrator merge clean PRs without the maintainer; the reviewer's verdict is one of its inputs (`--review-clean` means no blocking and no should-fix findings). Otherwise, the approval goes to the maintainer that `pr_info.py` reports:

- **The maintainer is the user in this session** (`session_user_is_maintainer: true`): never @-mention their login in the posted text. The review goes out from their own account. When the review is clean, approve it yourself with `gh pr review <n> --approve --body-file <file>`, with the evidence summary as the body. When the PR's `author` is the session user, GitHub refuses the approval. Report the PR as ready to merge instead. Never merge it unless the user asked for that.
- **The maintainer is someone else**: post a short comment review that says the PR is ready for maintainer approval, with the evidence summary, and mention the maintainer's login so they are notified.

In local mode, post nothing. Return the findings and the verdict to the caller.

### 8. Clean up

The reviewer only removes its own review worktrees. It never deletes the PR's branch, locally or on the remote: that belongs to the author, who prunes it after the merge (the pr-author skill does this).


Run `worktrees.py cleanup --all`. It also removes the notes folders, with the expectations and any docs tests. Copy its output line into the final summary as it is printed (`cleanup: no review worktrees left`). If it lists worktrees that are still registered, say so instead of reporting the cleanup as done.

## What the user sees

End with a short summary in the chat:

```
PR #42 fix: sum skipped the first item
Verdict: ready for maintainer approval | not approvable yet | needs a decision (feature not on the roadmap)
Approach: matches my pick (fix at the cause in src/sum.js) | differs: <option and why>
Proof: src/sum.test.js fails on main (exit 1), passes on the branch (exit 0)
Checks: lint pass, typecheck pass, build pass, test pass (local)
Expectations: 18 met, 2 missing (docs/cli.md, empty input), 3 not needed
Surface: 1 stale mention (README.md:42 parseDate), changeset present
Cost: +0.1kB gzip, no new dependencies
Risk: low (PR says low), 2 caller files, reverts alone
Findings: 0 blocking, 1 should fix, 2 nits
Posted: comment review (link) | approved (link) | ready to merge (your own PR, GitHub blocks self-approval)
cleanup: no review worktrees left
```

Write all review text by the plain-writing rules if that skill is installed: short sentences, exact paths and numbers, no metaphors. That governs only what you write. It is not a standard for the PR author's text in a repo the user does not own.
