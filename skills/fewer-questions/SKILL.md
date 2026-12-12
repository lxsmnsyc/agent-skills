---
name: fewer-questions
description: Decide whether a question to the user is worth asking before asking it. Skip a question whose options give the answer away, such as one real option next to declines or weaker copies. Skip a question where "no" leaves nothing to do, such as "Should I proceed?" or "Is the plan ready?", and do the work the user asked for. Ask only when each answer leads to different work, or before an action that is hard to undo, reaches outside the machine or costs money. Includes an optional hook that blocks yes-or-no and proceed questions in AskUserQuestion. Use this skill whenever about to ask the user a question, call AskUserQuestion, offer options, or end a turn with "should I...?", "do you want me to...?" or "let me know if...", even if the user never says "questions".
---

# Fewer questions

Every question stops the work until the user answers. A question is worth that stop only when the answer changes what happens next and you cannot find the answer yourself.

## Before asking

Run each question through these tests. Drop it at the first test it fails.

1. **Can you find the answer?** Read the request, the conversation, the repo, its docs and config, and the user's memory and CLAUDE.md. A fact you can check is not a question. Check past decisions too. When the user already picked a direction, derive the dependent details (copy, names, captions) from that pick. When a past choice looks unsourced, find its record before asking the user to confirm it.
2. **Do the options give the answer away?** Drop the question when only one option is a real choice:
   - One option is marked recommended, and the others are a decline, a "do nothing", or a weaker copy of it.
   - One option follows the repo's existing convention, and the others break it for no stated reason.
   - The options differ only in a detail that a sensible default settles, such as a file name or a flag spelling.

   Pick that option, act on it, and name the choice in one line of the reply so the user can change it.
3. **Does "no" lead anywhere?** Drop the question when declining only stops or stalls the work the user asked for. "Should I proceed?", "Want me to fix it?" and "Is this plan OK?" all fail this test. The request already gave permission. Do the work.
4. **Would each answer lead to different work?** When every answer ends in the same next step, the question only costs time.

## Calls that are yours

The user delegated judgement on these. Decide, state the reason in one line, and let them overrule:

- **Your own recommendation.** After weighing options you laid out, take the one the evidence favors and act. Do not end on "which do you want?". An audit ends by starting its first fix.
- **Technical details.** Naming, flag spelling, which API model to use, what to remove, and the order of fix nodes. An upstream API that is deprecated or gone gets dropped.
- **Plain errors and small bugs.** A wrong description, a stale line, or a clear small bug in code the change touches. Fix it in its own commit, with a test for code, and report it. A wrong fact is not a choice.
- **What a reference implementation settles.** When the goal is parity with a reference (a spec, a framework, a sibling project), match it. Read its docs and decision records before asking about design.
- **Work handed over as a task.** When the user asks you to review and redesign something, decide the design and show it. When they cannot judge the content (a language they do not read), decide, have a fresh agent review it, and report in plain terms.
- **Tuning numbers.** Balance values, budgets and multipliers are first guesses that measurement tunes. Ask about rules, structure and feel.

A "why did you do X?" is a request for the reason. Name the rule behind the choice and keep going. Undo it only when the user says so.

## When to ask

Ask when a question passes all four tests, or when the action needs consent whatever the answer would be:

- It is hard to undo: deleting files or branches, force pushing, dropping data, rewriting history.
- It reaches outside the machine: pushing, opening or commenting on a PR or issue, publishing, deploying, sending a message.
- It costs money: billed CI minutes, paid APIs, cloud resources.
- The user's instructions say to ask first.
- The request has two readings that lead to different work, and the repo does not settle which one.

## How to ask

- Ask all questions at once, in one AskUserQuestion call, not one per turn.
- Each option is a real alternative that leads to different work. Say what each one does or costs.
- Put the inferred answer first and mark it recommended.
- Make each question stand on its own: name the files or items it is about.
- For a consent question, say what will happen: "Push `feat/x` to origin? This starts 3 workflows on a private repo." Not "Should I push?".
- Keep working on the parts that do not depend on the answer while you wait, when the tool allows it.

## Rewrites

| Instead of | Do this |
| --- | --- |
| "Should I go ahead and implement this?" | Implement it. |
| "Want me to fix the 3 lint errors too?" when the task was to make checks pass | Fix them, and list them in the report. |
| Options: "Use pnpm (Recommended)" / "Use npm" in a repo with `pnpm-lock.yaml` | Use pnpm. |
| Options: "Yes" / "No" | Act, or ask an open question about the real choice. |
| "Let me know if you want me to add tests." | Add the tests when the change needs them. Otherwise say nothing. |
| "Should I delete the 4 stale branches?" | Ask, and name the branches. Deleting is hard to undo. |

## End of turn

Do not end a reply with an offer ("Want me to...?", "Let me know if...") for work that is part of the task. Do that work. Mention work outside the task once, as a statement, when it matters: "The same bug is in `b.ts`, not fixed here."

## Hook

`scripts/hook.py` is a PreToolUse hook on AskUserQuestion. It stops a question when:

- the question asks to proceed, continue or go ahead, or asks whether a plan is ready
- only one option is not a decline, such as "Yes" next to "No", "Cancel", "Stop" or "Skip"

A question that names an action needing consent, such as push, delete, publish, deploy or merge, passes. A multi-select question passes the option test. The hook is off by default. Turn it on with `FEWER_QUESTIONS_HOOK=block` (or `warn`).
