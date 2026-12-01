# Primary collections and search inside a collection

## Status: A + B BUILT 2026-12-01 (dev: unit tests and API suite pass, measured on 50k records) · web side of B TODO · C waits on the library

The library asked how the home page "themes" work (2026-11). The answer sent
to them: the home tiles become **primary collections** (`collectionType` 1),
and clicking a tile searches everything inside that collection. This plan
covers the backend: what a primary collection needs (A), the search inside a
collection (B), and the rule that every published item has a parent (C, still
to be confirmed by the library).

## A — A primary collection needs only a name (agreed 2026-12-01)

Today every item, including a draft, needs a `materialType`:
`record-fields.ts` declares it `required: true` with no exception. No other
required field applies to a primary collection:

- `extent` is required only when `collectionType` is 0;
- the map scale is required only for maps (`recordType` e/f), which is never
  true without a material type;
- `issue` is required only under a serial.

**Built 2026-12-01:**

- **Hidden, hence not required.** `HIDE_FOR_PRIMARY`
  (`{ when: { ref: 'collectionType', eq: 1 }, set: { visible: false } }`) is
  the **last** rule of every field except `title`, `collectionType` and
  `summaryNote` (the description). It is added by a map at the end of
  `record-fields.ts`, so a new field gets it automatically.
  `evaluateField` never requires a hidden field, so hiding `materialType` is
  what lifts its requirement; no separate `required: false` rule was needed. A
  hidden object hides its sub-fields too. The image is a file with role
  `THUMBNAIL`, which already exists.
- **Clients:** the web editor and the archive app evaluate the schema's rules,
  so neither needed a code change. The web editor moves the hidden fields into
  its folded "Other fields" panel (still fillable, values kept). The web's two
  texts saying a draft always needs a material type (`readiness.draftTail`,
  `toDraftHelp`, en + cnr) now add "(a primary collection only a title)".
- **Tests:**
  - `metadata-validator.service.spec.ts`: a primary collection passes with
    only a title as DRAFT and as RECORD, and a type-3 collection still needs
    its material type;
  - `self-check.spec.ts`: a primary collection shows exactly title, collection
    type and description;
  - `api-test-suite.sh` §19j.

## B — `collection` filter on `/api/search`

### What it must return

`GET /api/search?collection=<id>` returns everything inside the collection,
at any depth, combined with every other param (`q`, filters, sort, paging,
`type`). The rules, as agreed 2026-12-01:

| Inside the searched collection | Shown? |
|---|---|
| a visible subcollection | yes, and everything inside it, recursively |
| a subcollection **the viewer cannot see** (draft for a reader, `PRIVATE` / `HIDDEN` beyond their scopes) | **no, and nothing below it** |
| a serial collection (`collectionType` 4) | the serial itself yes, **its issues no** |
| when the searched collection **is** the serial | its issues yes |

- **Multiple parents.** An item can have several parents (`item_relations`
  has a composite key), so an item is shown if **at least one path** from
  the searched collection reaches it through visible, non-serial
  collections. A record that sits both in a hidden subcollection and in a
  visible one is shown, because of the visible path. An issue also linked
  directly into the collection is shown, because the direct link is a path.
- **Unchanged:** the normal search (no `collection`) keeps today's behaviour
  and shows items under hidden collections too, as agreed. So does
  `GET /search/:id/children`, which lists direct children for browsing a
  collection page.
- **The searched collection itself:** not visible to the viewer → 404 (the
  "404, not 403" rule). It is never one of its own hits.

### How: resolve the scope, then filter on the parent

The search already filters on parents: the index holds each item's parent ids
(`parent_relations.parentId`, a keyword array synced by pgsync), and
`excludeSerialIssues` already works by collecting ids and filtering on them.
The new filter follows the same pattern:

1. **Root.** Fetch the collection by id, then apply the same visibility check
   as `getById`: not visible → 404. If it is a serial, the scope is just
   `[root]` (its direct children = its issues). Go to step 3.
