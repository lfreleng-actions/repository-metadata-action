# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 The Linux Foundation

"""
Replay the fuzz harness seeds and prove each oracle rejects a wrong result.

These tests run without Atheris installed.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from fuzz import fuzz_summaries, fuzz_validators
from fuzz._harness import OracleError, emit_strict_utf8, names_input_file, with_seed_dir
from fuzz.fuzz_validators import REJECTED

REPO_ROOT = Path(__file__).resolve().parents[1]
HARNESSES = {"fuzz/fuzz_summaries.py", "fuzz/fuzz_validators.py"}


class TestSeedReplay:
    """Every seed holds against the code as it stands."""

    @pytest.mark.parametrize("seed", fuzz_validators.SEEDS)
    def test_validator_seed(self, seed):
        """Replay one validator seed."""
        fuzz_validators.check(seed)

    @pytest.mark.parametrize("seed", fuzz_summaries.SEEDS)
    def test_summary_seed(self, seed):
        """Replay one summary seed."""
        fuzz_summaries.check(seed)

    def test_harnesses_import_without_atheris(self):
        """Importing a harness does not load Atheris."""
        assert "atheris" not in sys.modules


class TestHarnessContract:
    """The command-line seed handling and the discovery rule."""

    def test_named_file_is_replayed_alone(self, tmp_path):
        """A command line naming an existing file gets no seed directory."""
        crash = tmp_path / "crash"
        crash.write_bytes(b"x")
        assert names_input_file(["harness", "-runs=1", str(crash)])

    def test_directories_and_options_need_seeds(self, tmp_path):
        """Directories and options alone do not count as a file."""
        assert not names_input_file(["harness", "-runs=0", str(tmp_path)])

    def test_seeds_appended_after_given_directories(self, tmp_path):
        """Seeds are written in order and their directory goes last."""
        seed_dir = tmp_path / "seeds"
        seed_dir.mkdir()
        argv = with_seed_dir(["harness", "corpus"], [b"a", b"bc"], seed_dir)
        assert argv == ["harness", "corpus", str(seed_dir)]
        written = sorted(seed_dir.iterdir())
        assert [path.read_bytes() for path in written] == [b"a", b"bc"]

    @pytest.mark.skipif(shutil.which("git") is None, reason="git is not available")
    def test_discovery_text_only_in_harnesses(self):
        """Only the harness files carry the text the fuzzing job looks for."""
        git = shutil.which("git") or "git"
        listed = subprocess.run(
            [git, "ls-files", "-z", "--", "*.py"],
            cwd=REPO_ROOT,
            capture_output=True,
            check=False,
        )
        if listed.returncode != 0:
            pytest.skip("not a git checkout")
        needle = "import " + "atheris"
        found = {
            name
            for name in listed.stdout.decode().split("\0")
            if name and needle in (REPO_ROOT / name).read_text(encoding="utf-8")
        }
        assert found == HARNESSES


def _rejects(oracle, *args):
    with pytest.raises(OracleError):
        oracle(*args)


class TestValidatorOraclesFail:
    """Each validator oracle rejects a deliberately wrong verdict."""

    def test_sha(self):
        """Trailing newline, short value, changed value and a wrong refusal."""
        _rejects(fuzz_validators.oracle_sha, "abcdef0\n", "abcdef0\n")
        _rejects(fuzz_validators.oracle_sha, "abc", "abc")
        _rejects(fuzz_validators.oracle_sha, "abcdef0", "ABCDEF0")
        _rejects(fuzz_validators.oracle_sha, "abcdef0", REJECTED)

    def test_repository(self):
        """Trailing newline, long owner, long name and a wrong refusal."""
        _rejects(fuzz_validators.oracle_repository, "o/r\n", "o/r\n")
        _rejects(fuzz_validators.oracle_repository, "o" * 40 + "/r", "o" * 40 + "/r")
        _rejects(fuzz_validators.oracle_repository, "o/" + "r" * 101, "o/" + "r" * 101)
        _rejects(fuzz_validators.oracle_repository, "o/r", REJECTED)

    def test_ref(self):
        """Leading dash, double slash, length and a wrong refusal."""
        _rejects(fuzz_validators.oracle_ref, "-main", "-main")
        _rejects(fuzz_validators.oracle_ref, "a//b", "a//b")
        _rejects(fuzz_validators.oracle_ref, "r" * 257, "r" * 257)
        _rejects(fuzz_validators.oracle_ref, "main", REJECTED)

    def test_actor(self):
        """Underscore, leading dash, length, newline and a wrong refusal."""
        _rejects(fuzz_validators.oracle_actor, "bob_smith", "bob_smith")
        _rejects(fuzz_validators.oracle_actor, "-bob", "-bob")
        _rejects(fuzz_validators.oracle_actor, "a" * 40, "a" * 40)
        _rejects(fuzz_validators.oracle_actor, "bob\n", "bob\n")
        _rejects(fuzz_validators.oracle_actor, "dependabot[bot]", REJECTED)

    def test_event(self):
        """Upper case, trailing newline and a refused unknown event."""
        _rejects(fuzz_validators.oracle_event, "PUSH", "PUSH")
        _rejects(fuzz_validators.oracle_event, "push\n", "push\n")
        _rejects(fuzz_validators.oracle_event, "new_event", REJECTED)

    def test_line_break_in_accepted_value(self):
        """The line-break check fires on its own, whatever the rule says."""
        with pytest.raises(OracleError, match="line break"):
            fuzz_validators._check_string_verdict(
                "x", "a\u2028", "a\u2028", meets_rule=True, must_accept=True
            )

    def test_integer(self):
        """Out of range, misparsed, wrong type, non-integer and wrong refusal."""
        oracle = fuzz_validators.oracle_integer
        _rejects(oracle, "101", None, 100, 101)
        _rejects(oracle, "-1", 0, None, -1)
        _rejects(oracle, "42", None, None, 43)
        with pytest.raises(OracleError):
            oracle("1", None, None, outcome=True)
        _rejects(oracle, "42", None, None, "42")
        _rejects(oracle, "0x10", None, None, 16)
        _rejects(oracle, "42", 0, 100, REJECTED)

    @pytest.mark.parametrize(
        ("value", "outcome"),
        [
            ("1_000", 42),
            ("1_000", REJECTED),
            (" 7 ", REJECTED),
            ("\u0663", REJECTED),
            ("\u0663", 0),
            ("", 0),
            ("1__0", 10),
            ("\x1c5", 5),
            ("- 1", -1),
        ],
    )
    def test_integer_syntax(self, value, outcome):
        """int() spellings must parse to their value; other text must be refused."""
        _rejects(fuzz_validators.oracle_integer, value, None, None, outcome)

    def test_integer_over_digit_limit(self):
        """A value over CPython's digit limit must be refused, not accepted."""
        _rejects(fuzz_validators.oracle_integer, "1" * 4301, None, None, 0)
        fuzz_validators.oracle_integer("1" * 4301, None, None, REJECTED)

    def test_parse_integer_matches_int(self):
        """The independent parser agrees with int() on its documented edge cases."""
        accepted = {"1_000": 4, " +7\u3000": 1, "\u0663\u0664": 2, "-0": 1, "007": 3}
        for value, digits in accepted.items():
            assert fuzz_validators.parse_integer(value) == (int(value), digits)
        for value in ("_1", "1_", "+_1", "- 1", "\x1c5", "\u00b2", ""):
            assert fuzz_validators.parse_integer(value) is None


