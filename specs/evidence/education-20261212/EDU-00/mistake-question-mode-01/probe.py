"""Design probe. SQLite memory only. No application imports or user data."""
import sqlite3


def run(n: int) -> None:
    db = sqlite3.connect(":memory:")
    db.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE a(f TEXT, c TEXT, id TEXT PRIMARY KEY, q TEXT, t INT,
          UNIQUE(f,c,q,id));
        CREATE INDEX a_page ON a(f,c,q,t,id);
        CREATE TABLE d(f TEXT, c TEXT, aid TEXT, q TEXT NOT NULL,
          UNIQUE(f,c,aid), FOREIGN KEY(f,c,q,aid) REFERENCES a(f,c,q,id) ON DELETE CASCADE);
        CREATE INDEX d_mode ON d(f,c,q,aid);
    """)
    db.executemany("INSERT INTO a VALUES ('f','c',?,'q',?)", ((str(i), i) for i in range(n)))
    db.executemany("INSERT INTO a VALUES ('f','c',?,'other',?)",
                   ((f"o{i}", i) for i in range(n)))
    db.execute("INSERT INTO d SELECT f,c,id,q FROM a WHERE q='other'")
    old = """SELECT d.aid FROM d JOIN a ON a.id=d.aid WHERE
          d.f='f' AND d.c='c' AND a.f='f' AND a.c='c' AND a.q='q' LIMIT 1"""
    new = "SELECT aid FROM d WHERE f='f' AND c='c' AND q='q' LIMIT 1"

    def count(sql: str) -> int:
        steps = 0

        def tick() -> int:
            nonlocal steps
            steps += 1
            return 0

        db.set_progress_handler(tick, 1)
        assert db.execute(sql).fetchall() == []
        db.set_progress_handler(None, 0)
        return steps

    print(n, "no-match VM ops", count(old), count(new))
    for sql in (old, new):
        print([row[-1] for row in db.execute("EXPLAIN QUERY PLAN " + sql)])
    for row in (("f", "x", "0", "q"), ("f", "c", "0", "other")):
        try:
            db.execute("INSERT INTO d VALUES (?,?,?,?)", row)
        except sqlite3.IntegrityError:
            continue
        raise AssertionError("cross-scope or question mismatch")
    db.execute("INSERT INTO d VALUES ('f','c','0','q')")
    assert db.execute(new).fetchone() == ("0",)
    db.execute("DELETE FROM a WHERE id='0'")
    assert db.execute(new).fetchone() is None
    assert db.execute("SELECT count(*) FROM d").fetchone() == (n,)
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
    db.close()


if __name__ == "__main__":
    print(sqlite3.sqlite_version)
    for size in (1, 100, 10000):
        run(size)
