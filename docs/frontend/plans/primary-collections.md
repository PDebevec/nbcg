# Primary collections on the home page + search inside a collection — web

## Status: TODO · backend ready on dev 2026-12-01 · W2 waits on the library

Backend side, design and measurements:
[backend/plans/collection-search.md](../../backend/plans/collection-search.md).
Every search param: [reference → Search](../../backend/reference.md#inside-a-collection-collection).

## Why

The library asked (2026-11) how to rename the home page's "Pretraga po temama"
themes, how to add more, and that clicking one (e.g. Njegoš) should show only
that theme's material, not the whole catalogue. Today the themes are the
hard-coded `THEMES` list in `pages/IndexPage.vue`: 7 tiles, labels from i18n
`index.thematic.*`, `picsum.photos` placeholder images, and every tile links
to plain `/catalog`.

The answer sent to the library (2026-12-01): **every theme tile is a primary
collection** (`collectionType` 1). The library creates and renames them in
the admin, and a tile opens the catalogue filtered to everything inside that
collection.

## What the backend now gives you (on dev)

### A primary collection needs only a name

- An item with `collectionType` 1 needs only a `title`, as a draft and to
  publish.
- The schema hides every other field for it except `collectionType` and
  `summaryNote`, which is the description. The editor already follows the
  schema, so there is **no editor work**: the editor shows title, collection
  type, visibility and description, and the rest folds into "Other fields".
- **The tile image** is any image uploaded to the collection, the same rule as
  everywhere else: `coverUrl()` in `utils/publicRecord.ts` takes the first
  `IMAGE` attachment.
- A primary collection appears on the public home page only when it is
  **published (RECORD) and `PUBLIC`**. Anonymous searches see nothing else.

### `GET /api/search?collection=<id>`: everything inside a collection

It returns everything inside the collection, at any depth, and combines with
every other param (`q`, `title`, `author`, filters, `sort`, `page`, `limit`,
`fields`):

| Inside the collection | Returned? |
|---|---|
| a subcollection the viewer can see | yes, and everything inside it |
| a subcollection the viewer cannot see (private for a reader, a draft) | no, and nothing below it |
| a serial | the serial yes, its issues no |
| when the collection searched **is** a serial | its issues yes |

- The collection itself is never one of the hits.
- 404 when the viewer cannot see the collection, or it does not exist.
- `excludeSerialIssues` is ignored while `collection` is set, so the catalog
  can keep sending it.
- **Changed:** `GET /api/search/:id/children` (direct children, used by
  `CollectionChildrenList`) now returns 404 when the viewer cannot see the
  parent, or it does not exist; before, it returned an empty list. A
  collection page already 404s on its own `getItem` first, so nothing visible
  changes.

### How fast it is (measured 2026-12-01, 50,000 records)

`backend/scripts/bench-collection-search.py` seeded 50,000 parent/child
records: 1,134 collections, 4 levels deep, a private branch, 5 serials with
1,000 issues each, items with several parents, and a 25-level chain. It
checked that every collection search returned exactly what the rules say
(all did), then timed each search 20 times.

| Search | Hits | Median | p95 |
|---|---:|---:|---:|
| plain search, whole index | 50,004 | 7 ms | 9 ms |
| catalog default (`excludeSerialIssues`) | 45,002 | 11 ms | 13 ms |
| **a whole primary collection** (4 levels, 1,000 subcollections) | 40,863 | **36 ms** | 40 ms |
| the same + `q=Lovćen` | 3,986 | 29 ms | 32 ms |
| one branch, 2 levels below | 4,610 | 17 ms | 20 ms |
| inside a serial | 1,000 | 8 ms | 9 ms |
| a 25-level chain (worst case) | 124 | 76 ms | 84 ms |

What that means for the web:

- **`collection=` is fine on every catalog request**: paging, sorting,
  changing filters. Nothing needs caching on the client.
- **The cost grows with how deep collections nest** (~3 ms per level), not
  with how many records they hold. A realistic library tree of 2–4 levels
  stays at 15–40 ms.
- **A count on each tile** (W1, optional) is affordable: one
  `collection=<id>&limit=1` request per tile, in parallel.
- The test data was deleted afterwards. The script repeats the whole run with
  `python3 backend/scripts/bench-collection-search.py all`.

## Work

### W1 — Theme tiles from primary collections

- **Load the tiles** with one call. Anonymous visitors get only public
  records, so the backend does the filtering:

  ```text
  GET /api/search?collectionType=1&type=records&limit=50
      &fields=metadata.title,metadata.summaryNote,file_attachments.id,file_attachments.fileType
  ```

- **Each tile shows:**
  - `metadata.title`;
  - `metadata.summaryNote` as the description, if there is one;
  - the image from `coverUrl(hit)`, or else one of the current tile colours
    picked by position.
- **The link** is `/catalog?collection=<id>`.
- **Any number of tiles:** the library will add some, so 3, 7 or 15 should all
  look intended. Hide the section when there are none.
- **Order:** there is no order field yet; sort by title (D1).
- **Optional count:** `GET /api/search?collection=<id>&limit=1&fields=id` per
  tile, in parallel, and show `total` (D2). The "N zapisa" text exists
  already: `index.records`, used by the material-type tiles, whose counts
  come from a suggest call instead.
- **Remove** `THEMES`, the `index.thematic.*` keys in `i18n/en-US` and
  `i18n/me`, and the `picsum.photos` URLs. The URLs are a
  [content-rights](../../shared/content-rights.md) finding.
- **Keep** `index.thematicTitle` / `thematicLead`. The lead currently says
  "Sedam kolekcija …" (seven); make it not name a number.

### W2 — Remove the material-type tiles (waits on the library)

The proposal to the library was to drop the "Pretraga po kolekcijama"
section: `COLLECTIONS` in `IndexPage.vue`, the Knjige / Novine / Časopisi …
tiles that link to `?materialType=`. Only the primary-collection tiles would
stay. Searching by material type remains in the hero's type select and the
catalog filters. **Do not remove it until the library confirms.**

### W3 — `collection` in the catalog

- **The param:**
  - `utils/catalogQuery.ts`: add `collection: string` to `CatalogQuery`,
    `EMPTY_CATALOG_QUERY`, parse and serialise;
  - `api/search.ts`: add `collection?: string` to `SearchParams`;
  - `pages/CatalogPage.vue`: send it with the rest. Keep
    `excludeSerialIssues: true`, because the backend ignores it here.
- **A header:** with a collection set, the page shows that collection as its
  header instead of the generic catalogue title: `getItem(id)` → title,
  `summaryNote`, `coverUrl`. Add a removable chip ("u zbirci: …") that clears
  the param. The customer reads this as "the page of that collection".
- **404:** if `getItem` or the search returns 404, the collection is gone or
  not public. Show a short message with a link to the whole catalogue instead
  of an empty list.
- **Paging, sort and the other filters keep `collection`;** "clear all
  filters" removes it too.

### W4 — if it comes to that: choosing a collection while searching

- **In the filter panel**, a collection facet in `CatalogFilterPanel.vue`:
  the primary collections from W1's call as a single choice that sets
  `collection`.
- **On a collection's page**, a "search in this collection" box in
  `RecordDetailPage.vue`, for any collection, not only primary ones. It
  links to `/catalog?collection=<id>&q=…`. The children list itself stays
  on `/children` (direct children, for browsing).

## Decisions

| # | Question | Recommendation |
|---|---|---|
| D1 | Tile order | By title for now. If the library wants to order the tiles by hand, the backend adds an order field. Ask them once they have created their collections |
| D2 | A count on each tile ("1.234 zapisa") | Yes, it is cheap (see the timings); hide it when it is 0 or while loading |
| D3 | The section title ("Pretraga po temama") | Keep it until the library answers; they were told it can be renamed, e.g. to "Zbirke" |

## Impact on the other side

| Web change | Needs from backend | Status there |
|---|---|---|
| W1 tiles | `collectionType=1` filter, `fields=` projection, `collection=` for counts | ready on dev |
| W2 drop material-type tiles | nothing | — |
| W3 catalog param + header | `?collection=`, `GET /search/:id` | ready on dev |
| W4 facet / search box | same calls | ready on dev |
| — | rule C (every published item needs a parent collection), if the library agrees, adds a new save-check error in the publish dialog | not built; waits on the library |
