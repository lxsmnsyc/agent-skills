# Evaluation

How to judge whether a change works, and whether it is worth what it costs.

## Contents

- Correctness
- Proving your own findings
- Simplicity
- Cost
- Risk
- Writing it down

## Correctness

- **Proof over reading.** A reproduction that fails on the base and passes on the head is worth more than any amount of reading the diff. Use `repro.py` for every fix.
- **When the problem does not reproduce.** The report is usually still true; the PR just tested the wrong input. Match the symptom exactly: "a cent too low" points to rounding or floating point, not to a missing item. Then search for inputs that show it. Loop over a range of values and compare against an exact computation, try boundaries (0, 1, halves, the largest values), and try the inputs named in the report. Report the smallest input that fails, on both base and head. Do not name a cause whose effect does not match the reported symptom. When a short search does not find it, suggest the root-cause skill to the user instead of guessing.
- **Cause, not symptom.** A fix that special-cases the reported input often leaves the same bug one input away. Find the cause in the code, then check that the fix is at the cause. Search for other callers of the changed function and for similar code that has the same flaw.
- **Workarounds.** Rounding a float to a fixed number of places before the real rounding, comparing with a tolerance, retrying, sleeping, or special-casing the reported input usually hides the cause. Ask for the exact fix, for example integer cents for money, and treat the workaround as a should-fix finding at least.
- **Tests that would have caught it.** The PR should add a test that fails without the fix. If it adds none, say so, and give the reproduction you wrote as a starting point.
- **Edge cases.** Empty input, one item, very large input, concurrent calls, errors from dependencies, and whatever the problem statement hints at.
- **Behavior outside the claim.** Run the full test suite on the head, not only the new test. Changes in snapshot files or golden output need a reason.

## Proving your own findings

A wrong finding costs more than a missed one. The author applies it, often in more places than you named, and the next reviewer has to find and undo it. Hold your own claims to the bar you hold the PR to.

- **Real mechanism first.** Reproduce with the path the bug report describes: a real streamed response, a real event, a real concurrent call. A simulation (a mocked API, a forced flag, a hold you add by hand) can test a different case. Before you rely on one, run the real case once and check the simulation shows the same result.
- **Know what the test measures.** A rendered value can come from the server markup and not from the code under test. A log can come from an earlier run of a cached fixture. Read what the assertion observes before you trust its result.
- **Controls.** Run the test in three places:
  - On the code you say is wrong, it must fail.
  - On the base or a known-good version, it must pass.
  - With the suspected cause removed, it must pass.

  When it passes everywhere or fails everywhere, it does not test your claim.
- **Why the code is there.** Before you suggest removing a check or a branch, find what it protects. Remove it in a scratch copy and run the suite and your reproduction. A test that then fails names the case your change breaks.
- **Suggested code is a change.** Run it through the same steps as the PR. That means the reproduction, the package tests and the full suite when shared code changes. It also means typecheck, lint and format. Search the repo for the same pattern and apply it everywhere it appears, or say which places you did not cover.
- **Rounds after the first.** When the PR changes after your review, read the whole thread and the new diff before you answer. Check whether the author applied one of your suggestions, and prove it again on the new head. An earlier unproven suggestion that was applied is now a finding against your own review: say so plainly.
- **Correcting a posted claim.** When proof shows a posted finding was wrong, correct it with the test that shows it, not with new reasoning. Do not post the correction until it meets the steps above.

## Simplicity

Ask whether a smaller change would do the same job. The design-level version of this question (another layer, an existing feature, no change at all) is in `premise.md` and comes before this one. Signs that it would:

- New abstractions (classes, options, layers, generic helpers) with a single user.
- Code that handles cases that cannot happen.
- Duplicated logic that already exists elsewhere in the repo.
- Configuration added for something that has one sensible value.
- A large diff for a small behavior change, for example a rename mixed in.

When you suggest a simpler version, show it, at least as a sketch. "Could be simpler" without an alternative is a nit at best.

## Cost

Give numbers. A cost without a number is an opinion.

| Cost | How to measure |
| --- | --- |
| Build size | Build both worktrees, then `size_diff.py base head --glob '<output glob>'`. Report the gzip change of the files users download. |
| Runtime | Run the repo's benchmarks on both sides when the change touches code on a hot path (render loops, request handlers, tight loops, startup). Report the before and after and the command. Run each side at least twice; one run is noise. |
| Dependencies | For each new package: what it adds to the install and the bundle, its license, its last release, and whether the repo already has something that does the job. |
| API surface | New public exports, options, config keys, CLI flags, events. Each one is a promise to keep. Breaking changes need a changeset or release note and a migration path. |
| Data and migrations | New migrations, changed formats, saved state. Can it roll back? Does old data still load? |
| Maintenance | New files, new concepts a reader must learn, new external services. |

When the PR touches a hot path or the bundle and its description has no numbers, ask for them, or measure them with the perf-pass skill's `bench.py` and `size_diff.py`. A change that is slower or bigger than the base without saying so is a should-fix finding. In a repo the user does not own, ask for numbers only when the repo has benchmarks or a size limit. A loss you measured counts too.

Compare the cost against the value. A 2kB increase for a fix to a common crash is cheap. A 2kB increase for an option nobody asked for is not.

## Risk

Use the rubric in pr-author's `references/risk.md`: reach, undo, trade and coverage, rated low, medium or high. Run `python3 <skills>/pr-author/scripts/risk.py --base <base> --head <head>` in the head worktree for the counts.

- **Check the PR's Risk block.** A missing block on a code change is a should-fix finding. A rating below what the rubric gives, with no reason, is a should-fix finding. Give the counts that show it.
- **Trade**: a fix or feature that makes a hot path slower or the bundle bigger without numbers is a should-fix finding. Measure it with `bench.py` or `size_diff.py`.
- **Coverage**: a risky change in untested code needs a test before it merges.
- **Compatibility**: does it change behavior that users, plugins or other packages rely on?
- **Your rating** goes in the review summary. A roadmap orchestrator passes it to `plan.py can-merge --risk`.

High risk does not block a change by itself. It raises the bar for proof and tests.

## Writing it down

Every finding names the file and line, states the problem, gives the evidence (a command and its output, a number, a quote from the diff), and says what would resolve it. A finding without evidence is a question, so write it as a question.
