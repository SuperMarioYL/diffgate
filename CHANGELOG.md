# Changelog

All notable changes to DiffGate are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.14.0]

Four fixes: two more holes in the CLI's bad-input contract, one parser gap that
false-failed truthful TypeScript edits, and one claim-syntax hole that made a
scope the parser emits impossible to express. `diffgate bench` now reports an
unreadable or non-UTF-8 trace file as the documented exit-2 usage error instead
of a traceback at exit 1; a claim-file action whose `kind`/`symbol`/`scope`/
`new_symbol` is not a string is the same clean usage error instead of a
`TypeError` or a renderer crash; TypeScript `abstract class` / `abstract`
methods are parsed like the concrete forms they sit beside; and the `--claim`
mini-DSL accepts the C++ namespace scope `A::B` its own parser produces. No
verdicts change for well-formed input.

### Fixed
- **An unreadable or non-UTF-8 bench trace is a usage error, not a traceback.**
  `diffgate bench` opened the trace with `encoding="utf-8"` and iterated it
  outside any handler (`src/diffgate/bench.py:111-112`), so a binary or
  truncated-encoding trace aborted with a `UnicodeDecodeError` traceback at
  exit 1 — while the same command returns the clean exit-2 "File ... does not
  exist" for a missing trace and `python -m diffgate.bench` returns 2 for it.
  The reader now translates open/read `OSError`/`UnicodeDecodeError` into its
  documented `ValueError` contract, and both CLI entry points report that as
  `bench error: …` at exit 2. A valid trace scores exactly as before.
- **A claim-file action with a non-string field is a usage error, not a
  traceback.** `ClaimedAction.from_dict` (`src/diffgate/verifier.py:52-66`)
  checked that the entry was an object and that `kind` was a known member, but
  not that `kind`/`symbol`/`scope`/`new_symbol` were strings, although
  `examples/claim_file_schema.json` declares all four as strings. A list or
  object `kind` raised `TypeError: unhashable type`; an integer `symbol` hit
  `TypeError: argument of type 'int' is not iterable` in the `old->new`
  shorthand split; a list `symbol` reached Rich's table renderer and raised
  `NotRenderableError` — every one a traceback at exit 1. All four field types
  are now validated at this single action-shape boundary (the CLI, the MCP
  `verify_edit` tool and the bench all funnel through it) and produce the same
  clean exit-2 `claim-file error: …` as the other schema violations.
- **TypeScript `abstract class` / `abstract` methods are parsed.** The
  TypeScript grammar gives them their own node types —
  `abstract_class_declaration`, not `class_declaration`, and
  `abstract_method_signature`, not `method_signature` — and neither was in
  `LANGUAGE_RULES` (`src/diffgate/parsers.py:41-73`). An abstract class
  therefore yielded zero symbols: `add A` false-failed on a newly added class,
  `signature_change foo in A` false-failed on an abstract-method signature
  edit, a concrete sibling method lost its class scope, and `diffgate diff`
  called the edit a no-op. Both node types are now mapped as `class` / `method`
  in the typescript and tsx rule maps, using the same name/parameters/
  return_type/body fields the existing walk reads. This is the
  declaration/signature-split class already closed for Go interfaces, Rust
  traits, Java abstract methods, C++ header prototypes and TS
  `method_signature`.
- **The `--claim` mini-DSL can name a C++ namespace scope.** The `in <scope>`
  qualifier and the `move … to <dest>` group only accepted `[\w./]+`
  (`src/diffgate/cli.py:614`, `:115-117`), so the `A::B` scope the C++ parser
  keys a nested namespace by (the v0.9.0 namespace-scope fix) was unparseable:
  `--claim "signature_change bar in A::B"` exited 2 with "could not parse claim
  fragment" while the equivalent `--claim-file` payload with
  `"scope": "A::B"` passed. The token now includes `:`, so the two documented
  claim inputs agree.

### Changed
- Version bumped to 0.14.0 across the single source (`__init__.py`), the site's
  version keys and the changelog; no other public surface changed.

## [0.13.0]

Five fixes to the CLI's bad-input contract and to the project's own metadata.
A malformed `--claim-file` payload and a source file that isn't valid UTF-8 now
return the documented clean exit-2 usage error instead of a Python traceback at
exit 1; every packaged metadata URL points at the real repository; the changelog
documents v0.8.0 and v0.9.0 again and its link references work; and
`src/diffgate/__init__.py` is now the single version source that
`pyproject.toml` derives from. No verifier semantics, verdicts or output shapes
changed.

