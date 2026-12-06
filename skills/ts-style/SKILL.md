---
name: ts-style
description: Style rules for this user's TypeScript code, and for `.js` files too. Write for-of loops instead of callback-taking Array methods (map, filter, forEach, reduce, some, every, find, flatMap and the like), write named functions as function declarations whose names start with a verb (components exempt, never `<noun>Of`), comment the steps inside a function rather than the function itself, name files in kebab-case (component files in PascalCase), group folders by feature with tests mirroring `src/` in `test/`, and run the repo's linter and formatter after editing. Use this skill whenever writing, editing or reviewing TypeScript, `.ts`, `.tsx`, `.js` or `.jsx` code, unless the repo's own style rules say otherwise.
---

# TypeScript style

Rules that apply to every repo of this user with `.ts`, `.tsx`, `.js` or `.jsx` code. A repo's own conventions (a CLAUDE.md, a lint config, the existing code) win when they disagree.

## Prefer for-of over Array methods

Iterate with `for...of` instead of an Array method that takes a callback. This is the user's style: their code has far more for-of loops than callback methods. A chain of methods walks the array once per method, and a loop does the work in one pass.

Do not claim the loop is faster. A single `map` over a small array is often faster than a loop with `push`. When speed matters, measure it with the perf-pass skill.

Test files are exempt. `expect(units.map((unit) => unit.id)).toEqual(...)` is fine in a test.

### What becomes a loop

`map`, `filter`, `forEach`, `reduce`, `reduceRight`, `some`, `every`, `find`, `findIndex`, `findLast`, `findLastIndex`, `flatMap`, and `Array.from(items, mapper)`. The same goes for `forEach` on a `Map` or a `Set`.

- A chain becomes one loop: `filter` then `map` is one pass with a `continue`.
- `some`, `every` and `find` keep their short circuit with `return` or `break`.
- A callback that reads the index iterates `entries()`, or uses a counted `for`.
- `Promise.all(items.map(async ...))` becomes a loop that pushes the promises, then `Promise.all` over them.
- `new Map(items.map(...))` becomes an empty `Map` filled in the loop.
- When the linter's `prefer-find` flags `filter(...)[0]`, write a loop with `break`, not `find`.

```ts
// Before
const names = party.filter((unit) => unit.alive).map((unit) => unit.name);
const fainted = party.some((unit) => unit.hp === 0);

// After
const names: string[] = [];
let fainted = false;

for (const unit of party) {
  if (unit.hp === 0) {
    fainted = true;
  }
  if (unit.alive) {
    names.push(unit.name);
  }
}
```

### What stays

- Methods with no per-item callback: `sort`, `join`, `slice`, `includes`, `indexOf`, `concat`, `push`, `at`.
- A `sort` comparator, which no loop replaces.
- A framework's list rendering idiom: `<For each={...}>` in Solid, `items.map(...)` inside React JSX.
- Anything that only shares a name with an Array method: a promise's `.then(...)`, a string's `.includes(...)`.

### Traps

- **Reactivity.** In Solid and other signal-based code, a loop hoisted out of a JSX expression, a memo or an effect stops being tracked. Keep the loop inside the same tracked scope, as the body of the accessor or memo it came from.
- **Types.** Give the accumulator its type (`const names: string[] = []`), so callers still see what the method inferred.
- **Fresh results.** Where the method returned a fresh array the caller may keep, the loop builds a fresh array too, never a shared one.

## Function declarations

Write a named function as a `function` declaration, not as a `const` holding an arrow function.

```ts
// Before
export const heal = (unit: Unit, amount: number): void => { ... };

// After
export function heal(unit: Unit, amount: number): void { ... }
```

Inline callbacks, `sort` comparators, JSX event handlers and functions passed straight to another call stay arrows.

## Comments

Comment the steps inside a function, not the function. Split a body of more than a few lines into sections, one blank line apart. Open each section with a comment that says what the step does, and why when that is not obvious. A reader should be able to follow the function by reading only its section comments.

```ts
function applyDamage(battle: Battle, hit: Hit): void {
  // Shields absorb the hit first, and only the rest reaches the hp.
  const absorbed = Math.min(hit.target.shield, hit.amount);
  hit.target.shield -= absorbed;
  const rest = hit.amount - absorbed;

  // A unit at 0 hp faints at once, before the next hit in the same turn.
  hit.target.hp = Math.max(0, hit.target.hp - rest);
  if (hit.target.hp === 0) {
    faint(battle, hit.target);
  }

  // The log keeps the absorbed part, so the replay can draw the shield breaking.
  battle.log.push({ kind: 'damage', target: hit.target.id, absorbed, rest });
}
```

