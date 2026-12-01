#!/usr/bin/env python3
"""
Load test for `GET /api/search?collection=<id>` (docs/backend/plans/collection-search.md).

Seeds a parent/child tree of synthetic records straight into Postgres (COPY,
fast), waits for pgsync to index it, checks that every collection search
returns exactly what the rules say, times the searches, and deletes
everything again. Every row it writes has an id starting with `bench-`, and
`clean` deletes only those.

    python3 backend/scripts/bench-collection-search.py all            # seed → wait → check+time → clean
    python3 backend/scripts/bench-collection-search.py all --keep     # …and leave the data for poking at
    python3 backend/scripts/bench-collection-search.py seed --total 50000
    python3 backend/scripts/bench-collection-search.py bench --runs 30
    python3 backend/scripts/bench-collection-search.py clean

Needs the dev stack (db, pgsync, opensearch, keycloak) and the API on :3000.
Standard library only.

The tree (default --total 50000):

    bench-root (primary, public)
    ├─ bench-l1-0 … l1-9        10 collections; l1-0 is PRIVATE
    │  └─ bench-l2-i-j          10 each  → 100
    │     └─ bench-l3-i-j-k     10 each  → 1,000
    │        └─ bench-leaf-…    40 each  → 40,000 records
    ├─ bench-serial-0 … 4       serials, 1,000 issues each → 5,000
    └─ bench-direct-n           the rest, straight under the root
    bench-deep-0 (primary) ── 24 nested collections ── 100 records   (the depth worst case)

Several parents: 100 leaves of the private branch are also linked into a
visible collection (so a reader still finds them), and every 10th visible
leaf is linked into a second branch.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from dataclasses import dataclass, field

PREFIX = 'bench-'
COUNT_TRIGGER = 'trg_item_relations_children_count'
BOOK = {'code': 'am', 'en': 'Book', 'cnr': 'Knjiga'}
SERIAL = {'code': 'as', 'en': 'Journal / Serial', 'cnr': 'Časopis / Serijska publikacija'}
# Dissimilar on purpose: `q` is fuzzy, so near-identical words would match each other.
WORDS = ['Lovćen', 'Cetinje', 'Kotor', 'Ulcinj', 'Durmitor', 'Morača', 'Tara', 'Bijelo', 'Herceg', 'Grahovo']

L1, L2, L3, LEAVES = 10, 10, 10, 40
SERIALS, ISSUES = 5, 1000
DEEP_LEVELS, DEEP_LEAVES = 25, 100
RESCUED = 100


# ─── the tree ────────────────────────────────────────────────────────────────

@dataclass
class Node:
    id: str
    title: str
    collection_type: int
    visibility: str = 'PUBLIC'
    parents: list[str] = field(default_factory=list)
    material: dict = field(default_factory=lambda: BOOK)


def build_tree(total: int) -> dict[str, Node]:
    nodes: dict[str, Node] = {}

    def add(node: Node) -> Node:
        nodes[node.id] = node
        return node

    add(Node(f'{PREFIX}root', 'BENCH primary collection', 1, material={}))
    for i in range(L1):
        add(Node(f'{PREFIX}l1-{i}', f'BENCH collection {i}', 3, 'PRIVATE' if i == 0 else 'PUBLIC', [f'{PREFIX}root']))
        for j in range(L2):
            add(Node(f'{PREFIX}l2-{i}-{j}', f'BENCH collection {i}-{j}', 3, parents=[f'{PREFIX}l1-{i}']))
            for k in range(L3):
                l3 = add(Node(f'{PREFIX}l3-{i}-{j}-{k}', f'BENCH collection {i}-{j}-{k}', 3, parents=[f'{PREFIX}l2-{i}-{j}']))
                for n in range(LEAVES):
                    add(Node(f'{PREFIX}leaf-{i}-{j}-{k}-{n}', f'BENCH record {i}-{j}-{k}-{n} {WORDS[n % len(WORDS)]}', 0,
                             parents=[l3.id]))
    for s in range(SERIALS):
        add(Node(f'{PREFIX}serial-{s}', f'BENCH serial {s}', 4, parents=[f'{PREFIX}root'], material=SERIAL))
        for n in range(ISSUES):
            add(Node(f'{PREFIX}issue-{s}-{n}', f'BENCH issue {s}-{n}', 0, parents=[f'{PREFIX}serial-{s}'], material=SERIAL))
    add(Node(f'{PREFIX}deep-0', 'BENCH deep primary', 1, material={}))
    for d in range(1, DEEP_LEVELS):
        add(Node(f'{PREFIX}deep-{d}', f'BENCH deep {d}', 3, parents=[f'{PREFIX}deep-{d - 1}']))
    for n in range(DEEP_LEAVES):
        add(Node(f'{PREFIX}deepleaf-{n}', f'BENCH deep record {n}', 0, parents=[f'{PREFIX}deep-{DEEP_LEVELS - 1}']))

    direct = total - len(nodes)
    if direct < 0:
        sys.exit(f'--total must be at least {len(nodes)} for this tree shape')
    for n in range(direct):
        add(Node(f'{PREFIX}direct-{n}', f'BENCH direct record {n} {WORDS[n % len(WORDS)]}', 0, parents=[f'{PREFIX}root']))

    # Several parents. A private-branch leaf also in a visible collection: a reader finds it.
    rescued = [nodes[f'{PREFIX}leaf-0-0-{k}-{n}'] for k in range(L3) for n in range(LEAVES)][:RESCUED]
    for leaf in rescued:
        leaf.parents.append(f'{PREFIX}l3-1-0-0')
    # Every 10th visible leaf also in another branch.
    for i in range(1, L1):
        other = f'{PREFIX}l3-{(i % (L1 - 1)) + 1}-0-0'
        for j in range(L2):
            for k in range(L3):
                for n in range(0, LEAVES, 10):
                    nodes[f'{PREFIX}leaf-{i}-{j}-{k}-{n}'].parents.append(other)
    return nodes


def expected_inside(nodes: dict[str, Node], root: str, visible: set[str]) -> set[str]:
    """The rules, independently of the backend: walk visible non-serial collections, return their visible children."""
    children: dict[str, list[str]] = {}
    for node in nodes.values():
        for p in node.parents:
            children.setdefault(p, []).append(node.id)
    scope = {root}
    if nodes[root].collection_type != 4:
        frontier = [root]
        while frontier:
            nxt = []
            for p in frontier:
                for c in children.get(p, []):
                    n = nodes[c]
                    if c in visible and n.collection_type > 0 and n.collection_type != 4 and c not in scope:
                        scope.add(c)
                        nxt.append(c)
            frontier = nxt
    return {n.id for n in nodes.values() if n.id in visible and any(p in scope for p in n.parents)}


# ─── plumbing ────────────────────────────────────────────────────────────────

def psql(args, sql: str, capture: bool = False) -> str:
    cmd = ['docker', 'exec', '-i', args.db_container, 'psql', '-U', args.db_user, '-d', args.db_name,
           '-v', 'ON_ERROR_STOP=1', '-q', '-tA', '-f', '-']
    result = subprocess.run(cmd, input=sql.encode(), capture_output=True)
    if result.returncode != 0:
        sys.exit(f'psql failed:\n{result.stderr.decode()}')
    return result.stdout.decode().strip() if capture else ''


def http_json(url: str, method: str = 'GET', body: dict | None = None, token: str | None = None,
              data: bytes | None = None, headers: dict | None = None) -> tuple[int, dict]:
    hdrs = dict(headers or {})
    if body is not None:
        data = json.dumps(body).encode()
        hdrs['Content-Type'] = 'application/json'
    if token:
        hdrs['Authorization'] = f'Bearer {token}'
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.status, json.loads(resp.read() or b'{}')
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def os_count(args, query: dict) -> int:
    _, body = http_json(f'{args.opensearch}/records,drafts/_count', 'POST', {'query': query})
    return int(body.get('count', -1))


def admin_token(args) -> str:
    data = urllib.parse.urlencode({'grant_type': 'password', 'client_id': 'nbcg-web',
                                   'username': args.admin_user, 'password': args.admin_password}).encode()
    status, body = http_json(args.keycloak, 'POST', data=data,
                             headers={'Content-Type': 'application/x-www-form-urlencoded'})
    if status != 200:
        sys.exit(f'Keycloak token request failed ({status}): {body}')
    return body['access_token']


def bench_rows(args) -> int:
    return int(psql(args, f"SELECT count(*) FROM records WHERE id LIKE '{PREFIX}%';", capture=True) or 0)


# ─── commands ────────────────────────────────────────────────────────────────

def seed(args) -> None:
    existing = bench_rows(args)
    if existing:
        sys.exit(f'{existing} bench rows already exist; run `clean` first')

    nodes = build_tree(args.total)
    child_counts: dict[str, int] = {}
    for node in nodes.values():
        for p in node.parents:
            child_counts[p] = child_counts.get(p, 0) + 1

    # updatedAt has no column default (Prisma sets it), so it is written here.
    now = time.strftime('%Y-%m-%d %H:%M:%S+00', time.gmtime())
    records = io.StringIO()
    rw = csv.writer(records, lineterminator='\n')
    for node in nodes.values():
        metadata = {'title': node.title, 'collectionType': node.collection_type,
                    'childrenInDrafts': 0, 'childrenInRecords': child_counts.get(node.id, 0), 'bench': True}
        if node.material:
            metadata['materialType'] = node.material
        if node.collection_type == 0:
            metadata['publication'] = {'year': str(1850 + zlib.crc32(node.id.encode()) % 170)}
            metadata['extent'] = {'value': 100, 'unit': 'pages'}
        rw.writerow([node.id, node.visibility, json.dumps(metadata, ensure_ascii=False), 'bench', 'BENCH (load test)', now])

    relations = io.StringIO()
    lw = csv.writer(relations, lineterminator='\n')
    n_rel = 0
    for node in nodes.values():
        for p in node.parents:
            lw.writerow([p, 'RECORD', node.id, 'RECORD'])
            n_rel += 1

    # The children-count trigger would rewrite (and pgsync reindex) a parent once per child;
    # counts are written directly instead. DDL is transactional, so a failure re-enables it.
    sql = (
        'BEGIN;\n'
        f'ALTER TABLE item_relations DISABLE TRIGGER {COUNT_TRIGGER};\n'
        'COPY records (id, "visibilityStatus", metadata, "createdByUserId", "createdByName", "updatedAt") '
        "FROM STDIN WITH (FORMAT csv);\n"
    )
    sql += records.getvalue() + '\\.\n'
    sql += 'COPY item_relations ("parentId", "parentType", "childId", "childType") FROM STDIN WITH (FORMAT csv);\n'
    sql += relations.getvalue() + '\\.\n'
    sql += f'ALTER TABLE item_relations ENABLE TRIGGER {COUNT_TRIGGER};\nCOMMIT;\n'

    started = time.time()
    psql(args, sql)
    print(f'seeded {len(nodes):,} records and {n_rel:,} relations in {time.time() - started:.1f}s')


def wait_indexed(args) -> None:
    nodes = build_tree(args.total)
    want_docs = len(nodes)
    want_linked = sum(1 for n in nodes.values() if n.parents)
    want_multi = sum(1 for n in nodes.values() if f'{PREFIX}l3-1-0-0' in n.parents)
    is_bench = {'prefix': {'id': PREFIX}}
    started = time.time()
    while True:
        docs = os_count(args, is_bench)
        linked = os_count(args, {'bool': {'filter': [is_bench, {'exists': {'field': 'parent_relations.parentId'}}]}})
        multi = os_count(args, {'term': {'parent_relations.parentId': f'{PREFIX}l3-1-0-0'}})
        elapsed = time.time() - started
        print(f'  {elapsed:6.0f}s  docs {docs:,}/{want_docs:,}  with a parent {linked:,}/{want_linked:,}  '
              f'second parents {multi}/{want_multi}', flush=True)
        if docs == want_docs and linked == want_linked and multi == want_multi:
            print(f'indexed in {elapsed:.0f}s')
            return
        if elapsed > args.timeout:
            sys.exit('timed out waiting for pgsync')
        time.sleep(5)


def bench(args) -> None:
    nodes = build_tree(args.total)
    public = {n.id for n in nodes.values() if n.visibility == 'PUBLIC'}
    everything = set(nodes)
    api = args.api

    cases = [
        # name, path, admin?, expected total (None = not checked)
        ('baseline: all records', '/search?limit=20', False, None),
        ('catalog default (excludeSerialIssues)', '/search?limit=20&excludeSerialIssues=true', False, None),
        ('q=Lovćen, whole index', f'/search?limit=20&q={urllib.parse.quote("Lovćen")}', False, None),
        ('collection=root, reader', f'/search?limit=20&excludeSerialIssues=true&collection={PREFIX}root', False,
         len(expected_inside(nodes, f'{PREFIX}root', public))),
        ('collection=root, admin', f'/search?limit=20&collection={PREFIX}root', True,
         len(expected_inside(nodes, f'{PREFIX}root', everything))),
        ('collection=root + q=Lovćen, reader',
         f'/search?limit=20&collection={PREFIX}root&q={urllib.parse.quote("Lovćen")}', False, None),
        ('collection=l1-1 (one branch), reader', f'/search?limit=20&collection={PREFIX}l1-1', False,
         len(expected_inside(nodes, f'{PREFIX}l1-1', public))),
        ('collection=serial-0 (its issues), reader', f'/search?limit=20&collection={PREFIX}serial-0', False,
         len(expected_inside(nodes, f'{PREFIX}serial-0', public))),
        (f'collection=deep-0 ({DEEP_LEVELS} levels), reader', f'/search?limit=20&collection={PREFIX}deep-0', False,
         len(expected_inside(nodes, f'{PREFIX}deep-0', public))),
        ('children of root (direct only), reader', f'/search/{PREFIX}root/children?limit=20', False, None),
    ]

    print(f'\n{"case":44} {"total":>8} {"min":>7} {"median":>7} {"p95":>7} {"max":>7}  (ms, {args.runs} runs)')
    failures = []
    for name, path, as_admin, expected in cases:
        token = admin_token(args) if as_admin else None
        url = api + path
        status, body = http_json(url, token=token)
        if status != 200:
            failures.append(f'{name}: HTTP {status} {body}')
            print(f'{name:44} HTTP {status}')
            continue
        total = body.get('total')
        # pgsync may still be catching up on the last relations: give the totals a moment.
        deadline = time.time() + 60
        while expected is not None and total != expected and time.time() < deadline:
            time.sleep(2)
            total = http_json(url, token=token)[1].get('total')
        if expected is not None and total != expected:
            failures.append(f'{name}: total {total}, expected {expected}')
        for _ in range(args.warmup):
            http_json(url, token=token)
        times = []
        for _ in range(args.runs):
            t0 = time.perf_counter()
            http_json(url, token=token)
            times.append((time.perf_counter() - t0) * 1000)
        times.sort()
        p95 = times[min(len(times) - 1, int(round(0.95 * (len(times) - 1))))]
        mark = '' if expected is None else ('  ✓' if total == expected else f'  ✗ expected {expected}')
        print(f'{name:44} {total:>8,} {times[0]:7.1f} {statistics.median(times):7.1f} {p95:7.1f} {times[-1]:7.1f}{mark}')

    if failures:
        print('\nWRONG RESULTS:\n  ' + '\n  '.join(failures))
        sys.exit(1)
    print('\nevery checked total matches the rules')


def clean(args) -> None:
    started = time.time()
    psql(args, (
        'BEGIN;\n'
        f'ALTER TABLE item_relations DISABLE TRIGGER {COUNT_TRIGGER};\n'
        f"DELETE FROM item_relations WHERE \"parentId\" LIKE '{PREFIX}%' OR \"childId\" LIKE '{PREFIX}%';\n"
        f"DELETE FROM records WHERE id LIKE '{PREFIX}%';\n"
        f"DELETE FROM drafts WHERE id LIKE '{PREFIX}%';\n"
        f'ALTER TABLE item_relations ENABLE TRIGGER {COUNT_TRIGGER};\n'
        'COMMIT;\n'
    ))
    print(f'deleted from Postgres in {time.time() - started:.1f}s; waiting for the index to drop them…')
    while True:
        left = os_count(args, {'prefix': {'id': PREFIX}})
        if left == 0:
            print(f'index clean after {time.time() - started:.0f}s')
            return
        if time.time() - started > args.timeout:
            sys.exit(f'{left} bench documents still in OpenSearch after {args.timeout}s')
        print(f'  {time.time() - started:6.0f}s  {left:,} documents left', flush=True)
        time.sleep(5)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['seed', 'wait', 'bench', 'clean', 'all'])
    parser.add_argument('--total', type=int, default=50000, help='records to create (default 50000)')
    parser.add_argument('--runs', type=int, default=20, help='timed requests per case (default 20)')
    parser.add_argument('--warmup', type=int, default=3)
    parser.add_argument('--keep', action='store_true', help='`all`: do not clean up at the end')
    parser.add_argument('--timeout', type=int, default=1800, help='seconds to wait for pgsync (default 1800)')
    parser.add_argument('--api', default='http://localhost:3000/api')
    parser.add_argument('--opensearch', default='http://localhost:9200')
    parser.add_argument('--keycloak', default='http://localhost:8082/realms/nbcg/protocol/openid-connect/token')
    parser.add_argument('--admin-user', default='admin')
    parser.add_argument('--admin-password', default='admin')
    parser.add_argument('--db-container', default='nbcg-db-1')
    parser.add_argument('--db-user', default='nbcg')
    parser.add_argument('--db-name', default='nbcg')
    args = parser.parse_args()

    if args.command == 'seed':
        seed(args)
    elif args.command == 'wait':
        wait_indexed(args)
    elif args.command == 'bench':
        bench(args)
    elif args.command == 'clean':
        clean(args)
    else:
        seed(args)
        wait_indexed(args)
        try:
            bench(args)
        finally:
            if not args.keep:
                clean(args)


if __name__ == '__main__':
    main()
