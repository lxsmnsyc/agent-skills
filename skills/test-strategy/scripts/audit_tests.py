#!/usr/bin/env python3
"""Audit how a repo's modules are tested, against the test-strategy levels.

Usage:
  audit_tests.py [root] [--json] [--changed [BASE]] [--min-lines N]

For each source module it lists the kinds of test that reach it (example,
property, model, oracle, fuzz), the signals in its code that suggest a stronger
kind fits, and the gaps between the two. The header lists the formal specs and
proofs in the repo and the generator libraries the repo depends on.

Kinds come from patterns in the test files. Signals come from names in the
source. Both are guesses: the output is a list of places to read, not a verdict.
JS and TS, Python, Go and Rust are read. Exit code is always 0.

  --changed [BASE]  only modules changed since the merge base with BASE (default
                    branch when no value), plus uncommitted and untracked files,
                    and modules whose tests changed
  --min-lines N     skip modules under N non-blank lines that have no tests and
                    no signals (default 30)
"""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path

JS = {".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"}
SOURCE = JS | {".py", ".go", ".rs"}
SKIP_DIRS = {"node_modules", "dist", "build", "coverage", ".git", ".worktrees", ".next", ".output",
             ".vercel", ".turbo", "target", "vendor", "__pycache__", ".venv", "venv", ".tox"}
TEST_DIRS = {"test", "tests", "__tests__", "e2e", "spec"}
TEST_NAME = re.compile(r"\.(test|spec)\.[cm]?[jt]sx?$|^test_\w*\.py$|_test\.(py|go)$")
SKIP_NAME = re.compile(r"\.d\.[cm]?ts$|\.config\.[cm]?[jt]s$|\.bench\.\w+$|^conftest\.py$|^setup\.py$")
FORMAL_EXT = {".tla": "TLA+", ".als": "Alloy", ".dfy": "Dafny", ".lean": "Lean"}
COQ = re.compile(r"^\s*(Theorem|Lemma|Proof)\b", re.M)
RUST_PROOF = re.compile(r"#\[kani::proof\]|#\[(?:requires|ensures)\(|\bverus!")
RUST_INLINE = re.compile(r"#\[cfg\(test\)\]")

KINDS = ("example", "property", "model", "oracle", "fuzz")
PROPERTY = re.compile(r"\b(?:test|it)\.prop\b|\bfc\.(?:assert|property|asyncProperty)\b|@given\(|\bproptest!|"
                      r"\bquickcheck\b|\bquick\.Check\(|\brapid\.Check\(")
MODEL = re.compile(r"\bfc\.(?:commands|modelRun|asyncModelRun|scheduledModelRun)\b|\b(?:async)?[mM]odelRun\(|"
                   r"RuleBasedStateMachine|ReferenceStateMachine|prop_state_machine!")
FUZZ = re.compile(r"\bfunc Fuzz\w*\(|fuzz_target!|\batheris\b|@jazzer|FuzzedDataProvider")
ORACLE = re.compile(r"\b\w*(?:oracle|reference|naive|legacy|baseline)\w*\b", re.I)
CASE = re.compile(r"^\s*(?:it|test)(?:\.\w+)?\s*\(|^\s*def test_\w+|^\s*func Test\w+\(|#\[test\]", re.M)
GEN_CASE = re.compile(r"\b(?:test|it)\.prop\b|\bfc\.assert\(|@given\(|\bfc\.commands\b")

