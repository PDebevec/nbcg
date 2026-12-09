# Collection and serial pages — web

## Status: steps 0–7 done 2026-12-09 · remaining optional backend items not started

Step 0 result:
- `issue.date` is required on a published issue (`YYYY[-MM[-DD]]`, indexed as
  a keyword).
- `publication.year` is optional on an issue.

So the year view uses a new backend filter, `issueYearFrom` / `issueYearTo`,
on `metadata.issue.date` (`filter-fields.ts`; the end takes in the whole
year).

The serial page shows the years from the first to the last issue online,
taken from the first and last issue by `sort=issueDate`. It does not use
`publicationDate1–2`.

Every collection page, the serial page included, has "Back to results", as on
the record page.

Design: canvas "NBCG Public Redesign", page "Collections from real data":
**CollectionPage** (collection, `collectionType` 3) and **Serial16** (serial,
`collectionType` 4, ANNO-style). The theme (primary collection) is done in
[theme-in-catalog.md](theme-in-catalog.md). Search params:
[reference → Search](../../backend/reference.md#inside-a-collection-collection).
Earlier prototype: [collection-views.md](collection-views.md).

## Goal

Today a collection or serial opens `RecordDetailPage` at `/catalog/:id` with an
"About" card and `CollectionChildrenList`. Replace that with the two designed
pages.

**No backend changes**: everything uses params and endpoints that exist today.
Backend ideas are listed at the end as optional.

## Decisions

### Both pages

1. **Same URL.**
   - Both pages stay at `/catalog/:id`.
   - `RecordDetailPage` renders `CollectionView` for `collectionType` 3 (and
     any other collection type except 1 and 4) and `SerialView` for 4.
   - Links that exist today keep working.
2. **Theme cards link to the page.**
   - `CatalogThemeContents` cards link to `/catalog/:id` instead of
     `?collection=<child>`.
   - `?collection=<collection or serial>` stays a catalogue search, with no
     redirect: the serial full-text links and the "Show all" hint rely on it.
3. **Breadcrumb**: Home / parent / title.
   - The parent is the first visible one in `parent_relations`, loaded with
     one `getItem`.
   - If there is no parent, or it is not visible, the breadcrumb is
     Home / Catalogue / title.

### Collection page

4. **Header.**
   - Cover from `coverUrl()`, with a placeholder when there is none.
   - Chips:
     - "Collection", plus a chip for `materialType`;
     - the item count;
     - "N sub-collections";
     - the languages;
     - `extent`.
   - Title, subtitle, responsibility, place and `publicationDate1–2`.
   - Copy link and Cite. Cite copies a citation in the same form as the
     record page's.
5. **Item count** = everything inside, sub-collections included:
   `?collection=<id>&collectionType=0&limit=1`. This is not `childrenInRecords`,
   which counts direct children only.
6. **About**.
   - Left: `summaryNote` and `notes`.
   - Right, a facts list (`dl`): Creator, Dates, Place, Languages, Extent,
     Keywords, Part of (the parent), COBISS ID.
   - A row is left out when it has no value.
   - Keywords are links to `/catalog?q=<keyword>`, a plain text search: there
     is no keyword filter.
7. **Sub-collections**: direct children with `collectionType` > 0, from
   `listChildren`.
   - Shown as tiles with the name, "N items" and years.
   - The first 9, then "Show all".
   - The section is hidden when there are none.
8. **Items: one shared component for searching inside a collection.**
   - Search, the full-text switch, filters, grid or list, and pagination
     move out of `CatalogPage` into a component used by both the catalogue
     and the collection page. There is no second implementation.
   - On the collection page, the filters sit in a row above the grid (as
     designed), as Quasar selects.
   - Years are From–To inputs (4 digits) as designed, in the catalogue too:
     they replace the ERAS checkboxes.
   - State lives in the page URL (`/catalog/:id?q=…&page=…`), so Back works.
   - `collectionType=0`, so sub-collections are not listed as items.
   - Filter options are the whole catalogue's (no facets), so no counts are
     shown in the selects.
   - Sort: Relevance / Recently added (`newest` = `createdAt`).
   - Cards: the catalogue's cards, with "Not yet scanned" from `hasNoFiles`.

### Serial page

9. **Header.**
   - Front page, "Serial" and `materialType` chips, title, subtitle,
     publisher and place, `publicationDate1–2`.
   - The front page image: the serial's own `coverUrl()`, else the last
     issue's cover (one request), else an icon.
10. **Search this newspaper.**
    - A small form in the header, with "Search the text of the pages" on by
      default.
    - Submitting opens `/catalog?collection=<serial>&q=…&fullText=1`, which
      already shows the serial in the band with "All issues". There are no
      results on the serial page itself.
11. **Years.**
    - Every year from `publicationDate1` to `publicationDate2` (or to the
      latest issue's year when `publicationDate2` is open), in a table with
      one row per decade.
    - We cannot know which years have issues without an aggregation, so the
      heading is "Years", not "Years with issues online".
    - A year with no issues shows "No issues of Y are online".
12. **Default year**: the latest issue's year.
    - Get it with `sort=issueDate`, `limit=1` and `page=total`; there is no
      descending sort.
    - The chosen year is in the URL (`?year=1900`).
13. **The year's issues.**
    - `collection=<serial>&yearFrom=Y&yearTo=Y&sort=issueDate`, 100 per
      request. A daily paper takes several requests; load the year's pages
      one after another.
    - **Check first (step 0):** the year filter reads
      `metadata.publication.year`, not `issue.date`. Confirm on dev data that
      issues carry the issue's year there. If they do not, the year view needs
      the optional backend item below.
14. **Calendar.** Twelve month calendars in 4 columns. A day with an issue is
    navy and links to `/catalog/:issueId`.
    - Two or more issues on the same day: the cell shows the day; a click
      opens a small menu listing them (br. N, title).
    - `issue.date` with only year and month: listed under that month's
      calendar ("Day not given: br. N").
    - `issue.date` with only a year, or empty: "Date not given" under the
      calendars.
15. **Year heading.**
    - `Y · God. <issue.volume> · N issues`, with N counted from the loaded
      issues.
    - If the volume changes within the year: "God. 28–29".
    - The heading has Previous / Next year buttons.
16. **About this newspaper**: `summaryNote`, `numberingAndDates`, `notes`,
    ISSN and COBISS ID. Each is shown only when it has a value.

### Mobile

17. **Collection page.**
    - Header: the cover sits above the text, smaller.
    - About and the facts list stack.
    - Sub-collection tiles: 1 column.
    - The filter row wraps.
18. **Serial page.**
    - The decade table wraps to 5 columns per row.
    - Calendars: 2 columns, 1 under 400px.
    - Day cells stay at least 36px.

## Steps

0. **Check the issue year on dev data** (decision 13). Report before building
   the year view.
1. **Split `RecordDetailPage`**: `CollectionView` and `SerialView` for
   collections. The breadcrumb comes from the parent (decision 3).
2. **Shared search component**, decision 8.
   - Extract from `CatalogPage`: the search state in the URL, the fetch,
     filters, grid / list and pagination.
   - `CatalogPage` uses it unchanged in behaviour.
3. **CollectionView**: the header, item count, About and facts, sub-collections
   and the items section with the shared component.
4. **SerialView**:
   - the header and search form;
   - the years table and the default year;
   - loading a year's issues;
   - the month calendars with the same-day menu and undated issues;
   - the year heading;
   - About.
5. **Theme cards** link to `/catalog/:id` (decision 2).
6. **i18n** (me + en) for every new string, then the mobile layout.
7. **Remove** what the new views replace in `RecordDetailPage`
   (`CollectionChildrenList`, if nothing else uses it).

## Optional, later (backend)

- **Issue counts per year** for a serial (a `terms` aggregation on the issue
  year).
  - It would show only years with issues, with their counts, and give the
    default year without the last-page trick.
- **`sort=issueDateDesc`** for the latest issue and the front page image in one
  request.
- **Facets** for the collection's filters: show only the material types and
  languages present in the collection, with counts.
- **Citation** endpoint or format, for a Cite button on the record,
  collection and serial pages.
