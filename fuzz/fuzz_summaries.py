# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 The Linux Foundation
# aislop-ignore-file ai-slop/hallucinated-import -- "atheris" is installed by the fuzzing job, never declared

"""
Fuzz harness for the output sanitizer and the step summary tables.

InputValidator.sanitize_output_string(value, max_length) "Removes control
characters, replaces lone surrogates with U+FFFD so the result encodes as
UTF-8, and limits length"; CompleteMetadata.to_action_outputs runs every
action output through it. The result holds none of the removed
characters (\\x00-\\x08, \\x0B, \\x0C, \\x0E-\\x1F, \\x7F; tab, newline and
carriage return stay on purpose), is at most max_length plus
"...[truncated]" long, and running it again changes nothing. Input
without those characters or lone surrogates, and within max_length,
comes back unchanged.

MarkdownFormatter._format_table(title, data, link_keys) formats "a
markdown table with property/value pairs, filtering out empty values".
Each populated value yields exactly one row line, in order, and cannot
close its cell early: every pipe in the cell keeps a backslash. A code
cell holds one code span that decodes, under CommonMark, to the value
with its line endings shown as spaces. A link cell holds one inline link
whose text and destination both decode to that value, with no unescaped
character that could start other inline syntax.

The action writes outputs and the summary through strict UTF-8 streams,
so each result is written through one here, and a lone surrogate in the
value is expected back as U+FFFD.

Run from the repository root: ``python fuzz/fuzz_summaries.py`` fuzzes
from the seeds below; ``python fuzz/fuzz_summaries.py <file>`` replays
one input.
"""

import string
import sys
from collections.abc import Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fuzz._harness import OracleError, decode_text, emit_strict_utf8, fuzz_argv
from src.formatters.markdown_formatter import MarkdownFormatter
from src.validators import InputValidator

# src/constants.py: MAX_OUTPUT_STRING_LENGTH = 10_000, the default max_length
DEFAULT_MAX_LENGTH = 10_000
USE_DEFAULT = 0xFFFF
SUFFIX = "...[truncated]"
REMOVED = frozenset(chr(code) for code in (*range(0x09), 0x0B, 0x0C, *range(0x0E, 0x20), 0x7F))
REPLACEMENT = "\ufffd"
ASCII_PUNCTUATION = frozenset(string.punctuation)
# Unescaped in link text, each of these can start other inline syntax or an entity
LINK_TEXT_SYNTAX = frozenset("`*_<&~")
# Unescaped in a bare destination, these end it early, close the link or start an entity
BARE_DESTINATION_STOPS = frozenset("()<&")
# Unescaped in an angle-bracket destination, these end it early or start an entity
ANGLE_DESTINATION_STOPS = frozenset("<>&")

TITLE = "Fuzz"
KEYS = ("commit_message", "run_url", "branch_name", "cache_key")
HEADER = [f"### {TITLE}", "", "| Property | Value |", "| -------- | ----- |"]


def check_sanitize(data: bytes) -> None:
    """
    Run sanitize_output_string on one input and check the result.

    Two bytes choose max_length (0xFFFF keeps the default); the rest is
    the value.

    Args:
        data: Raw fuzz input after the target selector

    Raises:
        OracleError: The function broke its documented contract
    """
    selector = int.from_bytes(data[:2].ljust(2, b"\x00"), "big")
    value = decode_text(data[2:])
    if selector == USE_DEFAULT:
        limit = DEFAULT_MAX_LENGTH
        result = InputValidator.sanitize_output_string(value)
        again = InputValidator.sanitize_output_string(result)
    else:
        limit = selector
        result = InputValidator.sanitize_output_string(value, limit)
        again = InputValidator.sanitize_output_string(result, limit)
    oracle_sanitize(value, limit, result)
    oracle_idempotent(result, again)


def oracle_sanitize(value: str, limit: int, result: object) -> None:
    """Check a sanitize_output_string result against one rebuilt from the value."""
    if type(result) is not str:
        raise OracleError(f"sanitize: returned {result!r}, not a string")
    emit_strict_utf8(result)
    if any(char in REMOVED for char in result):
        raise OracleError(f"sanitize: kept a control character in {result!r}")
    if len(result) > limit + len(SUFFIX):
        raise OracleError(f"sanitize: {len(result)} characters exceed {limit} + suffix")
    kept = _replace_surrogates("".join(char for char in value if char not in REMOVED))
    expected = kept if len(kept) <= limit else kept[:limit] + SUFFIX
    if result != expected:
        raise OracleError(f"sanitize: returned {result!r} for {value!r}, not {expected!r}")


