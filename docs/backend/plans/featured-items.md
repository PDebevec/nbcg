# Featured items on the portal home

## Status: TODO (agreed 2026-12-09)

Web side: [frontend/plans/featured-items.md](../../frontend/plans/featured-items.md).
Designs: admin canvas, artboard "Featured materials"; public canvas, artboard
"Home + Featured (chosen): gallery wall".

## What

People who can publish pick up to **8** records and put them in order. The
portal home shows the first 4 that the visitor can see, and "All featured
items" opens the catalogue with all of them, in that order.

## Decisions (2026-12-09)

| # | Question | Decision |
|---|---|---|
| D1 | How many | Up to 8 are stored. The home shows the first 4 that are public; the catalogue shows all of them |
| D2 | Who edits | Whoever can publish: `records:manage` **and** `drafts:manage` (the same rule as a transition) |
| D3 | What can be featured | Any record except a primary collection (`collectionType` 1). Collections (3) and serials (4) are allowed. Drafts are not |
| D4 | Curator note | None |
| D5 | Image | The existing cover rule: `THUMBNAIL`, else the first image, else the type icon. Nothing to build here |
| D6 | Storage | Its own table, and one `PUT` that replaces the whole list (the admin page saves with Save / Discard) |
| D8 | Empty list | The home hides the section. Nothing to build here |

## B1 — Table

```prisma
model FeaturedItem {
  recordId       String   @id
  record         Record   @relation(fields: [recordId], references: [id], onDelete: Cascade)
  position       Int      // 0-based, unique
  featuredAt     DateTime @default(now()) @db.Timestamptz(3)
  featuredById   String
  /// Snapshot — same rule as Draft.createdByName.
  featuredByName String

  @@unique([position])
  @@map("featured_items")
}
```

- `onDelete: Cascade`: when the record is deleted **or returned to draft**,
  the record row goes away and so does its place. Moving a record to draft
  takes it off the list, and publishing it again does not put it back. This is
  intended.
- A record that becomes `PRIVATE` or `HIDDEN` keeps its place. Anonymous
  searches cannot see it, so the portal skips it, and the admin page shows it
  with a warning.
- `featuredAt` and `featuredBy*` are kept for an item that stays on the list
  through a save, even if it moves. A new item gets now and the caller.

## B2 — Admin endpoints

Both need `records:manage` and `drafts:manage` (403 otherwise).

### `GET /api/featured`

The whole list in order, private items included:

```json
{
  "items": [
    {
      "id": "…",
      "position": 0,
      "featuredAt": "2026-11-03T10:12:00Z",
      "featuredByName": "Ana Vuković",
      "visibilityStatus": "PUBLIC",
      "metadata": { "title": "…", "materialType": { … }, "collectionType": 0, "firstResponsibility": "…", "publicationDate1": "…", "cobissId": "…" }
    }
  ],
  "max": 8
}
```

`metadata` is a short projection, only what the admin row shows.

### `PUT /api/featured`

Body `{ "itemIds": ["…", "…"] }` replaces the whole list in one transaction.
The order of the array is the order on the portal. The response is the same as
`GET`.

**400 `FEATURED_INVALID`**, with the offending id and a reason per item:

| Reason | When |
|---|---|
| `TOO_MANY` | more than 8 ids |
| `DUPLICATE` | an id appears twice |
| `NOT_FOUND` | not a record (unknown id, or a draft) |
| `PRIMARY_COLLECTION` | `collectionType` 1 |
| `NOT_PUBLIC` | **newly added** and not `PUBLIC`. One already on the list that has gone private may stay |

Concurrency: the last save wins. Only a few people edit this list, and the page
always replaces the whole of it.

## B3 — `GET /api/search?featured=true`

- **Filter:** read the ids from `featured_items` in `position` order and add a
  `terms` filter on `id`. Everything else works as usual. Visibility in
  particular is unchanged: an anonymous visitor gets only `PUBLIC` records, and
  that is what skips private ones on the portal.
- **Order:** when `featured` is set and `sort` is absent or `relevance`, the
  hits come back in `position` order. The list has at most 8 entries, so they
  fit in one page and can be sorted in memory after the query. An explicit
  `sort` (`newest`, `title`, …) still applies.
- **Empty list:** `total: 0`, no query to the engine.
- `featured` goes into the filter allowlist, and into
  [reference → Search](../reference.md#search).

No index change and no reindex: membership is read from Postgres on every
request (8 ids at most).

## Tests

- `featured.service.spec.ts`:
  - `PUT` validation, with each reason in the table above;
  - `featuredAt` and `featuredBy` kept across a reorder;
  - a private item already on the list stays;
  - a record returned to draft drops off (cascade).
- `search.service.spec.ts`: `featured=true` adds the `terms` filter and orders
  by position; an explicit `sort` wins.
- `api-test-suite.sh`, a new section:
  - 403 without both scopes;
  - set 5 items, of which 1 private: anonymous `?featured=true` returns the
    other 4 in order.

## Impact on the other side

| Backend change | Web | Archive app |
|---|---|---|
| `GET` / `PUT /api/featured` | the admin page "Featured" | nothing |
| `?featured=true` on search | home section, catalogue `?featured=1` | nothing |
| returning a record to draft takes it off the list | nothing to do; worth one line in the return-to-draft dialog (optional) | nothing |
