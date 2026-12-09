# fast-check in TypeScript repos

How to write property, model and oracle tests with fast-check and vitest. Which modules need them is decided with the hierarchy in `SKILL.md`.

## Setup

Use fast-check. Install it only in the packages that need it:

```bash
pnpm add -D fast-check@latest @fast-check/vitest@latest
```

`@fast-check/vitest` adds `test.prop`. The tests sit in the package's normal vitest suite, so `pnpm test` and the check workflow run them with no other change.

```ts
import { fc, test } from '@fast-check/vitest';
import { expect } from 'vitest';
import { parse, stringify } from '../src';

test.prop([fc.jsonValue()])('stringify round-trips through parse', (value) => {
  expect(parse(stringify(value))).toEqual(value);
});
```

A model test lists one command class per public operation. Each command checks the real object against the model, then updates the model:

```ts
import fc from 'fast-check';
import { test } from 'vitest';
import { LRU } from '../src';

class SetCommand implements fc.Command<Map<string, number>, LRU<string, number>> {
  constructor(readonly key: string, readonly value: number) {}
  check() {
    return true;
  }
  run(model: Map<string, number>, real: LRU<string, number>) {
    real.set(this.key, this.value);
    model.delete(this.key);
    model.set(this.key, this.value);
    if (model.size > real.capacity) {
      model.delete(model.keys().next().value!);
    }
  }
  toString() {
    return `set(${this.key}, ${this.value})`;
  }
}

test('LRU agrees with a Map model', () => {
  const key = fc.constantFrom('a', 'b', 'c', 'd');
  const commands = [fc.tuple(key, fc.integer()).map(([k, v]) => new SetCommand(k, v))];
  fc.assert(
    fc.property(fc.commands(commands), (cmds) => {
      fc.modelRun(() => ({ model: new Map(), real: new LRU(3) }), cmds);
    }),
  );
});
```

Use `fc.asyncModelRun` for async objects. Add a `GetCommand` and the other operations the same way.

An oracle test generates inputs and compares the module with its reference. Keep the reference in the test folder, for example `test/model/oracle.ts`:

```ts
import { fc, test } from '@fast-check/vitest';
import { expect } from 'vitest';
import { sortStable } from '../src';
import { sortStableNaive } from './oracle';

test.prop([fc.array(fc.record({ key: fc.integer({ min: 0, max: 5 }), id: fc.nat() }))])(
  'sortStable agrees with the naive version',
  (items) => {
    const byKey = (a: { key: number }, b: { key: number }) => a.key - b.key;
    expect(sortStable(items, byKey)).toEqual(sortStableNaive(items, byKey));
  },
);
```

For async code whose result depends on the order promises settle, `fc.scheduler()` runs generated orders against a model.

## Rules

- Keep the default number of runs (100) so the check workflow stays fast. A longer run goes behind an environment variable, for example `numRuns: process.env.FC_RUNS ? Number(process.env.FC_RUNS) : undefined`.
- A failure prints a seed and a shrunk counterexample. Fix the bug, then add the counterexample as a plain example test, so it is checked on every run whatever the seed.
- Generators make valid inputs only. When a module rejects some inputs, test the rejection with its own property.
- Report the decision per module to the user, with the kind and the reason, including the modules you skipped.