def _replace_surrogates(text: str) -> str:
    return "".join(REPLACEMENT if 0xD800 <= ord(char) <= 0xDFFF else char for char in text)


def oracle_idempotent(first: str, second: object) -> None:
    """Check that sanitizing a sanitized string changes nothing."""
    if second != first:
        raise OracleError(f"sanitize: not idempotent, {first!r} became {second!r}")


def check_table(data: bytes) -> None:
    """
    Run _format_table on one input and check the lines.

    One byte marks which keys render as links; the rest, split on NUL,
    gives up to four values in key order (the last keeps any further NUL).

    Args:
        data: Raw fuzz input after the target selector

    Raises:
        OracleError: The function broke its documented contract
    """
    mask = data[0] if data else 0
    values = decode_text(data[1:]).split("\x00", len(KEYS) - 1)
    items = list(zip(KEYS, values, strict=False))
    link_keys = {key for bit, key in enumerate(KEYS) if mask >> bit & 1}
    # The summary sections all render through this private helper
    lines = MarkdownFormatter()._format_table(TITLE, dict(items), link_keys)  # noqa: SLF001
    oracle_table(items, link_keys, lines)


def _flatten(value: str) -> str:
    return value.replace("\r\n", " ").replace("\r", " ").replace("\n", " ")


def _decode_code_span(cell: str) -> str:
    # GFM drops the backslash before each escaped pipe, then parses the cell
    text = cell.replace("\\|", "|")
    width = len(text) - len(text.lstrip("`"))
    if width == 0:
        raise OracleError(f"table: cell {cell!r} does not open a code span")
    start = width
    while True:
        close = text.find("`", start)
        if close < 0:
            raise OracleError(f"table: code span in {cell!r} never closes")
        end = close
        while end < len(text) and text[end] == "`":
            end += 1
        if end - close == width:
            break
        start = end
    if end != len(text):
        raise OracleError(f"table: code span in {cell!r} closes before the cell ends")
    inner = text[width:close]
    if len(inner) >= 2 and inner[0] == " " and inner[-1] == " " and inner.strip(" "):
        inner = inner[1:-1]
    return inner


def _inline_tokens(source: str) -> list[tuple[str, bool]]:
    # CommonMark: a backslash before ASCII punctuation makes it literal
    tokens: list[tuple[str, bool]] = []
    index = 0
    while index < len(source):
        char = source[index]
        if char == "\\" and index + 1 < len(source) and source[index + 1] in ASCII_PUNCTUATION:
            tokens.append((source[index + 1], True))
            index += 2
        else:
            tokens.append((char, False))
            index += 1
    return tokens


def _decode_inline(
    cell: str, part: str, tokens: Sequence[tuple[str, bool]], stops: frozenset[str]
) -> str:
    for char, escaped in tokens:
        if not escaped and char in stops:
            raise OracleError(f"table: link {part} in {cell!r} holds an unescaped {char!r}")
    return "".join(char for char, _ in tokens)


def _check_link_cell(cell: str, expected: str) -> None:
    # GFM drops the backslash before each escaped pipe, then parses the cell
    tokens = _inline_tokens(cell.replace("\\|", "|"))
    if not tokens or tokens[0] != ("[", False) or tokens[-1] != (")", False):
        raise OracleError(f"table: link cell {cell!r} is not [text](destination)")
    close = next(
        (
            index
            for index, token in enumerate(tokens)
            if index and token in {("[", False), ("]", False)}
        ),
        None,
    )
    if (
        close is None
        or tokens[close] != ("]", False)
        or tokens[close + 1 : close + 2] != [("(", False)]
    ):
        raise OracleError(f"table: link text in {cell!r} does not end with one ](")
    text = _decode_inline(cell, "text", tokens[1:close], LINK_TEXT_SYNTAX)
    destination_tokens = tokens[close + 2 : -1]
    if destination_tokens[:1] == [("<", False)]:
        if len(destination_tokens) < 2 or destination_tokens[-1] != (">", False):
            raise OracleError(f"table: link destination in {cell!r} does not close its <")
        destination = _decode_inline(
            cell, "destination", destination_tokens[1:-1], ANGLE_DESTINATION_STOPS
        )
    else:
        if any(
            not escaped and (ord(char) <= 0x20 or char == "\x7f")
            for char, escaped in destination_tokens
        ):
            raise OracleError(f"table: bare link destination in {cell!r} holds a space or control")
        destination = _decode_inline(
            cell, "destination", destination_tokens, BARE_DESTINATION_STOPS
        )
    if text != expected or destination != expected:
        raise OracleError(
            f"table: link {text!r} -> {destination!r} in {cell!r} does not decode to {expected!r}"
        )


