# Vulnerability tests

security-fix step 6 writes a test that fails on the release branch. That test has three jobs. It proves the vulnerability. It covers the class, so a variant of the attack also fails. It publishes no working exploit when the release branch is pushed.

## Pick the level

Run the hierarchy on the rule the vulnerability breaks, not on the reporter's payload.

1. **Types and structure.** The fix can make the unsafe value impossible, such as a `SafePath` that only the resolver can make. Then the type is the main defense. Still keep the test below, because the type guards only the code that uses it.
2. **Oracle.** A vetted implementation of the same check may exist, such as the platform's URL parser or a maintained sanitizer. Compare against it for generated inputs.
3. **Property on the invariant.** The usual pick. State what must hold for every input, and generate inputs biased toward the attack's class.
4. **Fuzz target.** For crashes, hangs and memory errors in parsers and decoders, add a fuzz target next to the property.
5. **Example.** The smallest input that fails on the release branch, kept as a regression case.

## Invariants by class

| Class | Invariant to test | Generator bias |
| --- | --- | --- |
| Path traversal | the resolved path stays under the root | `..`, `.`, encoded separators, absolute paths, mixed separators, null bytes |
| Prototype pollution | `Object.prototype` is unchanged after the call | key paths with `__proto__`, `constructor`, `prototype` |
| Injection (HTML, SQL, shell) | parsing the output gives no element, token or argument the input did not ask for | quotes, angle brackets, backticks, separators, newlines, encodings |
| ReDoS and algorithmic cost | the work done grows at most linearly with input size | repeated prefixes that almost match. Measure a step counter or input-size ratios, not wall time |
| Auth and access checks | no generated sequence of calls reaches a resource without the right role | a model test with roles as part of the state |
| Memory safety | no crash or sanitizer report | fuzz target with the format's grammar |

## It must fail reliably

A test that fails on some seeds is not a confirmation. Before you report the vulnerability as confirmed:

- Run the generated test on the release branch with at least 5 seeds. It must fail on all of them.
- When it does not, bias the generator until it does: mix the risky values in with `fc.oneof`, or shrink the input space.
- Keep the smallest counterexample as an example test. It fails on every run, whatever the seed.

## Do not publish an exploit

The test becomes public when the release branch is pushed, at the same moment as the fix. The advisory holds the details, so the test should not.

- Name the test after the invariant ("keeps resolved paths under the root"), not the attack. No CVE or GHSA IDs, no "exploit", "attack" or "bypass" in names or comments.
- Do not copy the reporter's proof of concept. The example case is the smallest generic input that breaks the invariant, not the full chain from the report.
- A generator biased toward the class is fine to publish. It shows what the code guards against, as the fix diff already does.

## Same sink, other callers

Run the property against every function that reaches the same sink, such as every caller of the path resolver. Each one that fails is part of the same private fix. It does not go to a public issue or pull request.