2. **Walk down, one level per query.** `scope = {root}`, `frontier = [root]`.
   For each level, one OpenSearch query in filter context (no scoring):

   ```jsonc
   { "size": 10000, "_source": false,
     "query": { "bool": {
       "filter": [
         { "terms": { "parent_relations.parentId": frontier } },
         { "range": { "metadata.collectionType": { "gt": 0 } } },
         visibilityClause            // the viewer's, for type=all
       ],
       "must_not": [ { "term": { "metadata.collectionType": 4 } } ]
   } } }
   ```

   The query returns only the collections to expand. Hidden ones never come
   back, so their subtrees are never entered; serials are left out, so their
   issues are never reached. Add the new ids to `scope`; they become the next
   `frontier`. Stop when a level returns nothing.
3. **Search.** The normal search query, plus one filter:
   `{ "terms": { "parent_relations.parentId": [...scope] } }`.
   - A hidden subcollection: its parent is in `scope`, but the visibility
     clause drops it.
   - Its children: their parent is not in `scope`, so they are left out
     (unless another path reaches them).
   - A serial: its parent is in `scope`, so it is shown. Its issues: their
     parent (the serial) is not in `scope`, so they are left out.

   The rules in the table fall out without any special case in the main
   query.

Details:

- **Walk with what the viewer can see, not with `type`.** The walk uses
  `type=all` within the viewer's visibility. `type` filters only the hits.
  Staff searching `type=records` therefore still reach the records inside a
  draft subcollection they can see.
- **Only collections are expanded.** `relations.connect` accepts any item as
  a parent (it checks only self-links, existence and cycles), so in theory a
  `collectionType` 0 item can have children. The walk does not descend into
  such items, otherwise the frontier would include every leaf record. If
  that matters, `connect` could require a parent with `collectionType > 0`
  (decision D2).
- **Guards.** Keep a visited set: cycles are rejected on connect, but this
  costs nothing. Cap the depth at 32, and fail loudly if a level returns
  10,000 collections (the `from + size` window) instead of silently
  truncating.
- **Where the code goes.** A `resolveCollectionScope(id, principal)` in
  `search.service.ts`, called by `search()` when `dto.collection` is set.
  `collection?: string` goes on `SearchQueryDto`. It is not a
  `FILTER_FIELDS` entry, because it needs async work before the clause can
  be built, the same as `excludeSerialIssues`.
- **Pre-existing gap (fix while here).** `getChildren` never checks that the
  parent is visible: `GET /search/<hidden collection id>/children` lists the
  hidden collection's visible children. Step 1's check (404) belongs there
  too. Low impact: it needs a known id, and the collection page itself
  already 404s.

### How expensive it is

#### Measured 2026-12-01: 50,000 records

`backend/scripts/bench-collection-search.py all` (repeatable) does four steps:

1. Seeds 50,000 records and 53,698 relations straight into Postgres: 1,134
   collections, 4 levels, a private branch, 5 serials with 1,000 issues each,
   items with several parents, and a separate 25-level chain.
2. Waits for pgsync.
3. Checks every collection total against an independent model of the rules
   (all matched), then times each case.
4. Deletes everything again.

Run on dev: API in WSL, OpenSearch in Docker Desktop, 20 runs after 3
warm-ups.

| Case | Hits | Median | p95 |
|---|---:|---:|---:|
| plain search, whole index | 50,004 | 7 ms | 9 ms |
| catalog default (`excludeSerialIssues`) | 45,002 | 11 ms | 13 ms |
| `q=Lovćen`, whole index | 4,376 | 9 ms | 11 ms |
| **`collection=` root, reader** (4 levels, 1,000 collections in the scope) | 40,863 | **36 ms** | 40 ms |
| `collection=` root, admin | 44,874 | 34 ms | 41 ms |
| `collection=` root + `q=Lovćen` | 3,986 | 29 ms | 32 ms |
| `collection=` one branch (2 levels below) | 4,610 | 17 ms | 20 ms |
| `collection=` a serial (no walk) | 1,000 | 8 ms | 9 ms |
| `collection=` the 25-level chain | 124 | 76 ms | 84 ms |
| `/children` of the root (direct only) | 3,773 | 12 ms | 15 ms |

