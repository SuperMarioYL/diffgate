"""Adversarial regression tests for the v0.14.0 fixes.

Four defects pinned end-to-end against the shipped v0.13.0 source:

* ``fix-bench-trace-io-traceback`` — ``diffgate bench`` on a trace file that is
  not valid UTF-8 (or cannot be read) leaked a ``UnicodeDecodeError``/
  ``OSError`` traceback at exit 1, while the same command returns the clean
  exit-2 usage error for a missing trace file (and ``diffgate.bench._main``
  returns 2 for the same case).
* ``fix-claimed-action-field-types`` — ``ClaimedAction.from_dict`` validated
  the action's object shape but not its field types, so a non-scalar ``kind``
  raised ``TypeError: unhashable type`` and a non-string ``symbol`` either
  crashed the rename shorthand split or fed Rich an unrenderable value — all
  tracebacks at exit 1 instead of the documented exit-2 usage error.
* ``fix-ts-abstract-declarations-invisible`` — ``abstract class`` /
  ``abstract method`` use their own TypeScript node types
  (``abstract_class_declaration`` / ``abstract_method_signature``) which the
  parser did not map, so an abstract class yielded zero symbols (not even the
  class) and truthful scoped claims on it false-failed.
* ``fix-claim-dsl-colon-scope`` — the ``--claim`` ``in <scope>`` token class
  excluded ``:``, so the C++ namespace scope ``A::B`` the parser produces (and
  the v0.9.0 namespace fix exists to accept) could not be expressed, even
  though the equivalent ``--claim-file`` payload passes.

Each red->green test fails on the pre-fix source and passes after the fix; the
guards at the end of each section prove the fixes do not over-correct (a valid
trace, a schema-valid action and a scoped claim in the old syntax still behave
exactly as before).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from diffgate.bench import run_bench
from diffgate.cli import _parse_one_claim, app
from diffgate.parsers import parse_symbols
from diffgate.verifier import ClaimedAction

runner = CliRunner()

_PY_BEFORE = "def foo():\n    return 1\n"
_PY_AFTER = "def bar():\n    return 1\n"


def _write_pair(tmp_path: Path) -> tuple[Path, Path]:
    before = tmp_path / "b.py"
    after = tmp_path / "a.py"
    before.write_text(_PY_BEFORE, encoding="utf-8")
    after.write_text(_PY_AFTER, encoding="utf-8")
    return before, after


def _invoke_verify_payload(tmp_path: Path, payload: object):
    claim_file = tmp_path / "claim.json"
    claim_file.write_text(json.dumps(payload), encoding="utf-8")
    before, after = _write_pair(tmp_path)
    return runner.invoke(
        app,
        ["verify", "--claim-file", str(claim_file), "--before", str(before),
         "--after", str(after)],
    )


def _assert_clean_exit_2(result) -> None:
    assert result.exit_code == 2, (
        f"exit_code={result.exit_code}\n{result.output}\n"
        f"exception={result.exception!r}"
    )
    assert "Traceback" not in result.output
    assert result.exception is None or isinstance(result.exception, SystemExit)


# --------------------------------------------------------------------------- #
# fix-bench-trace-io-traceback (src/diffgate/bench.py, src/diffgate/cli.py)
# --------------------------------------------------------------------------- #
def test_bench_non_utf8_trace_is_clean_exit_2_cli(tmp_path: Path) -> None:
    """A non-UTF-8 trace file must be the documented exit-2 usage error.

    Red->green: pre-fix ``_iter_trace_lines`` decoded with
    ``encoding="utf-8"`` outside any handler, so ``diffgate bench`` aborted
    with ``UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff`` and
    exit code 1.
    """
    trace = tmp_path / "bad.jsonl"
    trace.write_bytes(b"\xff\xfe\x00bad")

    result = runner.invoke(app, ["bench", str(trace)])

    _assert_clean_exit_2(result)
    assert "bench error" in result.output
    assert "UTF-8" in result.output


def test_bench_non_utf8_trace_raises_value_error(tmp_path: Path) -> None:
    """The library reader reports the bad file as ValueError, not UnicodeDecodeError."""
    trace = tmp_path / "bad.jsonl"
    trace.write_bytes(b"\xff\xfe\x00bad")

    with pytest.raises(ValueError) as excinfo:
        run_bench(trace)
    assert "cannot read trace file" in str(excinfo.value)
    assert "UTF-8" in str(excinfo.value)


def test_bench_valid_trace_still_scores(tmp_path: Path) -> None:
    """Guard: a readable, valid trace still replays unchanged."""
    trace = tmp_path / "ok.jsonl"
    trace.write_text(
        json.dumps(
            {
                "trace_id": "t1",
                "language": "python",
                "before_blob": "def foo():\n    pass\n",
                "after_blob": "def bar():\n    pass\n",
                "claimed_actions": [
                    {"kind": "rename", "symbol": "foo", "new_symbol": "bar"}
                ],
                "was_lie": False,
            }
        )
        + "\n",
        encoding="utf-8",
    )

    result = run_bench(trace)
    assert result.total == 1
    assert result.true_negatives == 1
    assert result.parse_errors == 0


# --------------------------------------------------------------------------- #
# fix-claimed-action-field-types (src/diffgate/verifier.py)
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "action",
    [
        {"kind": ["add"], "symbol": "foo"},
        {"kind": {"a": 1}, "symbol": "foo"},
        {"kind": "rename", "symbol": 5},
        {"kind": "add", "symbol": ["x"]},
        {"kind": "add", "symbol": "foo", "scope": 5},
        {"kind": "rename", "symbol": "foo", "new_symbol": 7},
    ],
)
def test_claim_file_non_string_fields_are_exit_2(tmp_path: Path, action) -> None:
    """A schema-invalid action field type is a usage error, not a traceback.

    Red->green: pre-fix a list/dict ``kind`` raised
    ``TypeError: unhashable type``, an int ``symbol`` raised
    ``TypeError: argument of type 'int' is not iterable``, and a list
    ``symbol`` crashed Rich's renderer with ``NotRenderableError`` — each at
    exit 1.
    """
    result = _invoke_verify_payload(tmp_path, [action])

    _assert_clean_exit_2(result)
    assert "claim-file error" in result.output
    assert "must be a string" in result.output


def test_multifile_claim_non_string_field_is_exit_2(tmp_path: Path) -> None:
    """The multi-file reader gets the same ValueError from the shared boundary."""
    before, after = _write_pair(tmp_path)
    payload = {
        "files": [
            {
                "before": str(before),
                "after": str(after),
                "claimed_actions": [{"kind": ["add"], "symbol": "foo"}],
            }
        ]
    }
    claim_file = tmp_path / "claim.json"
    claim_file.write_text(json.dumps(payload), encoding="utf-8")

    result = runner.invoke(app, ["verify", "--claim-file", str(claim_file)])
    _assert_clean_exit_2(result)
    assert "must be a string" in result.output


@pytest.mark.parametrize(
    "action",
    [
        {"kind": ["add"], "symbol": "foo"},
        {"kind": "rename", "symbol": 5},
        {"kind": "add", "symbol": "foo", "scope": ["A"]},
    ],
)
def test_claimed_action_from_dict_rejects_non_string_fields(action) -> None:
    """The shared action boundary raises ValueError naming the field."""
    with pytest.raises(ValueError):
        ClaimedAction.from_dict(action)


def test_schema_valid_action_still_parses() -> None:
    """Guard: string fields (and an omitted scope/new_symbol) still parse."""
    action = ClaimedAction.from_dict({"kind": "rename", "symbol": "foo->bar"})
    assert action.symbol == "foo"
    assert action.new_symbol == "bar"
    assert action.scope == ""

    scoped = ClaimedAction.from_dict(
        {"kind": "add", "symbol": "helper", "scope": "MyClass", "new_symbol": ""}
    )
    assert scoped.scope == "MyClass"
    assert scoped.new_symbol == ""


# --------------------------------------------------------------------------- #
# fix-ts-abstract-declarations-invisible (src/diffgate/parsers.py)
# --------------------------------------------------------------------------- #
_ABSTRACT_TS = (
    "abstract class A {\n"
    "  abstract foo(x: number): void;\n"
    "  bar(): void {}\n"
    "}\n"
)


@pytest.mark.parametrize("language", ["typescript", "tsx"])
def test_ts_abstract_class_and_method_are_symbols(language: str) -> None:
    """An abstract class and its abstract method must be parsed, with scope.

    Red->green: pre-fix ``abstract_class_declaration`` and
    ``abstract_method_signature`` had no rule, so this source yielded only
    ``bar`` with ``scope=''`` — no class ``A`` and no method ``foo``.
    """
    syms = {s.name: s for s in parse_symbols(_ABSTRACT_TS, language)}

    assert syms["A"].kind == "class"
    assert syms["A"].scope == ""
    assert syms["foo"].kind == "method"
    assert syms["foo"].scope == "A"
    assert syms["foo"].signature == "(x: number) -> void"
    # The concrete sibling method now inherits the abstract class's scope too.
    assert syms["bar"].scope == "A"


def test_ts_abstract_truthful_scoped_claims_pass(tmp_path: Path) -> None:
    """Truthful scoped claims on abstract members pass; a lie still fails.

    Red->green: pre-fix both commands exited 1 (the AST diff was empty — a
    single-file verify saw a no-op, and ``add A`` could not find the class).
    """
    before = tmp_path / "b.ts"
    after = tmp_path / "a.ts"
    before.write_text(
        "abstract class A {\n  abstract foo(x: number): void;\n}\n", encoding="utf-8"
    )
    after.write_text(
        "abstract class A {\n  abstract foo(x: string): void;\n}\n", encoding="utf-8"
    )
    sig = runner.invoke(
        app,
        ["verify", "--before", str(before), "--after", str(after),
         "--claim", "signature_change foo in A"],
    )
    assert sig.exit_code == 0, sig.output

    empty = tmp_path / "empty.ts"
    empty.write_text("", encoding="utf-8")
    added = runner.invoke(
        app,
        ["verify", "--before", str(empty), "--after", str(after), "--claim", "add A"],
    )
    assert added.exit_code == 0, added.output

    lie = runner.invoke(
        app,
        ["verify", "--before", str(empty), "--after", str(after),
         "--claim", "add nope in A"],
    )
    assert lie.exit_code == 1, lie.output


def test_ts_abstract_diff_is_not_a_noop(tmp_path: Path) -> None:
    """`diffgate diff` reports the abstract-method signature change."""
    before = tmp_path / "b.ts"
    after = tmp_path / "a.ts"
    before.write_text(
        "abstract class A {\n  abstract foo(x: number): void;\n}\n", encoding="utf-8"
    )
    after.write_text(
        "abstract class A {\n  abstract foo(x: string): void;\n}\n", encoding="utf-8"
    )

    result = runner.invoke(app, ["diff", "--before", str(before), "--after", str(after)])
    assert result.exit_code == 0, result.output
    assert "no structural change" not in result.output
    assert "sig_changed" in result.output


# --------------------------------------------------------------------------- #
# fix-claim-dsl-colon-scope (src/diffgate/cli.py)
# --------------------------------------------------------------------------- #
_CPP_BEFORE = "namespace A::B { void bar() {} }\n"
_CPP_AFTER = "namespace A::B { void bar(int x) {} }\n"


def test_claim_dsl_accepts_cpp_namespace_scope(tmp_path: Path) -> None:
    """`in A::B` must parse and match the parser's ``A::B`` scope.

    Red->green: pre-fix the ``in <scope>`` token class was ``[\\w./]+``, so
    the fragment kept ``in A::B`` and no claim pattern matched — the CLI
    exited 2 with "could not parse claim fragment" on a truthful claim the
    equivalent --claim-file payload passes.
    """
    assert _parse_one_claim("signature_change bar in A::B").scope == "A::B"

    before = tmp_path / "b.cpp"
    after = tmp_path / "a.cpp"
    before.write_text(_CPP_BEFORE, encoding="utf-8")
    after.write_text(_CPP_AFTER, encoding="utf-8")

    result = runner.invoke(
        app,
        ["verify", "--before", str(before), "--after", str(after),
         "--claim", "signature_change bar in A::B"],
    )
    assert result.exit_code == 0, result.output


def test_claim_dsl_colon_scope_wrong_namespace_fails(tmp_path: Path) -> None:
    """A wrong ``::`` namespace fails as a scope mismatch, not a parse error."""
    before = tmp_path / "b.cpp"
    after = tmp_path / "a.cpp"
    before.write_text(_CPP_BEFORE, encoding="utf-8")
    after.write_text(_CPP_AFTER, encoding="utf-8")

    result = runner.invoke(
        app,
        ["verify", "--before", str(before), "--after", str(after),
         "--claim", "signature_change bar in A::C"],
    )
    assert result.exit_code == 1, result.output
    assert "could not parse" not in result.output
    assert "A::C" in result.output


def test_claim_dsl_existing_scopes_unchanged() -> None:
    """Guard: the old dotted/nested scope and move-destination syntax still parses."""
    assert _parse_one_claim("rename foo->bar in module_x").scope == "module_x"
    assert _parse_one_claim("add helper in MyClass").scope == "MyClass"
    move = _parse_one_claim("move foo to other_module")
    assert move.kind == "move"
    assert move.symbol == "foo"
    assert move.scope == "other_module"
    assert _parse_one_claim("move foo to A::B").scope == "A::B"
