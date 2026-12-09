# Theme (primary collection) in the catalogue — web

## Status: steps 1–5 done 2026-12-09 · optional backend items not started

Design: canvas "NBCG Public Redesign", page "Collections from real data",
board **CatalogTheme9** ("Theme in the catalogue (chosen)") with notes d15 and
d18. Earlier work: [primary-collections.md](primary-collections.md). Search
params: [reference → Search](../../backend/reference.md#inside-a-collection-collection).

## Goal

A theme stays the catalogue with `?collection=<themeId>`
(`pages/CatalogPage.vue`), but reads as the theme's own page: the theme sits in
the navy search band, search is scoped to it, and its child collections and
serials show as cards above the results. **No backend changes**: everything
below uses params and endpoints that exist today. Backend ideas are listed at
the end as optional.

## What the backend gives us today (and its limits)

- `collection=<id>` returns everything inside the collection at any depth.
  A serial (`collectionType` 4) inside it is **one hit; its issues are not
  returned**. Subcollections are hits themselves.
- `collection=<serial>` returns that serial's issues, so full-text search over
  a newspaper works on the serial itself.
- `/search/:id/children` (`getChildren` in `api/search.ts`) returns direct
  children with `collectionType` and `childrenInRecords`.
- `collectionType=0` leaves collections and serials out of the hits.
- No facets, so no counts next to filters.

## Decisions

1. **Counts mean what search returns.**
   - The band does not show a total. It shows the theme's makeup, counted from
     its children: "2 newspapers · 3 collections · 6 single items".
   - The only total is above the results ("1,094 results").
   - A serial card says "2,318 issues" (`childrenInRecords`), not "items", so
     nobody adds the numbers up.
2. **Full-text search inside a theme with serials.**
   - Search inside a theme does not reach serial issues, and the issues are
     where the scanned text is.
   - When `fullText` is on and the theme has serials, show a note above the
     results: "Newspaper text is searched on the newspaper itself: Glas
     Crnogorca →, Cetinjski vjesnik →".
   - Each link opens `?collection=<serial>&q=<q>&fullText=1`.
3. **Subcollections in the results.**
   - While browsing (no `q`), send `collectionType=0`: the cards above the
     results already show the collections and serials.
   - While searching, do not send it, so a search for "Glas" finds the serial.
4. **Inside card click.**
   - Links to `?collection=<child>` (the same view) for now.
   - Switch the link to the collection or serial page once those pages exist
     in Vue.
5. **`?collection=` on a non-primary collection.**
   - Same band, with the kicker taken from `collectionType`: Theme (1) /
     Collection (3) / Newspaper (4).
   - No Inside cards on a serial.
   - Redirect to the dedicated pages once they exist.
6. **Browsing vs searching** depends only on `q`. With no `q`, the cards show;
   filters do not hide them.
7. **Drop the "Only in: <theme>" chip** (d18, point 4). The URL rule stays
   clean: `collection` present = theme, absent = normal catalogue. The way
   back is the browser's Back.
8. **"Search the whole catalogue instead"** keeps `q` and `fullText` and drops
   everything else (d18, point 2).
9. **The "Only N in this theme" hint.**
   - Only when `q` is set and N < 20.
   - One extra request for the total, without `collection`: `limit=1`, same
     `q`/`fullText`.
   - Text: "Only N in this theme. The whole catalogue has M results for
     "q". Show all M →".
10. **Filters stay as they are**:
    - material type, period (ERAS), language, author and publisher;
    - the "Collection" group (any / only collections / single items) is
      hidden inside a theme, because point 3 already covers it.
11. **Image.**
    - The cover comes from `coverUrl()` (THUMBNAIL, else the first IMAGE).
    - With no image, the text takes the full band width.
    - On phones, the image is hidden.

## Steps

1. **Theme band** in `CatalogPage.vue`.
   - When `collectionHit` is set, the navy band carries:
     - the breadcrumb (Home / Catalogue / title);
     - the kicker by `collectionType`;
     - the title and `summaryNote`;
     - the image;
     - the makeup line.
   - The search input placeholder becomes "Search in <title>".
   - Under the form goes "Searching only in this theme. Search the whole
     catalogue instead →".
   - The `.cat-coll` header and the breadcrumb leave the results column.
2. **Inside cards**: new `components/catalog/CatalogThemeContents.vue`.
   - Calls `getChildren(themeId)`.
   - Shows children with `collectionType` 3/4 as cards: title, a colour edge
     for serial or collection, "N items" or "N issues".
   - Emits the makeup counts for the band (type 0 children = single items).
   - Shown only while browsing; on phones, a horizontal scroll row.
3. **CatalogPage logic.**
   - `clearAll` keeps `collection`.
   - The `chipCollection` active-filter chip goes.
   - Send `collectionType=0` while browsing inside a collection.
   - Hide the Collection filter group inside a collection (a prop on
     `CatalogFilterPanel`).
   - The results heading reads "Everything in this theme" while browsing and
     "Results for "q"" while searching.
4. **Hints above the results**: the "Only N…" hint (decision 9) and the
   newspaper full-text note (decision 2).
5. **i18n** (me + en) for every new string. Then the mobile layout.

## Optional, later (backend)

- **`includeSerialIssues=true` on `collection=`.**
  - The walk would also take in the issues of serials inside the collection,
    so a full-text search in a theme reaches the newspapers.
  - It is one branch in `resolveCollectionScope` (`search.service.ts`).
  - Decision 2's note would then go, and the band could show a real total.
- **Facet counts** (aggregations on material type, language, period). They
  would bring counts next to the filters and could replace the separate
  "whole catalogue" count request.
- **One request for the makeup line**: counts of a collection's children by
  `collectionType`, instead of reading every child from `/children`. This only
  matters if a theme ever has many direct children.
