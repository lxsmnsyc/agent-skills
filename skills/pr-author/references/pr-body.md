# Pull request description

Use this layout. Leave out sections that do not apply. Keep it short, exact and free of narration. If the plain-writing skill is installed, follow its rules. In a repo the user does not own, use its PR template when it has one, and drop the Roadmap and Risk sections.

```
<One or two sentences: what changes and why.>

Depends on #<n>                      <- only for stacked PRs, as the first line

## Changes
- <one sentence per change>

## Proof
- Fails on `<base>`: `<command>` (<result>)
- Passes on this branch: `<command>` (<result>)

## Checks
- Local: lint <pass>, typecheck <pass>, build <pass>, tests <pass>

## Roadmap
- <node id and path to its brief, or "none">

## Cost
- <bundle size change, new dependencies, migrations; numbers where measured>

## Risk
- Rating: <low | medium | high> (estimate in the brief: <level>, or "none")
- Reach: <changed symbols and how many files use them; public API, data or formats touched>
- Undo: <reverts alone, or what else must change; can it be tuned later>
- Trade: <speed, memory or size paid for correctness, measured on base and branch, or "none">
- Coverage: <which tests fail if the changed lines are wrong>

## Not done
- <known gaps, nits left from review, follow-up PRs>
```

## Titles

Use the repo's convention, usually `type(scope): summary` in the imperative, under 72 characters. Match the type to the change: `fix` only when there is a bug that the Proof section shows on the base.

See `references/risk.md` for how to fill in the Risk section.

## Proof for fixes and optimizations

For an optimization, the Proof section gives the measured cost on the base and on the branch. Give the noise too, for example the median and MAD over alternating runs. A gain inside the noise is not proof, and such a change gets no pull request.

The Proof section is what lets the reviewer approve quickly. Name the exact command, and the result on each side (exit code, or expected and actual values). The reviewer will run the same command.
