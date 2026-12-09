# Featured items: admin page + home section — web

## Status: TODO (agreed 2026-12-09) · needs the backend first

Backend side, endpoints and decisions:
[backend/plans/featured-items.md](../../backend/plans/featured-items.md).
Designs:

- admin canvas, artboard "Featured materials" (note s11);
- public canvas, artboard "Home + Featured (chosen): gallery wall".

Up to 8 records in a chosen order. The home shows the first 4 public ones, and
"All featured items" opens the catalogue with all of them.

## Who sees what

- Edit (admin page, nav item, the "Manage featured items" link on the home):
  only someone who can publish. In the web that is `canTransition` from
  `useAuthz` (`records:manage` and `drafts:manage`). Route `meta.scopes`:
  both scopes.
- The home section and the catalogue view: everyone.

## W1 — Admin page `/admin/featured`

- **Nav:** "Featured" / "Izdvojeno" in `AdminLayout.vue`, under Catalogue after
  Records, star icon (`o_star`), only for `canTransition`.
- **Header:**
  - eyebrow "Catalogue", title, caption "Shown on the portal home page in this
    order · n of 8 places used";
  - actions: "View on portal" (`/`), Discard, Save;
  - an "n unsaved changes" marker while the list differs from the last load.
- **Left card, "On the portal"** (`GET /api/featured`). One row per item:
  - the number (1–8);
  - the type icon (`materialTypeIcon`);
  - the title, linking to the editor;
  - author · year · COBISS ID;
  - "Featured {relative date} by {name}".
- **Row actions:** up / down (`q-btn` flat round, disabled at the ends,
  `aria-label` naming the item) and remove.
  - **No drag in this round** (D7): arrows only, which also work from the
    keyboard.
- **Row states:**
  - new and unsaved → "New · unsaved" badge;
  - moved → "Moved from n";
  - `visibilityStatus` ≠ `PUBLIC` → "Private" badge and the warning "Not
    shown on the portal while it is private. Its place is skipped.";
  - free places → dashed rows up to 8.
- **Right card, "Add materials":**
  - search box, debounced, calling `searchItems` with `type=records`,
    `collectionType=0,3,4` (no primary collections), the typed `q`, and
    `limit=20`;
  - material-type chips (All, plus the types that occur);
  - each hit shows title, type · year · visibility, and one of:
    - "Place n" if already on the list;
    - "Not public" with a tooltip "Make the record public first, in the
      editor" if not `PUBLIC`;
    - the Add button otherwise.
  - Add is disabled at 8.
- **Save:** `PUT /api/featured { itemIds }`.
  - On 400 `FEATURED_INVALID`, mark the offending rows with the reason and keep
    the unsaved list.
  - Leaving the page with unsaved changes asks, like the editor does (A1
    dialog).
- **i18n:** `admin.featured.*` in `en-US` and `me`.
- **Components:** Quasar throughout (`q-card`, `q-list`, `q-item`, `q-btn`,
  `q-input`, `q-chip`, `q-badge`), styled as in the other admin pages.

## W2 — Home section

- **Where:** `IndexPage.vue`, between "Search by theme" and "Recently added".
- **Data:**

  ```text
  GET /api/search?featured=true&type=records&limit=4
      &fields=metadata.title,metadata.materialType,metadata.publicationDate1,
              metadata.firstResponsibility,file_attachments.id,
              file_attachments.fileType,file_attachments.role
  ```

  The backend returns them in the chosen order, and only public ones to a
  visitor.
- **Layout, from the gallery wall design:**
  - eyebrow "Featured", title (copy in i18n `index.featured.*`);
  - one large item, then up to 3 smaller ones on a 1.5fr / 1fr / 1fr / 1fr
    grid, bottom-aligned;
  - each item has its image with a shadow (`coverUrl()`, else the type icon on
    a tint, as in "Recently added"), a thin ochre rule, "TYPE · YEAR", the
    title and the author line;
  - the link is `/catalog/<id>`.
  - Fewer than 4 should look intended: the large item plus whatever remains.
- **Head links:**
  - "All featured items" → `/catalog?featured=1`;
  - "Manage featured items" (dashed button) → `/admin/featured`, only for
    `canTransition`.
- **Empty:** no hits → the section is not rendered (D8).
- **Phone width:** the large item spans the full width and the others go two
  per row.

## W3 — `featured` in the catalogue

- `utils/catalogQuery.ts`: `featured: boolean` in `CatalogQuery`, parse
  `featured=1`, serialise only when true. "Clear filters" removes it.
- `api/search.ts`: `featured?: boolean` in `SearchParams`.
- `CatalogPage.vue`:
  - send it;
  - with it set, the header shows "Featured" / "Izdvojeno" instead of the
    generic title, plus a removable chip;
  - with no explicit `sort`, the backend's order is the chosen order.

## Decisions

The D numbers follow the backend plan, where the whole table is.

| # | Decision |
|---|---|
| D1 | 8 stored, 4 on the home, all in the catalogue |
| D2 | Only those who can publish edit, and only they see "Manage featured items" |
| D3 | Everything except primary collections |
| D4 | No curator note |
| D5 | Image: `THUMBNAIL`, else first image, else type icon |
| D7 | Arrows only, no drag and drop for now |
| D8 | Empty list hides the home section |

## Impact on the other side

| Web change | Needs from backend |
|---|---|
| W1 admin page | `GET` / `PUT /api/featured`, `FEATURED_INVALID` reasons |
| W2 home section | `?featured=true` on search, ordered |
| W3 catalogue | the same |
