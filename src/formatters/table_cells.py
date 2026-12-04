# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 The Linux Foundation

"""
Render single-line values as Markdown table cells for the step summary.

GitHub removes the backslash before each escaped pipe before it parses a
table cell, so both renderers escape every pipe.
"""

import re


def table_code_span(text: str) -> str:
    """
    Render single-line text as one code span inside a table cell.

    Backslash escapes do not apply inside a code span, so the fence is a
    backtick run longer than any run in the text. A space pads the text
    where it would otherwise touch the fence or lose an edge space.

    Args:
        text: Text without line endings

    Returns:
        Code span whose content is the text
    """
    longest_run = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * (longest_run + 1)
    needs_padding = text.startswith("`") or text.endswith("`")
    if text.startswith(" ") and text.endswith(" ") and text.strip(" "):
        needs_padding = True
    if needs_padding:
        text = f" {text} "
    escaped = text.replace("|", "\\|")
    return f"{fence}{escaped}{fence}"


def table_link(text: str) -> str:
    """
    Render single-line text as one inline link to itself in a table cell.

    A backslash escapes each character that could end the link, start
    other inline syntax or begin an entity, in the link text and the
    destination alike. A destination holding a space or a control
    character goes in angle brackets, where both are allowed.

    Args:
        text: Text without line endings

    Returns:
        Link whose text and destination are the text
    """
    escaped = re.sub(r"[\\`*_\[\]()<>&~|]", r"\\\g<0>", text)
    destination = escaped
    if re.search(r"[\x00-\x20\x7f]", escaped):
        destination = f"<{escaped}>"
    return f"[{escaped}]({destination})"