JS_IMPORT = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(\s*|\brequire\s*\(\s*|^\s*import\s+)['"]([^'"]+)['"]""", re.M)
PY_IMPORT = re.compile(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", re.M)

NAME = re.compile(r"\b(?:function\*?|def|func|fn|class|struct|interface|trait)\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)|"
                  r"\b(?:const|let|var)\s+([A-Za-z_]\w*)\s*=\s*(?:async\s*)?(?:function\b|\(|[A-Za-z_]\w*\s*=>)")
METHOD = re.compile(r"^\s*(?:async\s+|static\s+|public\s+|private\s+)*([a-z_]\w*)\s*\([^)]*\)\s*(?::\s*[^{=;]+)?\{",
                    re.M)
KEYWORDS = {"if", "for", "while", "switch", "catch", "return", "function", "constructor", "super"}
PAIRS = [("parse", ("print", "stringify", "format", "serialize", "render", "emit")), ("encode", ("decode",)),
         ("serialize", ("deserialize",)), ("compress", ("decompress",)), ("encrypt", ("decrypt",)),
         ("pack", ("unpack",)), ("escape", ("unescape",)), ("marshal", ("unmarshal",))]
LAW = ("sort", "normalize", "normalise", "merge", "diff", "canonicalize", "dedupe", "union", "intersect",
       "compare")
UNTRUSTED = ("parse", "tokenize", "tokenise", "lex", "decode", "deserialize", "unmarshal", "sanitize", "sanitise",
             "escape", "validate")
STATEFUL = re.compile(r"cache|store|queue|pool|stack|heap|graph|scheduler|machine|reducer|registry|buffer|lru|"
                      r"history|undo|signal|atom", re.I)
CONTAINER = re.compile(r"\b(?:class|struct)\s+([A-Za-z_]\w*)")
CONCURRENCY = re.compile(r"\bAtomics\.|\bSharedArrayBuffer\b|\bnew Worker\(|\bMutex\b|\bSemaphore\b|\bRwLock\b|"
                         r"\bsync\.(?:Mutex|RWMutex|WaitGroup)\b|\bgo func\b|\bthreading\.|"
                         r"\basyncio\.(?:Lock|Queue|Semaphore)\b|\btokio::(?:spawn|sync)\b|\bstd::thread\b|"
                         r"\bcompare_?[aA]nd_?[sS]wap\b")
REFERENCE_STEM = re.compile(r"(^|[-_.])(legacy|naive|reference|slow|old)([-_.]|$)", re.I)

SUGGEST = {"round-trip": "property", "law": "property", "stateful": "model", "untrusted-input": "fuzz",
           "concurrency": "formal-design", "reference-impl": "oracle"}
SATISFIED_BY = {"property": {"property", "oracle", "model"}, "model": {"model"}, "oracle": {"oracle"},
                "fuzz": {"fuzz", "property", "oracle"}}
GENERATOR_DEPS = {"fast-check": "fast-check", "@fast-check/vitest": "fast-check", "jsverify": "jsverify",
                  "@jazzer.js/core": "jazzer.js", "hypothesis": "hypothesis", "atheris": "atheris",
                  "proptest": "proptest", "quickcheck": "quickcheck", "kani-verifier": "kani",
                  "libfuzzer-sys": "cargo-fuzz", "arbitrary": "arbitrary", "pgregory.net/rapid": "rapid"}


def walk(root):
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).parts
        if any(p in SKIP_DIRS or (p.startswith(".") and p != ".") for p in rel[:-1]) or not path.is_file():
            continue
        yield path


def read(path):
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""


def is_test(rel):
    return bool(TEST_NAME.search(rel.name)) or any(p in TEST_DIRS for p in rel.parts[:-1])


def detect_kinds(text):
    kinds = set()
    if PROPERTY.search(text):
        kinds.add("property")
    if MODEL.search(text):
        kinds.add("model")
    if FUZZ.search(text):
        kinds.add("fuzz")
    if kinds & {"property", "model"} and ORACLE.search(text):
        kinds.add("oracle")
    if len(CASE.findall(text)) > len(GEN_CASE.findall(text)):
        kinds.add("example")
    return kinds


def resolve_js(test, spec, sources):
    if not spec.startswith("."):
        return None
    base = Path(os.path.normpath(test.parent / spec))
    stem = base.with_suffix("") if base.suffix in JS else base
    candidates = [base, *(stem.with_suffix(ext) for ext in sorted(JS)), *(stem / f"index{ext}" for ext in sorted(JS))]
    for cand in candidates:
        if cand in sources:
            return cand
    return None


def strip_test_name(name):
    return re.sub(r"\.(test|spec)(?=\.[cm]?[jt]sx?$)", "", name)


def map_test(test, text, sources, by_stem):
    hits = set()
    suffix = test.suffix
    if suffix in JS:
        for spec in JS_IMPORT.findall(text):
            hit = resolve_js(test, spec, sources)
            if hit:
                hits.add(hit)
        sibling = test.with_name(strip_test_name(test.name))
        if sibling in sources:
            hits.add(sibling)
        parts = list(test.parts)
        for i, p in enumerate(parts):
            if p in TEST_DIRS:
                mirror = Path(*parts[:i], "src", *parts[i + 1:-1], strip_test_name(test.name))
                if mirror in sources:
                    hits.add(mirror)
    elif suffix == ".py":
        stem = re.sub(r"^test_|_test$", "", test.stem)
        hits.update(p for p in by_stem.get((stem, ".py"), []))
        for a, b in PY_IMPORT.findall(text):
            dotted = (a or b).split(".")
            tail = "/".join(dotted)
            for src in sources:
                s = src.as_posix()
                if src.suffix == ".py" and (s.endswith(tail + ".py") or s.endswith(tail + "/__init__.py")):
                    hits.add(src)
    elif suffix == ".go":
        same = test.with_name(test.name.replace("_test.go", ".go"))
        if same in sources:
            hits.add(same)
        else:
            hits.update(s for s in sources if s.parent == test.parent and s.suffix == ".go")
    if not hits:
        hits.update(find_mentioned(text, sources))
    return hits


def find_mentioned(text, sources):
    """Sources a test names by path, such as a script it runs as a subprocess."""
    scored = []
    for src in sources:
        if len(src.parts) < 2 or "/".join(src.parts[-2:]) not in text:
            continue
        score = sum(1 for p in src.parts[:-2] if p in text)
        scored.append((score, src))
    if not scored:
        return set()
    best = max(score for score, _ in scored)
    return {src for score, src in scored if score == best}


def collect_names(text, suffix):
    names = []
    for groups in NAME.findall(text):
        for n in groups:
            if n and n not in KEYWORDS:
                names.append(n)
    if suffix in JS:
        names.extend(n for n in METHOD.findall(text) if n not in KEYWORDS)
    return names


def split_word(name, words):
    """Return (word, rest) when name starts with one of words as a whole word, else None."""
    n = name[:1].lower() + name[1:]
    for word in words:
        if n.startswith(word):
            rest = n[len(word):]
            if not rest or rest[0] == "_" or rest[0].isdigit() or rest[0].isupper():
                return word, rest.lstrip("_").lower()
    return None


def find_round_trip(names):
    for a, bs in PAIRS:
        left = [(n, split_word(n, (a,))) for n in names]
        left = [(n, hit[1]) for n, hit in left if hit]
        right = [(n, split_word(n, bs)) for n in names]
        right = [(n, hit[1]) for n, hit in right if hit]
        for ln, lrest in left:
            for rn, rrest in right:
                if lrest == rrest or not lrest or not rrest:
                    return f"{ln}/{rn}"
    tos = {hit[1]: n for n in names if (hit := split_word(n, ("to",))) and hit[1]}
    froms = {hit[1]: n for n in names if (hit := split_word(n, ("from",))) and hit[1]}
    for rest in sorted(set(tos) & set(froms)):
        return f"{tos[rest]}/{froms[rest]}"
    return None


def detect_signals(rel, text, names, siblings):
    signals = []
    pair = find_round_trip(names)
    if pair:
        signals.append(("round-trip", pair))
    law = [n for n in names if split_word(n, LAW)]
    if law:
        signals.append(("law", law[0]))
    untrusted = [n for n in names if split_word(n, UNTRUSTED)]
    if untrusted:
        signals.append(("untrusted-input", untrusted[0]))
    containers = [c for c in CONTAINER.findall(text) if STATEFUL.search(c)]
    if containers:
        signals.append(("stateful", containers[0]))
    elif STATEFUL.search(rel.stem) and CONTAINER.search(text):
        signals.append(("stateful", rel.stem))
    conc = CONCURRENCY.search(text)
    if conc:
        signals.append(("concurrency", conc.group(0).strip()))
    refs = [s for s in siblings if s != rel and REFERENCE_STEM.search(s.stem)]
    if refs:
        signals.append(("reference-impl", refs[0].as_posix()))
    return signals


def detect_generators(root, files):
    found = {}
    for path in files:
        name = path.name
        text = None
        if name == "package.json":
            try:
                pj = json.loads(read(path))
            except ValueError:
                continue
            deps = {**(pj.get("dependencies") or {}), **(pj.get("devDependencies") or {})}
            for dep in deps:
                if dep in GENERATOR_DEPS:
                    found.setdefault(GENERATOR_DEPS[dep], set()).add(path.parent.relative_to(root).as_posix())
            continue
        if name in ("pyproject.toml", "Cargo.toml", "go.mod") or re.match(r"requirements.*\.txt$", name):
            text = read(path)
        if text is None:
            continue
        for dep, label in GENERATOR_DEPS.items():
            if re.search(r"(?m)(^|[\s\"'])" + re.escape(dep) + r"\b", text):
                found.setdefault(label, set()).add(path.parent.relative_to(root).as_posix())
    return {k: sorted(v) for k, v in sorted(found.items())}


def git_lines(root, *args):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return [line for line in r.stdout.splitlines() if line] if r.returncode == 0 else []


def changed_files(root, base):
    if not base:
        head = git_lines(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
        base = head[0] if head else "main"
    merge = git_lines(root, "merge-base", base, "HEAD")
    names = set()
    if merge:
        names.update(git_lines(root, "diff", "--name-only", merge[0], "HEAD"))
    names.update(git_lines(root, "diff", "--name-only", "HEAD"))
    names.update(git_lines(root, "ls-files", "--others", "--exclude-standard"))
    return {Path(n) for n in names}


def audit(root, changed=None, min_lines=30):
    files = list(walk(root))
    rels = [f.relative_to(root) for f in files]
    sources, tests, formal = set(), {}, []
    for path, rel in zip(files, rels):
        if rel.suffix in FORMAL_EXT:
            formal.append({"path": rel.as_posix(), "kind": FORMAL_EXT[rel.suffix], "text": read(path)})
            continue
        if rel.suffix == ".v":
            text = read(path)
            if COQ.search(text):
                formal.append({"path": rel.as_posix(), "kind": "Coq", "text": text})
            continue
        if rel.suffix not in SOURCE or SKIP_NAME.search(rel.name):
            continue
        if is_test(rel):
            tests[rel] = read(path)
        else:
            sources.add(rel)
            if rel.suffix == ".rs":
                text = read(path)
                if RUST_PROOF.search(text):
                    formal.append({"path": rel.as_posix(), "kind": "Rust proof", "text": text})

    by_stem = {}
    for src in sources:
        by_stem.setdefault((src.stem, src.suffix), []).append(src)
    by_dir = {}
    for src in sources:
        by_dir.setdefault(src.parent, []).append(src)

    reach = {src: {} for src in sources}
    counts = {k: 0 for k in KINDS}
    unmapped = []
    for test, text in sorted(tests.items()):
        kinds = detect_kinds(text)
        for k in kinds:
            counts[k] += 1
        hits = map_test(test, text, sources, by_stem)
        if not hits:
            unmapped.append(test.as_posix())
        for src in hits:
            for k in kinds:
                reach[src].setdefault(k, []).append(test.as_posix())

    modules = []
    for src in sorted(sources):
        text = read(root / src)
        if src.suffix == ".rs" and RUST_INLINE.search(text):
            inline = text[RUST_INLINE.search(text).start():]
            for k in detect_kinds(inline):
                reach[src].setdefault(k, []).append(src.as_posix())
        signals = detect_signals(src, text, collect_names(text, src.suffix), by_dir.get(src.parent, []))
        present = set(reach[src])
        gaps = []
        for name, _ in signals:
            want = SUGGEST[name]
            if want == "formal-design":
                stem = src.stem.lower()
                covered = any(stem in f["text"].lower() for f in formal)
                if not covered and want not in gaps:
                    gaps.append(want)
            elif not (present & SATISFIED_BY[want]) and want not in gaps:
                gaps.append(want)
        if changed is not None:
            touched = src in changed or any(Path(t) in changed for ts in reach[src].values() for t in ts)
            if not touched:
                continue
        lines = sum(1 for line in text.splitlines() if line.strip())
        if not present and not signals and lines < min_lines:
            continue
        status = "gap" if gaps else ("ok" if present else "untested")
        modules.append({"path": src.as_posix(), "status": status, "lines": lines,
                        "tests": {k: sorted(set(v)) for k, v in sorted(reach[src].items())},
                        "signals": [{"signal": s, "evidence": e} for s, e in signals], "gaps": gaps})
    order = {"gap": 0, "untested": 1, "ok": 2}
    modules.sort(key=lambda m: (order[m["status"]], m["path"]))
    return {"root": str(root), "test_files": len(tests), "kinds": counts,
            "formal": [{"path": f["path"], "kind": f["kind"]} for f in formal],
            "generators": detect_generators(root, files), "unmapped_tests": unmapped, "modules": modules}


def print_text(report):
    kinds = ", ".join(f"{k} {v}" for k, v in report["kinds"].items())
    print(f"tests: {report['test_files']} files; {kinds}")
    formal = ", ".join(f"{f['path']} ({f['kind']})" for f in report["formal"]) or "none"
    print(f"formal: {formal}")
    gens = "; ".join(f"{k} in {', '.join(v)}" for k, v in report["generators"].items()) or "none"
    print(f"generators: {gens}")
    if report["unmapped_tests"]:
        print(f"unmapped tests: {', '.join(report['unmapped_tests'])}")
    print()
    for m in report["modules"]:
        tests = ",".join(m["tests"]) or "none"
        signals = ", ".join(f"{s['signal']}({s['evidence']})" for s in m["signals"]) or "none"
        line = f"{m['status']:<9}{m['path']}  tests: {tests}  signals: {signals}"
        if m["gaps"]:
            line += f"  missing: {', '.join(m['gaps'])}"
        print(line)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--changed", nargs="?", const="", default=None)
    ap.add_argument("--min-lines", type=int, default=30)
    args = ap.parse_args()
    root = Path(args.root).resolve()
    changed = changed_files(root, args.changed) if args.changed is not None else None
    report = audit(root, changed, args.min_lines)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_text(report)


if __name__ == "__main__":
    main()