class TestSummaryOraclesFail:
    """Each summary oracle rejects a deliberately wrong result."""

    def test_sanitize(self):
        """Kept control character, overlong, wrong truncation and changed text."""
        oracle = fuzz_summaries.oracle_sanitize
        _rejects(oracle, "a\x00b", 100, "a\x00b")
        _rejects(oracle, "abcdef", 2, "abcdef" + fuzz_summaries.SUFFIX)
        _rejects(oracle, "abcdef", 5, "abc" + fuzz_summaries.SUFFIX)
        _rejects(oracle, "a\tb", 100, "ab")
        _rejects(oracle, "abc", 100, None)
        _rejects(oracle, "\udcff", 100, "\udcff")
        _rejects(oracle, "a\udcff", 100, "a")

    def test_strict_utf8_capture(self):
        """A lone surrogate cannot be written to a strict UTF-8 stream."""
        with pytest.raises(OracleError, match="UTF-8"):
            emit_strict_utf8("a\udcff")
        assert emit_strict_utf8("a\ufffd\r\n") == "a\ufffd\r\n"

    def test_idempotent(self):
        """A second pass that changes the text is rejected."""
        _rejects(fuzz_summaries.oracle_idempotent, "a", "b")

    @pytest.mark.parametrize(
        ("value", "row"),
        [
            ("a\nb", "| k | `a\nb` |"),
            ("x`y", "| k | `x\\`y` |"),
            ("a|b", "| k | `a|b` |"),
            ("b", "| k | `a` |"),
            (" a ", "| k | ` a ` |"),
            ("a", "| k | a |"),
            ("a", "| j | `a` |"),
            ("a\udcff", "| k | `a\udcff` |"),
            ("a\udcff", "| k | `a` |"),
        ],
    )
    def test_table_code_cell(self, value, row):
        """Broken rows, early-closing spans and wrong content are rejected."""
        lines = [*fuzz_summaries.HEADER, row, ""]
        _rejects(fuzz_summaries.oracle_table, [("k", value)], set(), lines)

    def test_table_row_count(self):
        """A dropped row and a table for no values are rejected."""
        header = fuzz_summaries.HEADER
        _rejects(
            fuzz_summaries.oracle_table,
            [("k", "a"), ("j", "b")],
            set(),
            [*header, "| k | `a` |", ""],
        )
        _rejects(fuzz_summaries.oracle_table, [("k", "")], set(), [*header, ""])

    @pytest.mark.parametrize(
        ("value", "cell"),
        [
            ("a", "[a](b)"),
            ("a", "`a`"),
            ("a", "[x](x)"),
            ("a|b", "[a|b](a|b)"),
            (
                "x](https://example.org/other) [x",
                "[x](https://example.org/other) [x](x](https://example.org/other) [x)",
            ),
            ("a b", "[a b](a b)"),
            ("a b", "[a b](<a b)"),
            ("*a*", "[*a*](\\*a\\*)"),
            ("&amp;", "[\\&amp;](&amp;)"),
            ("(a)", "[\\(a\\)]((a))"),
            ("a<", "[a\\<](<a<>)"),
            ("[a]", "[[a]](\\[a\\])"),
            ("a\udcff", "[a\udcff](a\udcff)"),
        ],
    )
    def test_table_link_cell(self, value, cell):
        """A link cell must hold one link whose text and destination decode to the value."""
        lines = [*fuzz_summaries.HEADER, f"| u | {cell} |", ""]
        _rejects(fuzz_summaries.oracle_table, [("u", value)], {"u"}, lines)

    @pytest.mark.parametrize(
        ("value", "cell"),
        [
            ("a b", "[a b](<a b>)"),
            ("x](y) [x", "[x\\](y\\) \\[x](<x\\](y\\) \\[x>)"),
            ("a\\|b", "[a\\\\\\|b](a\\\\\\|b)"),
            ("\\a", "[\\a](\\a)"),
        ],
    )
    def test_table_link_cell_accepts_escaped_link(self, value, cell):
        """A correctly escaped link passes, so the controls above fail for their own reason."""
        lines = [*fuzz_summaries.HEADER, f"| u | {cell} |", ""]
        fuzz_summaries.oracle_table([("u", value)], {"u"}, lines)
