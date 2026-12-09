# The levels

Each level says what it proves, when it fits, when it does not, and the tools per language.

## 0. Types and structure

Proves: the bad state has no representation, so no input reaches it.

Fits:

- Flags that combine into states: replace them with a discriminated union and a transition function. repo-setup's `scan_states.py` finds them.
- Values that must be checked before use (paths under a root, sanitized HTML, validated IDs): a branded type that only the check can produce.
- Input from outside: parse it into a typed value at the boundary, once. Code past the boundary takes the typed value.

Does not fit when the rule depends on values the type system cannot see, such as "sorted" or "balanced". Test those at a lower level.

## 1. Formal verification

Proves: the rule holds for every input, or every interleaving of a design.

Fits only when all three hold:

- The core is small and changes rarely.
- The spec is precise and shorter than the code.
- A failure is costly. Examples: lost or corrupted data, a security boundary, a deadlock in a scheduler, a sync protocol, a native parser of untrusted input.

Two kinds, and the first is the one that usually pays:

- **Design models.** TLA+ (TLC or Apalache) or Alloy. Model the algorithm, not the code: the states, the steps, and the invariants and liveness rules. Fits schedulers, reactive graphs with batching, caches with invalidation, sync and retry protocols, lock orders. A model of a few hundred lines finds interleavings that tests do not reach.
- **Code proofs.** Dafny, Lean or Coq for verified code. Kani (bounded model checking), Prusti, Creusot or Verus for Rust. CBMC for C. Fits small pure cores such as a codec, a checked arithmetic library or an allocator.

TypeScript and Python have no practical code-proof tooling. For those, use a design model, or the next levels. Between a model test and a design model sits `fc.scheduler()`, which runs generated interleavings of promises against a model.

Does not fit code that changes every week, or a spec as long as the code. It also does not fit when nobody will keep the spec in step. A stale spec proves nothing. Ask the user before starting one.

## 2. Oracle test

Proves: the code gives the same output as a trusted reference, for every generated input.

References, from the most common:

- The old implementation during a refactor, a rewrite or a perf-pass option. Keep it in the test folder until the new one ships.
- A native API: `JSON.parse`, `structuredClone`, `Intl`, `URL`, `Array.prototype.sort` with a comparator.
- A naive version written for the test. Examples: a linear scan for an index, a full recompute for an incremental update, brute force for a search.
- Another library with the same contract, or the spec's reference implementation.

Fits whenever such a reference exists. It is stronger than a property because it checks the whole output.

Does not fit when the reference shares the code's logic or its bugs. The reference must be simpler than the code, or independent of it.

## 3. Model test

Proves: after any generated sequence of calls, the object agrees with a small model.

Fits objects whose behavior depends on the order of calls: caches, stores, queues, pools, undo stacks, reactive graphs, state machines, connection or session lifecycles. The model is a `Map`, an array or a transition table, written in the test apart from the code.

Tools: `fc.commands` with `fc.modelRun` or `fc.asyncModelRun` (TypeScript), `RuleBasedStateMachine` (Hypothesis), `proptest-state-machine` (Rust), `rapid.StateMachine` patterns (Go).

## 4. Property test and fuzzing

Proves: a stated rule holds for every generated input.

Rules that are worth stating:

- **Round-trip**: `decode(encode(x))` equals `x`.
- **Idempotence**: `normalize(normalize(x))` equals `normalize(x)`.
- **Invariant**: the output is sorted and a permutation of the input. The resolved path stays under the root.
- **Algebraic law**: `merge` is associative. `diff` then `apply` gives the target.
- **Metamorphic relation**: adding a filter never grows the result. Reversing the input reverses the output.
- **No crash**: any valid input returns without throwing.

Fuzzing is the no-crash rule run for longer, with coverage feedback, on input from outside the process. Use it for parsers, decoders and protocol handlers.

Tools: fast-check (TypeScript), Hypothesis (Python), proptest or quickcheck (Rust), rapid or `testing/quick` (Go). Fuzzing: Go native fuzzing (`func FuzzX`), cargo-fuzz, Atheris, Jazzer.js.

Does not fit when no rule can be stated without restating the code. Then write examples.

## 5. Example test

Proves: the listed inputs give the listed outputs.

Fits:

- Regressions: every bug found at any level keeps its smallest input as an example.
- Output that is a judgment call: messages, formatting, rendered markup.
- Docs by example: the cases a reader learns the API from.
- Code with no rule worth stating.

## 6. Integration and end-to-end

Proves: the parts work together across a boundary.

Fits I/O, the browser (Playwright), the CLI as a user runs it, and the wiring between packages. Keep few of them. Each one covers a boundary the unit tests cannot reach, not logic they can.
