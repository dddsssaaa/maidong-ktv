"""Build a standalone SQLite catalog for the Haier TV from an authorized local Muse DB."""
import argparse
import contextlib
from itertools import zip_longest
import os
from pathlib import Path
import sqlite3
import tempfile

# Only fields used by v1.5.10's MuseDatabase. Media and credentials are not copied.
FIELDS = {
    'songs': 'id name name_cap name_full name_trim name_len lang filename path accomp hot_score local_hot_score lyrics original o_mode_channels_str rec_score deleted_at',
    'singers': 'id name name_cap name_full name_trim type area hot_score local_hot_score image deleted_at',
    'song_singer_relations': 'song_id singer_id',
    'song_langs': 'name sort_no deleted_at',
    'playlists': 'id name name_cap name_full song_count image rank_type type rec_score hot_score deleted_at',
    'playlist_songs': 'playlist_id song_id sort_no',
    'tag_groups': 'name tags type sort_no deleted_at',
    'global_confs': 'cdn_path',
}
INDEXES = {
    'songs': ['id', 'filename', 'name_cap', 'name_full', 'rec_score,local_hot_score,hot_score', 'name COLLATE NOCASE'],
    'singers': ['id', 'name_cap', 'name_full', 'local_hot_score,hot_score'],
    'song_singer_relations': ['song_id,singer_id', 'singer_id,song_id'],
    'playlist_songs': ['playlist_id,sort_no'],
}

def verify_rows(db, table, fields):
    # Compare both full scans in the same snapshot, before adding any indexes.
    # Preserve duplicate versions and check the actual values, not just counts.
    columns = ','.join(fields.split())
    active = ' WHERE deleted_at IS NULL' if 'deleted_at' in fields.split() else ''
    expected = db.execute(f'SELECT {columns} FROM src.{table} NOT INDEXED{active}')
    actual = db.execute(f'SELECT {columns} FROM main.{table} ORDER BY rowid')
    count = 0
    for count, (old, new) in enumerate(zip_longest(expected, actual), 1):
        if old != new:
            raise ValueError(f'Catalog mismatch in {table} at row {count}')
    return count

def convert(source, output, budget_mib):
    source = source.resolve(strict=True)
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        result = Path(tmp) / 'muse.db'
        with contextlib.closing(sqlite3.connect(result, uri=True)) as db:
            db.execute('PRAGMA trusted_schema=OFF')
            db.execute('PRAGMA page_size=4096')
            db.execute('ATTACH DATABASE ? AS src', (source.as_uri() + '?mode=ro',))
            db.execute('BEGIN')
            for table, fields in FIELDS.items():
                names = {r[1] for r in db.execute(f'PRAGMA src.table_info({table})')}
                missing = set(fields.split()) - names
                if missing:
                    raise ValueError(f'Incompatible source table {table}, missing {sorted(missing)}')
                live = ' WHERE deleted_at IS NULL' if 'deleted_at' in fields else ''
                columns = ','.join(fields.split())
                db.execute(f'CREATE TABLE main.{table} AS SELECT {columns} FROM src.{table} NOT INDEXED{live}')
                print(table, verify_rows(db, table, fields), 'verified')
            for table, indexes in INDEXES.items():
                for i, columns in enumerate(indexes):
                    db.execute(f'CREATE INDEX main.idx_{table}_{i} ON {table}({columns})')
            if not db.execute('SELECT 1 FROM main.songs LIMIT 1').fetchone():
                raise ValueError('No active songs')
            db.commit()
            if db.execute('PRAGMA main.quick_check').fetchone() != ('ok',):
                raise ValueError('Invalid output')
        size = result.stat().st_size
        print(f'{source.stat().st_size / 2**20:.1f} MiB -> {size / 2**20:.1f} MiB')
        if size > budget_mib * 2**20:
            raise ValueError('Too large for the specified budget, output not installed')
        os.link(result, output)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--budget-mib', type=int, default=400)
    args = parser.parse_args()
    convert(args.input, args.output, args.budget_mib)
