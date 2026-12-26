import contextlib
from pathlib import Path
import sqlite3
import tempfile
import unittest
from compact import FIELDS, convert, verify_rows

def make_fixture(source):
    with contextlib.closing(sqlite3.connect(source)) as db:
        for name, fields in FIELDS.items():
            db.execute(f"CREATE TABLE {name} ({','.join(fields.split())}, ignored BLOB)")
        db.executemany('INSERT INTO songs (id,name,filename,hot_score) VALUES (?,?,?,?)',
                       ((i, f'样例编号{i}', f'test{i}.ts', i) for i in range(1, 10001)))
        db.executemany('INSERT INTO songs (id,name,filename,name_cap,name_full,lang,hot_score) VALUES (?,?,?,?,?,?,?)', [
            (10001, '雾中试音甲', 'demo1.ts', 'WZSYJ', 'WUZHONGSHIYINJIA', '国语', 0),
            (10002, '雾中试音甲', 'demo2.ls', 'WZSYJ', 'WUZHONGSHIYINJIA', '粤语', 0),
            (10003, "Test's Track 37", 'demo3.ts', None, None, '英语', 0),
            (10004, '002731', 'demo4.ls', None, None, '其他', 0),
        ])
        db.execute("INSERT INTO songs (id,name,deleted_at) VALUES (10005,'已移除样例',1)")
        db.executemany("INSERT INTO singers (id,name) VALUES (?,?)", [(10,'样例甲'),(11,'样例乙')])
        db.executemany("INSERT INTO song_singer_relations VALUES (?,?,NULL)", [(10001,10),(10002,11)])
        db.commit()

class CatalogTest(unittest.TestCase):
    def test_full_titles(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = [Path(directory) / n for n in ('original.db', 'muse.db')]
            make_fixture(source)
            convert(source, output, 8)
            with contextlib.closing(sqlite3.connect(output)) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM songs').fetchone(), (10004,))
                self.assertEqual(db.execute("""SELECT s.filename,g.name FROM songs s
                    JOIN song_singer_relations r ON s.id=r.song_id
                    JOIN singers g ON r.singer_id=g.id WHERE s.name LIKE ? ORDER BY s.id""",
                    ('%雾中试音甲%',)).fetchall(), [('demo1.ts','样例甲'),('demo2.ls','样例乙')])
                for query, ids in [("test's track 37", [10003]), ('002731', [10004]),
                                   ('wzsyj', [10001,10002]), ('wuzhong', [10001,10002])]:
                    prefix = query.upper() + '*'
                    hits = db.execute("""SELECT id FROM songs WHERE name_cap GLOB ?
                        OR name_full GLOB ? OR name = ? COLLATE NOCASE ORDER BY id""",
                        (prefix,prefix,query))
                    self.assertEqual([r[0] for r in hits], ids)
                db.execute('ATTACH DATABASE ? AS src', (str(source),))
                db.execute("UPDATE songs SET filename='different.ts' WHERE id=10004")
                with self.assertRaisesRegex(ValueError, 'Catalog mismatch'):
                    verify_rows(db, 'songs', FIELDS['songs'])

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = [Path(directory) / n for n in ('original.db', 'muse.db')]
            with contextlib.closing(sqlite3.connect(source)) as db:
                for name, fields in FIELDS.items():
                    db.execute(f"CREATE TABLE {name} ({','.join(fields.split())}, ignored BLOB)")
                db.execute("INSERT INTO songs (id,name,name_cap) VALUES (1,'测试','CS')")
                db.execute("INSERT INTO songs (id,deleted_at) VALUES (2,1)")
                db.execute("INSERT INTO singers (id,name) VALUES (7,'演示')")
                db.execute('INSERT INTO song_singer_relations (song_id,singer_id) VALUES (1,7)')
                db.commit()
            before = source.read_bytes()
            with self.assertRaises(ValueError):
                convert(source, output, 0)
            self.assertFalse(output.exists())
            convert(source, output, 1)
            with contextlib.closing(sqlite3.connect(output)) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM songs').fetchone(), (1,))
                self.assertNotIn('ignored', [r[1] for r in db.execute('PRAGMA table_info(songs)')])
                self.assertEqual(db.execute("""SELECT s.name,g.name FROM songs s
                    JOIN song_singer_relations r ON s.id=r.song_id
                    JOIN singers g ON r.singer_id=g.id WHERE s.name_cap GLOB 'C*'""").fetchall(),
                    [('测试','演示')])
            with self.assertRaises(FileExistsError):
                convert(source, output, 1)
            self.assertEqual(before, source.read_bytes())

if __name__ == '__main__':
    unittest.main()
