#!/usr/bin/env python3
"""
Public demo data for clicking through the theme, collection and serial pages
(docs/frontend/plans/collection-serial-pages.md). Written straight into
Postgres like bench-collection-search.py; pgsync indexes it. Every row has an
id starting with `demo-`, and `clean` deletes only those.

    python backend/scripts/demo-collections.py seed     # insert, wait until indexed
    python backend/scripts/demo-collections.py clean

The tree (all PUBLIC, published):

    demo-theme            DEMO Cetinje, prijestonica           (primary, 1)
    ├─ demo-serial        DEMO Glas Crnogorca                  (serial, 4)
    │  └─ demo-issue-…    weekly issues 1873–1880, none in 1876; in 1877 one issue
    │                     with only a month and one with only a year; in 1878 two
    │                     issues on the same day
    ├─ demo-coll          DEMO Pisma kralja Nikole             (collection, 3)
    │  ├─ demo-sub        DEMO Pisma diplomatima               (collection, 3)
    │  │  └─ demo-subrec-0…4
    │  └─ demo-rec-0…5
    └─ demo-single-0…1    two records straight under the theme

Needs the dev stack (db, pgsync, opensearch). Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import io
import json
import subprocess
import sys
import time
import urllib.request

PREFIX = 'demo-'
COUNT_TRIGGER = 'trg_item_relations_children_count'
SERIAL = {'code': 'as', 'en': 'Journal / Serial', 'cnr': 'Časopis / Serijska publikacija'}
BOOK = {'code': 'am', 'en': 'Book', 'cnr': 'Knjiga'}
MANUSCRIPT = {'code': 'bm', 'en': 'Manuscript', 'cnr': 'Rukopis'}
MONTENEGRIN = {'code': 'cnr', 'en': 'Montenegrin', 'cnr': 'Crnogorski'}
FRENCH = {'code': 'fre', 'en': 'French', 'cnr': 'Francuski'}

FIRST_YEAR, LAST_YEAR, MISSING_YEAR = 1873, 1880, 1876


def build() -> tuple[list[dict], list[tuple[str, str]]]:
    """Records (id, metadata) and relations (parent, child)."""
    records: list[dict] = []
    relations: list[tuple[str, str]] = []

    def add(rid: str, metadata: dict, parent: str | None = None) -> None:
        records.append({'id': rid, 'metadata': {'collectionType': 0, **metadata}})
        if parent:
            relations.append((parent, rid))

    add('demo-theme', {
        'title': 'DEMO Cetinje, prijestonica',
        'collectionType': 1,
        'summaryNote': 'Novine, pisma i knjige iz vremena kada je Cetinje bilo prijestonica. Testni podaci.',
    })

    # ── The serial ───────────────────────────────────────────────────────────
    add('demo-serial', {
        'title': 'DEMO Glas Crnogorca',
        'collectionType': 4,
        'subtitle': 'list za politiku i književnost',
        'materialType': SERIAL,
        'language': [MONTENEGRIN],
        'publication': {'place': 'Cetinje', 'publisher': 'Državna štamparija'},
        'publicationDate1': str(FIRST_YEAR),
        'publicationDate2': str(LAST_YEAR),
        'numberingAndDates': f'God. 1, br. 1 ({FIRST_YEAR}) - god. {LAST_YEAR - FIRST_YEAR + 1} ({LAST_YEAR})',
        'issn': ['0000-0000'],
        'cobissId': '000000000',
        'summaryNote': 'Službeni list, izlazio svake subote u Državnoj štampariji na Cetinju. Testni podaci.',
        'notes': [f'Nema brojeva iz {MISSING_YEAR}. godine.'],
    }, 'demo-theme')

    for year in range(FIRST_YEAR, LAST_YEAR + 1):
        if year == MISSING_YEAR:
            continue
        volume = str(year - FIRST_YEAR + 1)
        day = datetime.date(year, 1, 1)
        while day.weekday() != 5:  # Saturday
            day += datetime.timedelta(days=1)
        number = 0
        while day.year == year:
            number += 1
            date = day.isoformat()
            if year == 1877 and number == 5:
                date = day.isoformat()[:7]  # month only
            if year == 1877 and number == 6:
                date = str(year)  # year only
            add(f'demo-issue-{year}-{number}', {
                'title': f'DEMO Glas Crnogorca, god. {volume}, br. {number}',
                'materialType': SERIAL,
                'issue': {'volume': volume, 'number': str(number), 'date': date},
            }, 'demo-serial')
            if year == 1878 and number == 10:
                # A supplement on the same day
                add(f'demo-issue-{year}-{number}a', {
                    'title': f'DEMO Glas Crnogorca, god. {volume}, br. {number}a (prilog)',
                    'materialType': SERIAL,
                    'issue': {'volume': volume, 'number': f'{number}a', 'date': date},
                }, 'demo-serial')
            day += datetime.timedelta(days=7)

    # ── The collection ───────────────────────────────────────────────────────
    add('demo-coll', {
        'title': 'DEMO Pisma kralja Nikole',
        'collectionType': 3,
        'subtitle': 'Prepiska dvora',
        'materialType': MANUSCRIPT,
        'firstResponsibility': 'Nikola I Petrović Njegoš',
        'language': [MONTENEGRIN, FRENCH],
        'publication': {'place': 'Cetinje'},
        'publicationDate1': '1860',
        'publicationDate2': '1918',
        'extent': {'value': 6, 'unit': 'boxes'},
        'keywords': ['diplomatija', 'dvor', 'pisma'],
        'summaryNote': 'Pisma koja je kralj Nikola razmjenjivao s diplomatama, porodicom i piscima. Testni podaci.',
        'notes': ['Složeno po dopisniku, zatim po datumu.'],
        'cobissId': '111111111',
    }, 'demo-theme')
    add('demo-sub', {
        'title': 'DEMO Pisma diplomatima',
        'collectionType': 3,
        'materialType': MANUSCRIPT,
        'publicationDate1': '1867',
        'publicationDate2': '1916',
    }, 'demo-coll')
    for n in range(5):
        add(f'demo-subrec-{n}', {
            'title': f'DEMO Pismo diplomati {n + 1}',
            'materialType': MANUSCRIPT,
            'firstResponsibility': 'Nikola I Petrović Njegoš',
            'language': [FRENCH],
            'publication': {'year': str(1870 + n * 9)},
            'publicationDate1': str(1870 + n * 9),
            'extent': {'value': 2 + n, 'unit': 'sheets'},
        }, 'demo-sub')
    for n in range(6):
        add(f'demo-rec-{n}', {
            'title': f'DEMO Pismo porodici {n + 1}',
            'materialType': MANUSCRIPT,
            'firstResponsibility': 'Nikola I Petrović Njegoš',
            'language': [MONTENEGRIN],
            'publication': {'year': str(1862 + n * 10)},
            'publicationDate1': str(1862 + n * 10),
            'extent': {'value': 1 + n, 'unit': 'sheets'},
        }, 'demo-coll')

    # ── Single items straight under the theme ────────────────────────────────
    for n, (title, year) in enumerate([('DEMO Vodič kroz Cetinje', '1928'), ('DEMO Plan prijestonice Cetinja', '1914')]):
        add(f'demo-single-{n}', {
            'title': title,
            'materialType': BOOK,
            'publication': {'place': 'Cetinje', 'year': year},
            'publicationDate1': year,
            'extent': {'value': 96, 'unit': 'pages'},
        }, 'demo-theme')

    return records, relations


# ─── plumbing ────────────────────────────────────────────────────────────────

def psql(args, sql: str, capture: bool = False) -> str:
    cmd = ['docker', 'exec', '-i', args.db_container, 'psql', '-U', args.db_user, '-d', args.db_name,
           '-v', 'ON_ERROR_STOP=1', '-q', '-tA', '-f', '-']
    result = subprocess.run(cmd, input=sql.encode(), capture_output=True)
    if result.returncode != 0:
        sys.exit(f'psql failed:\n{result.stderr.decode()}')
    return result.stdout.decode().strip() if capture else ''


def os_count(args) -> int:
    body = json.dumps({'query': {'prefix': {'id': PREFIX}}}).encode()
    req = urllib.request.Request(f'{args.opensearch}/records/_count', data=body, method='POST',
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return int(json.loads(resp.read()).get('count', -1))


def demo_rows(args) -> int:
    return int(psql(args, f"SELECT count(*) FROM records WHERE id LIKE '{PREFIX}%';", capture=True) or 0)


# ─── commands ────────────────────────────────────────────────────────────────

def seed(args) -> None:
    if demo_rows(args):
        sys.exit('demo rows already exist; run `clean` first')
    records, relations = build()
    children: dict[str, int] = {}
    for parent, _ in relations:
        children[parent] = children.get(parent, 0) + 1

    now = time.strftime('%Y-%m-%d %H:%M:%S+00', time.gmtime())
    rows = io.StringIO()
    rw = csv.writer(rows, lineterminator='\n')
    for rec in records:
        meta = {**rec['metadata'], 'childrenInDrafts': 0, 'childrenInRecords': children.get(rec['id'], 0)}
        rw.writerow([rec['id'], 'PUBLIC', json.dumps(meta, ensure_ascii=False), 'demo', 'DEMO (test data)', now])
    rels = io.StringIO()
    lw = csv.writer(rels, lineterminator='\n')
    for parent, child in relations:
        lw.writerow([parent, 'RECORD', child, 'RECORD'])

    # Counts are written directly; the trigger would rewrite a parent once per child
    sql = (
        'BEGIN;\n'
        f'ALTER TABLE item_relations DISABLE TRIGGER {COUNT_TRIGGER};\n'
        'COPY records (id, "visibilityStatus", metadata, "createdByUserId", "createdByName", "updatedAt") '
        'FROM STDIN WITH (FORMAT csv);\n'
        + rows.getvalue() + '\\.\n'
        + 'COPY item_relations ("parentId", "parentType", "childId", "childType") FROM STDIN WITH (FORMAT csv);\n'
        + rels.getvalue() + '\\.\n'
        + f'ALTER TABLE item_relations ENABLE TRIGGER {COUNT_TRIGGER};\nCOMMIT;\n'
    )
    psql(args, sql)
    print(f'inserted {len(records)} records and {len(relations)} relations; waiting for pgsync …')

    started = time.time()
    while True:
        indexed = os_count(args)
        if indexed >= len(records):
            print(f'indexed {indexed} in {time.time() - started:.0f}s')
            break
        if time.time() - started > args.timeout:
            sys.exit(f'timed out: {indexed}/{len(records)} indexed')
        time.sleep(3)
    print('theme:      http://localhost:3080/#/catalog?collection=demo-theme')
    print('collection: http://localhost:3080/#/catalog/demo-coll')
    print('serial:     http://localhost:3080/#/catalog/demo-serial')


def clean(args) -> None:
    psql(args, (
        'BEGIN;\n'
        f'ALTER TABLE item_relations DISABLE TRIGGER {COUNT_TRIGGER};\n'
        f"DELETE FROM item_relations WHERE \"childId\" LIKE '{PREFIX}%' OR \"parentId\" LIKE '{PREFIX}%';\n"
        f"DELETE FROM records WHERE id LIKE '{PREFIX}%';\n"
        f'ALTER TABLE item_relations ENABLE TRIGGER {COUNT_TRIGGER};\nCOMMIT;\n'
    ))
    print('deleted the demo rows; pgsync removes them from the index')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['seed', 'clean'])
    parser.add_argument('--timeout', type=int, default=300, help='seconds to wait for pgsync (default 300)')
    parser.add_argument('--opensearch', default='http://localhost:9200')
    parser.add_argument('--db-container', default='dev-nbcg-db-1')
    parser.add_argument('--db-user', default='nbcg')
    parser.add_argument('--db-name', default='nbcg')
    args = parser.parse_args()
    {'seed': seed, 'clean': clean}[args.command](args)


if __name__ == '__main__':
    main()
