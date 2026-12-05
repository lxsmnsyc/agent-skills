# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A Claude Code plugin (`agent-skills`, marketplace `lxsmnsyc-agent-skills`) made of Agent Skills. There is no build step and no package manager. Each skill is Markdown instructions plus optional Python 3 scripts that use only the standard library.

## Commands

```
python3 -m unittest discover tests                    # all tests
python3 -m unittest tests.test_plan                   # one file
python3 -m unittest tests.test_plan.PlanTest.test_x   # one test
```

Run the test file for the skill you changed, not the whole suite.

Never run `claude plugin eval`. It costs tokens. Check eval cases and skill changes with the local scripts and unit tests instead.

## Layout

- `skills/<name>/SKILL.md`: the skill. Its frontmatter `description` decides when it triggers, so it lists trigger phrases ("Use this skill whenever ...").
- `skills/<name>/scripts/`: helper scripts the skill tells the agent to run (`plan.py`, `checks.py`, `debate.py` and the like). `parallel-roadmap/scripts/wave.workflow.js` is a Workflow tool script, not Node code.
- `skills/<name>/references/` and `templates/`: files the skill loads on demand, to keep `SKILL.md` short.
- `skills/<name>/evals/<case>/`: eval cases for `claude plugin eval` (`case.yaml`, `prompt.md`, `graders/NN-*.md`, `place-files.sh` and `files/` to scaffold the fixture repo). Cases about private repos are named `private-*` and are gitignored, as are `evals/results/`.
- `tests/test_<skill>.py`: unittest tests for each skill's scripts. They import the script by adding its `scripts/` folder to `sys.path`, or run hooks as subprocesses with a JSON event on stdin.
- `.claude-plugin/plugin.json`: plugin manifest, version, and the hook registrations.

## Hooks

`plugin.json` registers PreToolUse hooks: `plain-writing` and `scoped-checks` on Bash, `changesets` on Write/Edit/MultiEdit, `fewer-questions` on AskUserQuestion. Each hook is off until its env var is set: `PLAIN_WRITING_HOOK`, `SCOPED_CHECKS_HOOK`, `CHANGESETS_HOOK` or `FEWER_QUESTIONS_HOOK`. The value `block` exits 2 and sends the reason to Claude. The value `warn` only logs. A new hook follows the same pattern and gets a README section showing how to turn it on.

## Skills depend on each other

Skills name each other and hand work along:

- goal-debate's `debate.md` becomes parallel-roadmap's `GOAL.md`.
- parallel-roadmap workers run pr-author.
- pr-author self-reviews with pr-review.
- root-cause routes to pr-author, a roadmap fix node, issue-author or security-fix.
- pr-review runs scoped-checks' `checks.py`.

A skill's interface is its scripts' flags and output and its file formats, such as `brief.md` frontmatter or `ledger.json`. When you change one, grep the other skills for references. Update them in the same change.

## Adding or changing a skill

Every addition or fix does all of these in one commit:

1. Bump `version` in `.claude-plugin/plugin.json` (minor for a new feature or skill, patch for a fix).
2. A new skill also goes into the skill list in `plugin.json`'s `description` and the README's skill list, and gets a README section of its own. Update `marketplace.json`'s description when the summary changes.
3. Add or update `tests/test_<skill>.py` for any script change.

Prose in skills, README, commits and PRs follows the plain-writing skill: short sentences, no em-dashes, no stock phrases or metaphors. Check with `python3 skills/plain-writing/scripts/check_prose.py <file>`.

Commits use Conventional Commits scoped by skill, such as `feat(pr-review): ...` or `fix(scoped-checks): ...`, with a body that says what changed and ends with the version bump.