def oracle_table(
    items: Sequence[tuple[str, str]], link_keys: set[str], lines: Sequence[object]
) -> None:
    """Check _format_table lines: one row per populated value, each cell intact."""
    populated = [(key, value) for key, value in items if value]
    if not populated:
        if list(lines) != []:
            raise OracleError(f"table: rendered {lines!r} with no populated value")
        return
    if any(type(line) is not str or "\n" in line or "\r" in line for line in lines):
        raise OracleError(f"table: a line holds a line ending in {lines!r}")
    emit_strict_utf8("\n".join(str(line) for line in lines))
    if len(lines) != len(populated) + len(HEADER) + 1 or list(lines[: len(HEADER)]) != HEADER:
        raise OracleError(f"table: {len(populated)} values rendered as {lines!r}")
    if lines[-1] != "":
        raise OracleError(f"table: no blank line after the rows in {lines!r}")
    for (key, value), row in zip(populated, lines[len(HEADER) : -1], strict=True):
        prefix = f"| {key} | "
        if not (isinstance(row, str) and row.startswith(prefix) and row.endswith(" |")):
            raise OracleError(f"table: row {row!r} is not the row for {key}")
        cell = row[len(prefix) : -2]
        if any(
            char == "|" and (index == 0 or cell[index - 1] != "\\")
            for index, char in enumerate(cell)
        ):
            raise OracleError(f"table: cell {cell!r} holds an unescaped pipe")
        expected = _replace_surrogates(_flatten(value))
        if key in link_keys:
            _check_link_cell(cell, expected)
        elif _decode_code_span(cell) != expected:
            raise OracleError(f"table: code cell {cell!r} does not decode to {expected!r}")


def check(data: bytes) -> None:
    """
    Run one input through the target its first byte selects.

    Args:
        data: Raw fuzz input

    Raises:
        OracleError: The target broke its documented contract
    """
    if data[:1] and data[0] % 2:
        check_table(data[1:])
    else:
        check_sanitize(data[1:])


def _sanitize_seed(max_length: int, text: str | bytes) -> bytes:
    raw = text if isinstance(text, bytes) else text.encode("utf-8", "surrogatepass")
    return b"\x00" + max_length.to_bytes(2, "big") + raw


def _table_seed(link_mask: int, *values: str) -> bytes:
    return b"\x01" + bytes([link_mask]) + "\x00".join(values).encode("utf-8", "surrogatepass")


SEEDS: tuple[bytes, ...] = (
    _sanitize_seed(USE_DEFAULT, "hello"),
    _sanitize_seed(USE_DEFAULT, "a\x00b\x1bc\x7fd\x0be\x0cf"),
    _sanitize_seed(USE_DEFAULT, "tab\tnew\nline\rend"),
    _sanitize_seed(USE_DEFAULT, "x" * DEFAULT_MAX_LENGTH),
    _sanitize_seed(USE_DEFAULT, "x" * (DEFAULT_MAX_LENGTH + 1)),
    _sanitize_seed(USE_DEFAULT, "\x01" + "x" * DEFAULT_MAX_LENGTH),
    _sanitize_seed(0, "abc"),
    _sanitize_seed(5, "abcdef"),
    _sanitize_seed(5, "abc\x00\x00de"),
    _sanitize_seed(USE_DEFAULT - 1, "\u2028\x85\ufeff"),
    _sanitize_seed(USE_DEFAULT, b"bad\xff\xfeutf8"),
    b"\x00\x00\x05\xff",
    _table_seed(0, "a\nb"),
    _table_seed(0, "a\r\nb\rc"),
    _table_seed(0, "x`y", "`x", "a``b`", " a "),
    _table_seed(0, "a|b", "\\|", "``", " "),
    _table_seed(0b0010, "commit", "https://example.org/run|1\n`x`"),
    _table_seed(0b1111, "", "a", "", "b"),
    _table_seed(0, "", "", "", ""),
    _table_seed(0, "a", "b", "c", "d\x00e"),
    _table_seed(0, "\u00e9\u2028", "\udcff"),
    b"\x01\x00\xff",
    _table_seed(0b0010, "c", "x](https://example.org/other) [x"),
    _table_seed(0b1111, "a b", "*a*_b_&amp;~c~", "<a>\\`|\\|", "(x)\\\t\udcff"),
)


def main() -> None:
    """Fuzz check() from the command line, as the harness contract describes."""
    import atheris
    from atheris.instrument_bytecode import instrument_all

    argv = fuzz_argv(sys.argv, SEEDS, "fuzz-summaries-")
    instrument_all()
    atheris.Setup(argv, check)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