### Fixed
- **A claim-file payload that violates the published schema is a usage error,
  not a traceback.** Five shapes escaped the CLI's handlers and leaked a
  `TypeError` at exit code 1 — the exit code an agent loop reads as "the edit
  failed verification". `{"files": 5}` (not iterable), `{"base_dir": 5}` (not a
  `PathLike`), `{"claimed_actions": ["foo"]}` and a bare `["foo"]` (a non-object
  action entry), a non-string `before`/`after`/`language` in a `files` entry,
  and a non-list `claimed_actions` all raised out of the reader.
  `ClaimedAction.from_dict` now rejects a non-object action with a `ValueError`
  — the single action-shape boundary the CLI, the MCP `verify_edit` tool and the
  bench all funnel through — and the multi-file reader validates the whole
  payload against `examples/claim_file_schema.json` before it uses any field.
  Every one of these now produces the same clean `claim-file error: …` at exit
  2 as a missing key always did.
- **A source file that isn't valid UTF-8 is a usage error too.** `verify` and
  `diff` read `--before`/`--after` directly, so a binary or latin-1 file aborted
  the command with a `UnicodeDecodeError` traceback at exit 1. The multi-file
  path already reported the same file as a clean exit-2 claim-file error, so the
  two single-file paths were the gap; both now read through one helper that
  reports an unreadable file as a usage error. Deliberately not
  `errors="replace"`: silently decoding a mutated blob could turn a bad-input
  error into a confidently wrong verdict.
- **The packaged metadata URLs no longer point at a nonexistent org.**
  `pyproject.toml`'s `[project.urls]` (Homepage / Repository / Issues /
  Changelog) and `examples/claim_file_schema.json`'s `$id` named
  `github.com/supermario-leo/diffgate`, which returns 404, while the READMEs,
  `web/site.json` and the Pages workflow all name `SuperMarioYL/diffgate`. So
  `pip show diffgate` reported a dead Homepage. All five URLs now name the real
  repository.
- **The changelog documents v0.8.0 and v0.9.0 again, and its links work.** The
  file promises that all notable changes are documented here, but the headings
  jumped straight from `[0.10.0]` to `[0.7.0]` although both tags exist, and the
  reference block stopped at `[0.7.0]` — so the `[0.10.0]` / `[0.11.0]` /
  `[0.12.0]` headings rendered as literal bracketed text and `[Unreleased]`
  compared `v0.7.0...HEAD`, five releases stale. The two missing sections are
  restored from their shipped tag commits and every reference from 0.8.0 up is
  defined.

### Changed
- **`src/diffgate/__init__.py` is the single version source.**
  `pyproject.toml` carried a second, independent `version` string that had to be
  bumped in lockstep by hand — the drift that put the package string at 0.7.0
  while the lineage was at v0.8.0. `[project]` now declares
  `dynamic = ["version"]` with hatchling reading
  `src/diffgate/__init__.py`, so the duplicate copy is gone. A lockstep
  regression test asserts the package constant, `web/site.json`'s version keys
  and the newest changelog heading all agree.

## [0.12.0]

Two more signature-visibility over-flag fixes (Rust trait method
declarations, return types in signature text) and two output-contract fixes
that close the gaps the v0.11.0 bench bad-row fix left for malformed-JSON
rows, plus a nondeterministic diff ordering that violated the verifier's own
determinism contract.

### Fixed
- **Rust trait method declarations are now parsed.** `LANGUAGE_RULES["rust"]`
  omitted the `function_signature_item` node that holds a trait method
  declaration (`trait Repository { fn find(&self, id: u64) -> Option<User>; }`),
  so a trait yielded only the `Repository` trait symbol and zero method
  symbols — and a truthful `add find scope=Repository` /
  `signature_change find scope=Repository` false-failed. Java abstract
  methods, TS `method_signature`, C++ header prototypes, and Go interface
  methods are all parsed (the v0.11.0 changelog called Go the one uncovered
  language), so Rust traits were the last declaration/signature split left
  in the dark. A one-line rule addition now parses them; the trait's scope
  flows to each declaration through the existing `_walk` path.
