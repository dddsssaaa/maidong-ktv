import contextlib
from pathlib import Path
import sqlite3
import tempfile
import unittest
from compact import FIELDS, convert

class CatalogTest(unittest.TestCase):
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