- **Where the time goes:** round trips, not OpenSearch work. Each walk query
  takes ~1 ms inside OpenSearch (`took`) but ~4 ms per round trip from the API
  to OpenSearch on this setup (the 900-id level, with its bigger reply,
  ~8 ms). The final `terms` filter with 1,000 collection ids costs no more
  than a plain search: ~1 ms.
- **The root search:** 6 round trips, the root lookup plus 4 levels plus the
  search itself, so ~30 ms over the plain search. The 25-level chain:
  ~2.8 ms per level.
- **Indexing:** pgsync indexed the 50,000 records and their relations in
  ~10 s. The seed (COPY) takes 2.6 s; deleting takes 2 s plus ~17 s for the
  index to drop the documents.
- **Production** should be no slower: the API and OpenSearch share a Docker
  network there, instead of WSL → Docker Desktop port forwarding.

**If it ever needs to be faster**, both of these remove the depth cost:

- **Cache the resolved scope** for ~30 s, keyed by collection + the viewer's
  visibility filter. Paging and re-sorting then skip the walk.
- **Walk in memory:** fetch every visible non-serial collection with its
  parents in one query, then walk in memory. That is 1 round trip at any
  depth, but it reads every collection on every search.

Neither is needed at 36 ms.

#### Estimate before measuring (kept for comparison)

These came from the query shapes, before Docker was reachable. They were low
for deep trees because they did not count the round-trip cost.

| Step | Work | Cost (order of magnitude) |
|---|---|---|
| root lookup | one `GET` by id | ~1–3 ms |
| walk | one filter-only query per nesting level below the collection: a `terms` lookup on a keyword field over records + drafts, returning only the ids of non-serial collections | ~2–5 ms per level; a realistic tree is 1–4 levels deep |
| main search | today's query plus one `terms` filter holding only the collection ids in the scope (tens to hundreds) | negligible next to the text query; filters are cached by the node query cache |
| Postgres | none | 0 |
| memory | a set of collection ids | negligible |

- **Total:** about **5–20 ms extra** per search that uses `collection`, and
  nothing for any other search.
- **Comparison:** `excludeSerialIssues` already pays an extra lookup of up to
  1,000 serial ids on every catalog search, so this is the same order of cost
  as something already accepted.
- **Grows with the depth of nesting, not with the number of items.** A
  primary collection holding 100,000 records costs the same to resolve as one
  holding 10, if the collections are nested the same way. Issues and records
  are never fetched during the walk.
- **Limits that cannot realistically be hit:**
  - `terms` takes up to 65,536 values (`index.max_terms_count`), and the
    scope holds collections only;
  - one level returns at most 10,000 collections (guarded above).
- **Freshness:** a newly linked item appears after pgsync syncs it, a few
  seconds; the same as everything else in search.
- **If it ever gets slow:** cache the resolved scope for ~30 s, keyed by
  collection id plus the viewer's visibility filter (only a handful of
  distinct combinations exist: anonymous, reader, cataloguer, staff). Not
  needed now.

### Why not store every item's ancestors in the index

The alternative is an `ancestorIds` array per document, from a closure table
kept up to date on every connect / disconnect, synced by pgsync. A collection
search would then be a single query. Rejected for now:

- **The hidden-subcollection rule depends on who is looking.** Ancestors are
  stored once, for everyone. "Not through a collection *this viewer* cannot
  see" cannot be read from a flat ancestor list. With multiple parents,
  `must_not ancestorIds ∈ hidden` wrongly drops items that also have a
  visible path. It would need paths stored per visibility level, or a
  subtree reindex whenever a collection's visibility changes.
