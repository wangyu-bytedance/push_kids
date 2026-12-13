"""Offline design probe using only generated Unicode and an in-memory SQLite connection."""

import re
import sqlite3


def preview(raw: bytes | None, cap: int):
    if not raw or len(raw) > 4 * cap:
        return None, False
    try:
        value = raw.decode("utf-8", "strict")
    except UnicodeError:
        return None, False
    if (
        len(value) > cap
        or re.search(r"[\x00-\x09\x0b-\x1f\x7f-\x9f]", value)
        or not value[:300].strip()
    ):
        return None, False
    return value[:300], len(value) > 300


db = sqlite3.connect(":memory:")
assert db.execute("pragma encoding").fetchone()[0] == "UTF-8"
n = 0
for bound in (4000, 8000):
    for sample in (None, "", " ", " \n ", " " * 300 + "x", "a\tb", "a\r\nb", "a\x00" + "x" * 301,
                   "a" * 301 + "\x80", "a\x7fb", "a" * (bound + 1), "𠀀" * (bound + 1), b"\xff"):
        bounded = db.execute("select substr(cast(? as blob),1,?)", (sample, 4 * bound + 1)).fetchone()[0]
        assert preview(bounded, bound) == (None, False)
        n += 1
    for char in ("𠀀", "学", "a"):
        for length in (299, 300, 301, bound):
            sample = char * length
            value = db.execute("select substr(cast(? as blob),1,?)", (sample, 4 * bound + 1)).fetchone()[0]
            assert preview(value, bound) == (char * min(length, 300), length > 300)
            n += 1
raw = "a\x00" + "x" * 301
assert db.execute("select length(substr(?,1,300))", (raw,)).fetchone()[0] == 1
db.close()
print(sqlite3.sqlite_version, n, "checks; TEXT NUL prefix length = 1")