- A function of one step needs no section comment.
- A doc block goes on exported functions and types only. It says what the thing is for, not what its name already says.
- The wording follows the plain-writing skill: short, full sentences, no history.

## Naming

Start every function name with a verb. A call is an action, so the name says what the call does: `getKey`, `findFile`, `createUnit`, `applyDamage`, `isAlive`, `hasShield`.

```ts
// Before
function unitName(unit: Unit): string { ... }
function damage(unit: Unit, amount: number): void { ... }

// After
function getUnitName(unit: Unit): string { ... }
function applyDamage(unit: Unit, amount: number): void { ... }
```

- Do not name functions `<noun>Of` (`keyOf`, `fileOf`, `ownerOf`). Use `getKey(unit)` for a plain read, or a verb that says the work, such as `findFile`, `readFile` or `createKey`.
- The rule covers methods and arrow functions held in a variable too.
- Components are exempt. A Solid or React component is named for what it renders, in PascalCase: `UnitCard`, not `renderUnitCard`. Classes and types stay nouns.

## Files and folders

These rules cover the inside of a package. The repo layout (`packages/`, `examples/`, `website/` and the rest) belongs to the repo-setup skill.

### File names

- Name files in kebab-case: `define-component.ts`, `cleanup-boundary.ts`, `heading-atx.ts`.
- Component files are the exception. A file that holds a component takes the component's name in PascalCase: `UnitCard.tsx`, `DocPage.tsx`.
- Name a hook's file in kebab-case like any module: `use-setup.ts`, not `useSetup.ts`.
- Name a file for what it holds, not for its kind. `graph.ts` and `scheduler.ts`, not `helpers.ts` or `stuff.ts`.
- A file that holds one function takes the function's name in kebab-case: `getImportIdentifier` lives in `get-import-identifier.ts`.
- Config files keep the name their tool looks for: `tsdown.config.ts`, `vitest.config.ts`, `oxlint.config.ts`.

### Shared files

A folder can hold these files, each only when it has something to put there:

- `index.ts` for the folder's public exports. It only re-exports, and holds no logic.
- `types.ts` for types more than one file uses.
- `constants.ts` for shared constants.
- `utils/` for small helpers, one per file, named for the function. A single `utils.ts` is fine while it stays short.

A type or constant that only one file uses stays in that file.

### Folders

- Group files by feature or domain, not by kind: `core/`, `react/`, `blocks/`, `error/`. Do not make `functions/`, `classes/` or `hooks/` folders.
- Give each folder that other folders import from an `index.ts`, and import from the folder, not from a file inside it.
- Put a family of small, alike files in their own folder, one per file, such as `error/dead-start.ts` and `error/multi-yield.ts`, or `blocks/list.ts` and `blocks/paragraph.ts`.
- Keep the tree shallow. Add a level when a folder holds a family like the ones above, not before.

### Tests

- Unit tests live in `test/` next to `src/`, and mirror its folders: `src/core/graph.ts` is tested in `test/core/graph.test.ts`. Use the folder name the repo already has when it says `tests/`.
- Name unit tests `<name>.test.ts`, or `.test.tsx` when they render JSX.
- Name Playwright tests `<name>.spec.ts`. Name benchmarks `<name>.bench.ts`.
- Test helpers sit in the same folder as the tests that use them, with no `.test` in their name: `test/model/harness.ts`, `test/model/oracle.ts`.

## Lint and format

Most repos of this user extend `@lxsmnsyc/oxlint-config` and format with oxfmt. That config enforces about 150 rules, such as braces on every `if`, `prefer-const` and explicit return types. This skill does not repeat them. After editing, run the repo's linter and formatter on the files you changed, not on the whole repo. Take the command from the lint script (often `oxlint --type-aware`) and pass the file paths, for example `pnpm exec oxlint --type-aware src/a.ts src/b.ts`. Fix what they report. The scoped-checks skill covers the other checks.

## Before finishing

Search the lines your change added for callback Array methods, for example with `git diff -U0 | grep -E '^\+.*\.(map|filter|forEach|reduce|some|every|find|findIndex|flatMap)\('`. Turn each hit outside tests and the "What stays" list into a loop. Search the same lines for `function \w+Of(` and rename each hit. Read the names of the functions the change added, and rename any that does not start with a verb, unless it is a component. List the files the change added with `git diff --name-only --diff-filter=A`, and rename any that breaks the file name rules.
