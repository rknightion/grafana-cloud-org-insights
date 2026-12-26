"""Validate the deployment's optional exact-slug cost grouping policy."""

from __future__ import annotations

import csv
import io
import re

UNALLOCATED = "Unallocated"
_GROUP = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,63}")


class InvalidStackGroups(RuntimeError):
    """A present policy could not be trusted, so no assignments may be published."""


def loads(body: bytes) -> dict[str, str]:
    """Read a whole UTF-8 stack,group CSV or reject it without exposing its contents."""
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise InvalidStackGroups("expected UTF-8 CSV") from None
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    groups: dict[str, str] = {}
    try:
        if next(reader, None) != ["stack", "group"]:
            raise InvalidStackGroups("expected the header stack,group")
        for row in reader:
            if not row:
                continue
            line = reader.line_num
            if len(row) != 2:
                raise InvalidStackGroups(f"line {line}: expected two columns")
            stack, group = (field.strip() for field in row)
            if not stack or not stack.isprintable() or len(stack.encode()) > 512:
                raise InvalidStackGroups(f"line {line}: invalid stack slug")
            if not _GROUP.fullmatch(group) or group.casefold() == UNALLOCATED.casefold():
                raise InvalidStackGroups(f"line {line}: invalid or reserved group name")
            if stack in groups:
                raise InvalidStackGroups(f"line {line}: duplicate stack slug")
            groups[stack] = group
    except csv.Error:
        raise InvalidStackGroups(f"line {reader.line_num}: malformed CSV") from None
    return groups