- **It costs a table, a pgsync change, a reindex on every environment and
  the upkeep**, to save a few milliseconds.
- **It would earn its place for counts:** for example, "N items" on every
  home tile in one aggregation. Even then the per-viewer rule makes it
  awkward. With the walk, the tiles can use one count request per tile, or
  a `filters` aggregation with one resolved scope per primary collection.

### Built 2026-12-01

As designed above, with three details:

- **Root and parent check with one query.** `findVisible` runs an `ids`
  query with the caller's visibility clause and `_source:
  metadata.collectionType`, so "visible" means exactly what the search means.
  It replaces a `getById` plus a separate status check.
- **`collection` is trimmed;** blank means no filter.
- **`getChildren` returns 404 for an unknown id too;** it used to return an
  empty list.

The web side is not built: home tiles linking to `/catalog?collection=<id>`,
`collection` in `catalogQuery.ts`, and the collection header on the catalog.
Task for the web, with the speed results:
[frontend/plans/primary-collections.md](../../frontend/plans/primary-collections.md).

### Tests

- **Unit**, `resolveCollectionScope` against a stubbed OpenSearch, one tree:
  - X → C1 (public) → records;
  - X → H (private) → C2 → records;
  - X → S (serial) → issues;
  - one record both under H and C1;
  - one issue also linked directly to X.

  Check anonymous vs staff scopes, a serial as the root, the depth cap, and
  the 10,000 guard.
  Built as `search.collection.spec.ts`. Its fake index evaluates the clauses
  the service sends, so the tests check which items come back, plus the
  number of queries.
- **`backend/test/api-test-suite.sh`**, §5c and §19j (pass 2026-12-01; the
  whole suite: 734 passed, 0 failed):
  - anonymous vs admin on the same `collection` get different totals (the
    private subtree);
  - a serial's issues are absent from the parent's search but present with
    `collection=<serial>`;
  - a hidden collection as the root → 404;
  - `collection` combined with `q` and `materialType`;
  - `getChildren` of a hidden collection → 404 (the gap above).

## C — Every published item needs a parent (waits on the library)

Proposed to the library 2026-12-01: every published record and collection
except primary collections must have a parent collection, so everything sits
under some primary collection. Drafts may have none. Open points if they
agree:

- **Where to check:** on publish (a transition to RECORD, or `POST /items` as
  RECORD), and on disconnecting the last parent of a record. Disconnecting
  is a relation write, which already runs the save check.
- **The COBISS import** can create RECORDs directly and skips the save check
  on purpose. Either the import asks for a parent collection, or it may
  import only as DRAFT once this rule exists. Decision D3.
- **A primary collection may not have a parent:** `connect` rejects one as a
  child.

## Decisions

| # | Question | Recommendation |
|---|---|---|
| D1 | Param name | `collection` (what the web puts in the catalog URL: `/catalog?collection=<id>`) |
| D2 | Should `connect` require the parent to be a collection (`collectionType > 0`)? | Yes, so the walk's "only collections are expanded" never hides anything; check first that no test data relies on it |
| D3 | COBISS import under rule C | Import as DRAFT only, and the cataloguer picks the collection before publishing, rather than a parent picker in the import |

## Impact on the other side

| Backend change | Web | Archive app |
|---|---|---|
| A: `materialType` not required, and other fields hidden, for a primary collection | the editor follows the schema rules; one message text changes | follows the schema rules; nothing to do unless it hard-codes `materialType` as required (check) |
| B: `?collection=` on `/api/search` | home tiles link to `/catalog?collection=<id>`; the catalog keeps the param in `catalogQuery.ts`, sends it, and shows the collection's name, description and image as the page header | none |
| B: `getChildren` 404 for a hidden parent | the collection page already 404s first, so no visible change | none |
| C: parent required to publish | the publish dialog shows the new save-check error; a collection picker in the editor helps | its editor already handles save-check errors; its import flow depends on D3 |
