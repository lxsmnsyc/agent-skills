---
name: test-strategy
description: Pick the strongest test that pays for itself, from a fixed hierarchy. Make the bug impossible with types first, then formal verification, oracle (differential) tests, model-based tests, property tests and fuzzing, example tests, and integration tests last. Says when each level fits and why, and when a level costs more than it returns. Includes `audit_tests.py`, which lists each module's test kinds and the gaps. A gap is a signal in the code that calls for a stronger kind, such as a round-trip, a law, state, untrusted input, concurrency or a reference implementation. Covers regression tests for bugs and vulnerabilities, which test the class of the bug and not only the one input. Use this skill whenever writing tests for new code, choosing a regression test for a bug or a vulnerability, auditing or reviewing a test suite, asking whether code needs formal verification, property tests, model tests, oracle tests or fuzzing, or when repo-setup, pr-author, root-cause, security-fix, perf-pass or pr-review reach a test, even if the user does not say "test strategy".
---

# Test strategy

A test is evidence that the code meets its contract. Kinds of test differ in how much of the contract they cover. Pick the strongest kind that fits the code and is worth its cost. Most modules end at property tests or example tests, and that is a valid result when the reason is written down.

## The hierarchy

From the strongest guarantee to the weakest. Read `references/levels.md` for each level's tools, examples and limits.

| Level | Guarantee | Fits when | Costs |
| --- | --- | --- | --- |
| 0. Types and structure | the bad state cannot be written | almost always: a discriminated union, a branded type, parse at the boundary, an explicit state machine | design time, sometimes an API change |
| 1. Formal verification | proof for every input, or every interleaving of a design | the core is small and stable, the spec is precise, and a failure is costly: lost data, a security hole, a deadlock | a spec, a proof, upkeep on every change |
| 2. Oracle test | same output as a trusted reference, for generated inputs | a reference exists: an old version, a native API, a naive version, another library | the reference must stay simpler than the code |
| 3. Model test | same behavior as a small model, for generated call sequences | behavior depends on the order of calls | a model and one command per operation |
| 4. Property test and fuzzing | a rule holds for generated inputs | a law can be stated: round-trip, idempotence, invariant, metamorphic relation, no crash | covers only the part of the contract the rules state |
| 5. Example test | the listed cases work | regressions, judgment output (messages, formatting), docs by example | covers only the inputs someone thought of |
| 6. Integration and end-to-end | the parts work together | boundaries: I/O, the browser, package wiring | slow, and flaky when the boundary is |

An oracle ranks above a property because it checks the exact output, while each property checks part of it. A model test is an oracle for stateful code: the model is the reference.

## Deciding

Ask in order, and stop at the first yes. Every answer gets one line of reason.

1. **Can types or structure rule the bug out?** Do that first. A test of a state that cannot exist is not needed.
2. **Is the core small, the spec precise and a failure costly enough to justify days of work?** Consider formal verification. For design bugs in concurrency, schedulers or protocols, model the design in TLA+ or Alloy instead of proving the code. Ask the user before you start one: it is days of work, not minutes.
3. **Is there a trusted reference?** Write an oracle test. For stateful code, write a model test.
4. **Can you state a law?** Write property tests. For input from outside the process, add a no-crash property or a fuzz target.
5. **Otherwise** write example tests.
6. **Always** keep a plain example test for each bug found at any level, with the smallest failing input.

Integration tests are not on this ladder. Add them for each boundary the unit tests cannot reach, whatever level the units end at.

A level is skipped for a reason, never by default:

- No generated tests for thin wrappers, I/O glue, UI layout, config, and code that only calls another library.
- No formal verification for code that changes every week, or when the spec would be as long as the code.
- No oracle that repeats the code's own logic. It repeats its bugs too.

## Uses

### New code or a change

Decide per module the change adds or changes, before you write its tests. Report the level and the reason per module, including the modules you left at examples. In TS repos with vitest, set up fast-check as `references/fast-check.md` says.

### A regression test for a bug

A bug is one input of a class of inputs. Test the class.

1. Write the smallest failing example first. It proves the bug on the base and stays as the regression case.
2. Name the rule the bug broke. Examples: a round-trip that lost data, an invariant that went false, a reachable state that should not be, output that differs from a reference.
3. Run the hierarchy on that rule. When a generated test fits, write it and check that it finds the bug on the base with the default number of runs. Try at least 5 seeds. When it misses the bug on some seeds, bias the generator toward the bug's class before it counts. Mix in the risky values with `fc.oneof` or `fc.constantFrom`.
4. When the fix lands, both tests pass.

root-cause hands the minimal reproduction over as the example. pr-author and roadmap fix nodes add the stronger test.

### A vulnerability

A vulnerability test must fail reliably on the release branch, cover the class of the attack and not publish a working exploit. Read `references/security.md` before you write it. The security-fix skill sends its step 6 here.

### An audit

```
python3 <skill>/scripts/audit_tests.py <repo>                  # every module
python3 <skill>/scripts/audit_tests.py <repo> --changed <base> # modules a branch touches
python3 <skill>/scripts/audit_tests.py <repo> --json
```

The header lists the test files per kind, the formal specs and proofs, and the generator libraries in use. Each module line has a status:

- `gap`: a signal in its code calls for a stronger kind than its tests have. `missing` names the kinds.
- `untested`: no test reaches it and nothing calls for more than examples.
- `ok`: tests reach it and no signal asks for more.

Signals are guesses from names:

- `round-trip`: parse and print, encode and decode, to and from
- `law`: sort, normalize, merge, diff
- `stateful`: caches, stores, queues, graphs, machines
- `untrusted-input`: parsers, decoders, sanitizers
- `concurrency`: locks, workers, atomics
- `reference-impl`: a legacy, naive or reference file next to the module

Read each `gap` and drop the false ones. Then run the hierarchy on what is left and report per module: the level it is at, the level it should be at, and why. Skipped modules are listed with their reason too.

Tests that the script cannot map to a module are listed under `unmapped tests`. Read them before you call a module untested.

## Rules

- Generated tests keep the default run count (100 in fast-check) in CI. Longer runs go behind an environment variable.
- A failure prints a seed and a shrunk counterexample. Fix the bug, then add the counterexample as an example test.
- Generators make valid inputs. Test rejection of invalid input with its own property.
- A formal spec or proof lives in the repo next to what it models, in `specs/` or the module's folder. It runs in the check workflow, or it goes stale.
- Report the decision per module, with the level and the reason. Writing tests is a separate step from deciding them.