- **The declared return type is now part of the signature text.**
  `_signature_text` read only the `parameters` field, so a return-type-only
  edit — `def fetch() -> Response:` changed to `-> dict:` — produced an
  identical signature and an unchanged body hash, the structural diff was a
  no-op, and a truthful `signature_change fetch` false-failed. The same
  blind spot spanned every typed language DiffGate supports (the signature
  text excluded the return type for python/typescript/go/rust/java/cpp).
  The return type is now appended to the signature (`() -> Response`,
  `(a int) -> (int, error)`), read from the per-language grammar field
  (`return_type` / `result` / `type` — the `type` field only for java/cpp,
  since go's `type_spec` exposes an unrelated `type`). Symbols without a
  return type keep their bare parameter-list text.
- **A malformed-JSON trace row no longer crashes the bench.** `iter_traces`
  raised `ValueError` for a line that is not valid JSON, and `run_bench`
  iterated it outside any per-row try, so ONE truncated or hand-edited trace
  line aborted the whole replay with a traceback (through `bench_cmd`, at
  exit code 1) — the same bad-row class the v0.11.0 non-object-row fix
  covered, left incomplete for rows that never parse. Per-line JSON parsing
  now lives inside `run_bench`'s existing per-row error handling: a
  malformed row is scored as a parse error (uncounted, cited as `line-N`)
  and the rows around it still score. The strict `iter_traces` contract for
  direct callers is unchanged.
- **`structural_diff` entry order is now deterministic across processes.**
  `_compute_diff` iterated `set(before_by_key) & set(after_by_key)`, whose
  order varies with `PYTHONHASHSEED`, so the order of `signature_changed` /
  `body_changed` / `unchanged` entries in the JSON output differed between
  runs on identical inputs — violating the verifier's own "same blobs, same
  claim, same verdict" contract. Shared keys are now iterated in
  `after_by_key` insertion order, so diff entries come out in source order.

## [0.11.0]

Two more language-coverage over-flag fixes (Go interface methods, Ruby
qualified class methods) and two error-handling fixes that close the gap the
v0.7.0 traceback fix left for malformed claim-file rows and non-object bench
rows.

### Fixed
- **Go interface method signatures are now parsed.** `LANGUAGE_RULES["go"]`
  omitted the `method_elem` node that holds a Go interface method signature
  (`type Iface interface { Method(x int) int }`), so an interface yielded only
  the `Iface` type symbol and zero method symbols — and a truthful
  `add Method scope=Iface` / `signature_change Method scope=Iface` false-failed.
  Java abstract methods, TS `method_signature`, and C++ header method
  declarations are all parsed, so Go interfaces were the one supported language
  whose declaration/signature split was uncovered. A one-line rule addition
  now parses them; the interface's scope flows to each method through the
  existing `_walk` path (no new logic).
- **Ruby `def Foo.bar` now keys by the receiver as scope.** `_walk` had no
  branch that reads a Ruby `singleton_method`'s `object` field, so a top-level
  class method `def Foo.bar` was emitted with `scope=''` while the class-block
  `def self.bar` form correctly keyed by `scope='Foo'`. A contract-following
  agent emitting `signature_change bar scope=Foo` therefore false-failed a
  truthful edit — the same over-flag class closed nine times before. `_walk`
  now reads the `object` when it is a concrete `constant` (NOT `self`) and
  promotes to method, so the two forms key identically without touching the
  class-block form.
- **A malformed single-file `--claim-file` no longer leaks a traceback.**
  `verify_cmd`'s single-file path called `_actions_from_payload` outside any
  try/except, and `ClaimedAction.from_dict` raises `KeyError` (not
  `ValueError`) when an action dict omits `kind` / `symbol`, so a malformed
  claim file leaked an unhandled traceback at exit 1 — indistinguishable from
  a failed verification to an agent gating on exit code. This is the exact
  class the v0.7.0 traceback fix targeted, left incomplete for the single-file
  path (the multi-file path already wrapped it). The call is now wrapped so a
  bad claim file exits 2 cleanly.
- **`run_bench` no longer crashes on a non-object JSONL row.** `run_bench` read
  `record.get(...)` before its try/except, so a JSONL row that is valid JSON
  but not an object (a bare list / number / string) raised `AttributeError`
  outside the `except Exception` and crashed the bench, breaking the
  "robust to bad rows" contract. The label read now lives inside the try with
  an `isinstance` guard, so a non-object row is scored as a parse error.

## [0.10.0]

Three scope-propagation correctness fixes that close the over-flag class the
v0.9.0 namespace fix left incomplete for *nested* namespaces and Rust `mod`,
plus a truthful-reason fix for a scoped-delete sub-case.

### Fixed
- **Nested C++/TS namespaces now propagate their full scope path.** The v0.9.0
  namespace-scope fix only handled a single-segment name. A nested C++
  `namespace A::B { void bar() {} }` keyed `bar` by `scope="B"` (it kept only
  the last `::` segment) and nested blocks `namespace A { namespace B {} }`
  keyed by `scope="A.B"` (it chained with `.`), while the out-of-line
  `void A::B::bar() {}` keyed by `scope="A::B"` — so the three forms of the
  identical symbol diverged and a scoped claim on the (ubiquitous) nested form
  false-failed a *truthful* edit. `_walk` now propagates the full namespace
  path and chains nested C++ blocks with `::` so both block forms key by
  `A::B`, identically to the out-of-line qualifier. TS/TSX had a second shape:
  `namespace A.B { ... }` was skipped *entirely* (its name is a
  `nested_identifier`, not an `identifier`); the walk now accepts it and
  propagates the full dotted path so `namespace A.B` and nested blocks both
  key by `A.B`.
- **Rust `mod` blocks now propagate their name as scope.** `_walk` propagated
  scope for Rust `impl_item`, C++/TS namespaces, and Go receivers, but had no
  branch for Rust `mod_item`. A free `fn bar()` inside `mod foo { ... }` was
  emitted with `scope=''`, so a contract-following agent emitting
  `signature_change bar scope=foo` false-failed a truthful edit. The walk now
  reads the `mod`'s name and propagates it as `next_scope`, mirroring the
  `impl_item` branch — Rust `mod` is the language's primary namespace construct.
- **Scoped delete no longer lies "not present" when the symbol is alive
  elsewhere.** A scoped `delete foo scope=MyClass` where `foo` was NOT deleted
  and still alive in the after-blob at a *different* scope fell through every
  scope-mismatch branch in `_check_delete` to the false "was not present in
  either blob (no-op)" message. The verdict still FAILed correctly, but the
  reason lied about *why*. `_check_delete` now mirrors the scope-mismatch
  branch in `_check_add` / `_check_rename`: when the claim names a scope and
  the symbol is still present only at a different scope, the reason becomes
  "'foo' is still present, but not in scope '<claimed>'". Ordered after the
  "deleted from wrong scope" branch so a symbol that WAS deleted (elsewhere)
  keeps its "was deleted, but not in scope" reason.

## [0.9.0]

### Added
- **C++ method declarations are parsed.** A header prototype — a free-standing
  `void bar();` or one inside `struct Foo { void bar(); };` — yielded no symbol
  at all, so a truthful `signature_change bar scope=Foo` / `add bar`
  false-failed on the dominant C++ header edit surface. A
  `declaration`/`field_declaration` whose declarator chain holds a
  `function_declarator` now emits a function/method symbol with an empty body
  hash; a data declaration (`int x;`, `int y = 5;`) stays invisible.

### Fixed
- **C++ and TS namespaces propagate their name as scope.** A free function
  inside `namespace Foo { ... }` (and TS/TSX `namespace` / `module`) was emitted
  with `scope=''`, while the same symbol written out-of-line as
  `void Foo::bar() {}` keyed by `scope='Foo'` — so a contract-following agent
  emitting `signature_change bar scope=Foo` false-failed a truthful edit.
- **The in-package version string can no longer drift from the release.** The
  package constant had been stuck at 0.7.0 while the GitHub lineage had already
  advanced to v0.8.0, so `diffgate --version` and `pip install` reported a stale
  release. A guard pins the shipped string in `src/diffgate/__init__.py` and
  `pyproject.toml`.

## [0.8.0]

### Added
- **TS/TSX and C++ enum declarations are parsed as class symbols.** A TS
  `enum Color { Red, Green }` (and `const enum`), or a C++ `enum Color { Red }`
  / `enum class Color` / `enum struct`, yielded zero symbols, so a truthful
  `add Color` / `rename Color→Hue` false-failed — the no-op net even called the
  rename a no-op. The enum name comes from the grammar's `name` field and the
  enumerator body is hashed through the standard `body` field, so the rule-map
  entry is the whole fix.

## [0.7.0]

Two correctness fixes that make the gate's failure reasons truthful and its exit
codes unambiguous: a scoped delete/rename claim that pins the wrong scope no
longer lies that the symbol "was not present", and an invalid `--lang` no longer
leaks a Python traceback at exit 1.

### Fixed
- **Scoped delete/rename no longer report a misleading "no-op" when the wrong
  scope is pinned.** A scoped `delete foo scope=B` or `rename foo→bar scope=C`
  that pins the *wrong* scope used to fall through to a factually-wrong
  "was not present in either blob (no-op)" / "neither name appears in the
  structural diff (no-op edit)" message — the symbol IS present, just in a
  different scope than the claim named. The verdict still FAILed (so the gate
  was honest), but the reason text lied about *why*, which misleads an agent
  retry-loop or a human reviewer into "fixing" a no-op that isn't one.
  `_check_delete` and `_check_rename` now mirror the scope-mismatch branch
  already in `_check_add` / `_check_signature_change`: when the claim names a
  scope and the symbol (or rename target) is present in a *different* scope, the
  reason becomes "was deleted / happened, but not in scope '<claimed>'" — the
  same accurate shape `'helper' was added, but not in scope 'MyClass'` already
  uses. The `_check_rename` branch uses boolean `or` (one `any` per diff half,
  the old name against `diff.deleted` and `action.new_symbol` against
  `diff.added`) and is gated on `not old_deleted` / `not new_added` so a rename
  that did land one half in the claimed scope keeps its precise "target not
  found" / "original still present" reason; `_check_delete`'s branch is ordered
  after the "still present in claimed scope" check so a symbol still alive in
  the claimed scope keeps its "is still present" reason.
- **`diffgate verify --lang <invalid>` exits 2, not a traceback at exit 1.** An
  explicit non-`auto` `--lang` value used to be returned by `_detect_language`
  UNCHECKED, so a typo like `--lang python2` propagated an
  `UnsupportedLanguageError` (a `ValueError` subclass) as an unhandled traceback
  and exited 1 — indistinguishable from a failed verification to an agent or CI
  hook gating on exit code. `_detect_language` now validates the explicit
  `--lang` against `parsers.SUPPORTED_LANGUAGES` and raises `typer.BadParameter`
  for a clean exit-2 usage error before `verify` is ever called, mirroring the
  existing BadParameter path for the language-inference failure. As
  belt-and-suspenders the single-file `verify(...)` call site is wrapped to
  catch any `ValueError` → exit 2, and the `_run_multi_file` `except` was
  extended from `(OSError, typer.BadParameter)` to also catch the `ValueError`
  subclass (so a bad per-entry language in a multi-file claim file is a clean
  exit-2 too).

## [0.6.0]

Two more correctness fixes that close the last known over-flag holes in the
multi-language verifier core (Rust `impl` methods and TS/JS class arrow-function
properties), plus a new `diffgate diff` subcommand that exposes the structural AST
diff as a first-class output — not just a gate verdict.

### Added
- **`diffgate diff` subcommand + public `compute_diff`.** The structural diff
  (`StructuralDiff`: added / deleted / signature_changed / body_changed) was
  previously only reachable as a field inside a `verify` Verdict. The private
  `_compute_diff` is now exposed as a public `compute_diff(before_blob, after_blob,
  language)` in `verifier.py`, and a new `diffgate diff --before X --after Y --lang`
  CLI subcommand renders the diff's symbol names / scopes / signatures in a `rich`
  table (`--json` for a machine-readable `StructuralDiff.to_dict()` payload). An
  agent or CI step can now inspect the real diff to self-correct a failed claim or
  draft a truthful `claimed_actions` payload before staking one — the diff half of
  the "Core data primitive", with zero new verification logic.

### Fixed
- **Rust `impl`-block methods carry their implementing type as scope.** A method
  inside `impl Foo { fn bar() {} }` parsed with `kind=function` and `scope=''`
  because `_walk` never read the `impl` type, so a truthful scoped
  `add bar scope=Foo` / `signature_change bar scope=Foo` returned `passed=False`
  (the MCP docstring tells agents `scope` is the containing type). The impl type is
  now read from the `impl_item` `type` field (unwrapping `impl Foo<T>` and
  `impl Trait for Baz`) and propagated as the child scope so methods key by
  `scope=Foo` and promote to `kind=method` — the same fix already shipped for C++
  out-of-line methods and Go receiver methods. Rust was the last multi-language
  verifier hole.
- **TS/JS class arrow-function properties are visible.** `class Handler { handle =
  (req) => {} }` — the canonical bound-callback pattern in Angular/NestJS
  controllers, Three.js scene classes, and React class components — was never emitted
  as a Symbol because `LANGUAGE_RULES` mapped `variable_declarator` (the module-level
  `const handler = () => {}` form fixed in v0.3.0) but not `public_field_definition`
  (ts/tsx) / `field_definition` (js). A truthful `add handle scope=Handler` therefore
  returned `passed=False`. The two field node types are now mapped and the `_walk`
  value-node guard generalized so only arrow/function values emit a symbol (a data
  field like `count = 0` stays invisible).

## [0.5.0]

Two correctness fixes that close the last known silent-lie / over-flag holes in
the multi-language verifier core: overloaded same-name methods no longer
fabricate a diff on a pure reorder (a silent-lie false-negative), and Go methods
now carry their receiver type as scope so truthful scoped claims aren't
over-flagged.

### Fixed
- **Overloaded methods no longer fabricate a signature/body change on reorder.**
  Symbols were keyed by `(scope, name, kind)` only — signature was not in the key —
  so overloaded same-name methods (C++ `int f(int)` + `double f(double)`, Java
  `int f(int)` + `String f(String)`) folded into one list and were paired
  *positionally*. Reordering the overloads (or deleting one) re-aligned the lists and
  mis-paired `f(int)` against `f(double)`, fabricating `signature_changed` /
  `body_changed` entries — which defeated the no-op safety net and let a **lying**
  `signature_change f` claim pass (`passed=True`) in both C++ and Java. Overloads are
  now paired by **content** (signature, then body hash) before any positional
  fallback, so a pure reorder is a true no-op, a real signature edit still surfaces,
  and the single-overload / non-overloaded paths are unchanged.
- **Go methods carry their receiver type as scope.** `func (s *Server) Handle() {}`
  parsed to a method with `scope=''` because `_walk` never read the receiver type, so
  a truthful scoped `add Handle scope=Server` / `signature_change Handle scope=Server`
  returned `passed=False` (the MCP docstring tells agents `scope` is the containing
  type, so agents emit such claims). The receiver type is now read from the method's
  first parameter list (unwrapping pointer and generic receivers), completing the same
  over-flag fix already shipped for TS arrows, C++ out-of-line methods, and Java
  records — and a free `func Handle` and a method `Handle` no longer collide at the
  module scope.

## [0.4.0]

Four correctness fixes to the v0.3.0 language coverage (truthful edits were being
false-positived in C++ and Java), the docs brought in sync with the shipped
9-language set, and the catch-rate badge wired from a committed bench trace.

### Fixed
- **C++ out-of-line methods no longer false-positive truthful edits.** Out-of-line
  definitions like `void Foo::bar(int x) {}` were parsed with the qualified name
  `Foo::bar`, so a truthful `rename bar→baz` / `delete bar` never matched and the
  verdict failed — the dominant C++ header/impl layout. `_cpp_declarator_name` now
  returns the unqualified final segment (`bar`) and carries `Foo` as scope.
- **Java records are now visible.** `LANGUAGE_RULES["java"]` omitted
  `record_declaration`, so `public record Point(...) {}` (Java 16+, ubiquitous in
  Java 17 LTS / Spring Boot 3) yielded zero symbols and a truthful `add Point` /
  `rename Point→Pt` returned `passed=False`. Records are now mapped like classes.
- **`.h` / `.hxx` headers auto-detect as C++.** `EXT_TO_LANG` mapped
  `.cpp/.cc/.cxx/.hpp/.hh` but not the most common header extension `.h`, so the
  default `--lang auto` errored out on `widget.h` and exited before the verifier ran.
  Both `.h` and `.hxx` now resolve to `cpp`.
- **Docs match the shipped languages.** The `verify_edit` MCP tool docstring and the
  README architecture / feature / languages sections still advertised only
  Python / TypeScript / Go / Rust; they now list the full
  `python | typescript | tsx | javascript | go | rust | java | cpp | ruby` set, so
  an agent reading the tool contract isn't told java/cpp/ruby are unsupported when
  they work at runtime.

### Added
- **Catch-rate badge wired from a committed trace.** The README badge (en + zh-CN)
  now reads from `bench/catch_rate.json`, regenerated from
  `diffgate bench bench/silent_lie_trace.jsonl`. CI verifies the badge matches a
  fresh bench run so it can't silently drift.

## [0.3.0]

CLI/MCP parity, multi-file edits, three more languages, and three silent-lie
fixes that tightened the exact catch-rate the README badge quotes.

### Added
- **Structured `--claim-file` mode.** `diffgate verify --claim-file claims.json`
  (or `--claim-file -` for stdin) feeds structured `claimed_actions` straight
  into the verifier, giving the CLI the same payload shape the MCP
  `verify_edit` tool already accepted — full CLI/MCP parity for agents that
  emit JSON claims. See `examples/claim_file_schema.json` for the payload shape.
- **Multi-file verify.** A claim file may carry its own per-action before/after
  paths, so a single `diffgate verify --claim-file` run can gate an edit that
  spans several files and aggregate every mismatch into one verdict.
- **Three new languages.** `LANGUAGE_RULES` now covers **Java, C++, and Ruby**
  in addition to Python, TS/TSX/JS, Go, and Rust — all via grammars already
  shipped in `tree-sitter-language-pack`, no new dependency.

### Fixed
- **Bench no longer drops error rows from the denominator.** `run_bench` used to
  `continue` past any row that raised before bumping `result.total`, so a
  `was_lie=true` row that crashed silently vanished from the headline catch-rate.
  Error rows are now counted and attributed to their label instead of dropped.
- **`move` of a duplicate-named symbol is no longer a false pass.** Deleting one
  of two same-named symbols (module-level `foo` vs `A.foo`) made the scope-sets
  differ, which previously read as a passing "move". A move now requires the
  symbol to genuinely leave one scope **and** land in a new one.
- **TS/JS assigned functions are visible.** `export const handler = (req) => {…}`
  and `const foo = function(){}` are now emitted as symbols (arrow / function
  expression assignments), so truthful edits to the dominant TS/JS idiom are no
  longer over-flagged.

## [0.2.0]

First real feature iteration: claims can now pin a containing **scope**, and
the CLI surface that the README has always advertised is finally wired up.

### Added
- **Scope-aware claim matching.** Every claim kind (`add`, `delete`, `rename`,
  `signature_change`, `move`) now honours the `scope` field. Claiming
  `add MyClass.helper` only passes when the method really lands inside
  `MyClass` — adding a free-standing `helper()` no longer satisfies it. An
  empty `scope` stays a wildcard, so existing name-only claims behave exactly
  as before. New mismatch reasons call out scope mismatches explicitly
  (e.g. `'helper' was added, but not in scope 'MyClass'`).
- `diffgate mcp-server --stdio` and `diffgate bench <traces.jsonl>` are now
  real CLI subcommands. They were documented in the README and the `mcp.json`
  snippet but were previously only reachable via `python -m diffgate.…`;
  copying the documented config now works as written.
- Eight new fixtures plus focused unit tests covering scope lies, scope
  truths, and the unscoped wildcard path.

### Fixed
- **Silent-lie false negatives from scope confusion.** Before this release the
  verifier matched claimed symbols by *name only*, so an agent that claimed it
  edited a method on a class but actually touched a same-named module-level
  function (or vice versa) slipped through as a pass. The structural gate now
  distinguishes the two.

## [0.1.0]

First public release covering the m1 milestone:

- `diffgate verify --before X --after Y --claim ...` CLI that exits 0 on a
  structural match and 1 on mismatch, with a `rich`-rendered diff table.
- Tree-sitter parsers for Python and TypeScript.
- Claim kinds: `rename`, `add`, `delete`.
- ≥20 hand-crafted silent-lie fixtures in `tests/fixtures/silent_lie_cases.json`.

[Unreleased]: https://github.com/SuperMarioYL/diffgate/compare/v0.14.0...HEAD
[0.14.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/SuperMarioYL/diffgate/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/SuperMarioYL/diffgate/releases/tag/v0.1.0
