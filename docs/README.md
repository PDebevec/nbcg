# NBCG documentation

Everything written down about the project lives here. Replaces the old `todo/`
folder and the scattered `.md` files (moved 2026-09-23).

```text
docs/
├── README.md                ← you are here: index + status of every plan
├── shared/                  cross-cutting: architecture, domain, roles, contracts between clients
│   └── plans/               contracts that backend, web and archive app all build against
├── backend/                 NestJS API: reference, development, plans, history
├── frontend/                Vue/Quasar app: overview, plans, history
└── infrastructure/          docker, Keycloak, nginx, CLI, operations
```

Conventions: `plans/` = not done yet (TODO / PLANNED / DEFERRED / needs a
decision); `history/` = done or superseded, kept for the reasoning. A plan that
touches several parts has one **shared contract** in `shared/plans/` plus one
file per side, each with an "Impact on the other side" table. Docs are in
English.

## Start here

| | |
|---|---|
| [shared/architecture.md](shared/architecture.md) | what the pieces are and how data flows |
| [shared/domain-glossary.md](shared/domain-glossary.md) | draft/record, collectionType, material type codes, task stages — en / cnr / sl |
| [shared/roles-and-permissions.md](shared/roles-and-permissions.md) | scopes, groups, personas, "404 not 403" |
| [shared/metadata-fields.md](shared/metadata-fields.md) | every metadata field, COMARC code, search boosts |
| [shared/archive-app.md](shared/archive-app.md) | the desktop archive app and what it depends on |
| [shared/license-audit.md](shared/license-audit.md) | licenses of every dependency (2026-09-04, re-verified 2026-10-03) |
| [**shared/security-review.md**](shared/security-review.md) | audit findings 2026-10-03: one critical (file download → token theft), two high, and what was verified clean |
| [**shared/content-rights.md**](shared/content-rights.md) | Terms of Use copyright over-claim, COBISS/IZUM metadata terms, third-party images and fonts |
| [**shared/dev-environment.md**](shared/dev-environment.md) | bringing the dev stack up, port map, what the test suite needs, known drift (2026-10-03) |
| [backend/reference.md](backend/reference.md) | tables, endpoints, business rules — the big one |
| [backend/development.md](backend/development.md) | run, build, test, DB, the two "don't do this" traps |
| [frontend/overview.md](frontend/overview.md) | structure, admin area, known issues |
| [infrastructure/infrastructure-cli.md](infrastructure/infrastructure-cli.md) | setup CLI, production, certificates, Keycloak routing |
| [infrastructure/opensearch-reindex.md](infrastructure/opensearch-reindex.md) | rebuilding indices after a mapping change |

## Plans — status board

### Active

| Plan | Parts | Status |
|---|---|---|
| **Security review findings** — [shared/security-review.md](shared/security-review.md) | backend, web, infrastructure | FOUND 2026-10-03, nothing fixed. **C1 CRITICAL**: `GET /api/files/:id/download?inline=1` echoes the uploader-declared `Content-Type`, so a stored `.html` executes on the API origin where the `nbcg_at` cookie is readable → the reader's access token. **H1**: `prisma.config.ts:6` prints the DB password on every prod boot. **H2**: `DISABLE_SECURITY_DASHBOARDS_PLUGIN` survives into prod (compose merges env maps), so Dashboards is unauthenticated and the credentials prod configures are inert |
| **Content rights** — [shared/content-rights.md](shared/content-rights.md) | web, (legal) | FOUND 2026-10-03, nothing fixed. The public Terms of Use claims the Library "retains all copyright" on everything it digitised — an over-claim under the Berne Convention. COBISS/IZUM metadata terms unrecorded. Placeholder `picsum.photos` images live on the home page; fonts hotlinked from Google's CDN; Font Awesome's CC BY attribution is unmet (no credits page) |
| **Metadata schema v2** — dynamic fields by material type / collection / parent, typeahead hints, searchable vocabularies, labels, draft/record validation on save · [contract](shared/plans/metadata-schema-v2.md) · [backend](backend/plans/metadata-schema-v2.md) · [web](frontend/plans/metadata-schema-v2.md) · [archive app](shared/plans/metadata-schema-v2-archive-app.md) | backend, web, archive app | **backend DONE** on dev, not deployed (B1–B6 2026-09-24; B8–B12 2026-09-25: draft/record rules, every save checked, `parentIds` + `PARENT_NOT_FOUND`, `extent` from COBISS 215, accent-insensitive search; **B7 2026-09-26: v1 removed**, with `isChild` and `jeGlavnoGradivo` — no main/child left) · **archive app on v2** (2026-09-26) · web: **F1, F2, F4, F5 built 2026-09-30** with the admin redesign (F3: hand-written form kept) · then wipe + a few examples. No release ordering: all data is test data |
| **Task workflow v2** — stages instead of statuses, one open task per item, return = previous person + stage, complete REVIEW = publish · [contract](shared/plans/task-workflow-v2.md) · [backend](backend/plans/task-workflow-v2.md) · [web](frontend/plans/task-workflow-v2.md) | backend, web (deploy together) | BACKEND DONE 2026-09-25 (dev, not deployed) · **web built 2026-09-30** with the admin redesign, clicked through in headless Chrome 2026-10-01 (create → General → Fix → Review → return / publish / cancel) |
| **Search filters** — one filter allowlist on `/api/search`, `collectionType` (collections only), ISBN/ISSN and year filters fixed · [contract](shared/plans/search-filters.md) · [web](frontend/plans/search-filters.md) · archive app: [parent picker](shared/archive-app.md#open-work-for-the-app) | backend, web, archive app | **backend DONE** 2026-09-29 (dev, reindexed; production needs the reindex at deploy) · web: admin list filters built 2026-09-30 (W1, W4), W2, W3, W8 built 2026-10-01 with the public redesign (labels; codes wait for D1), W5–W7 TODO · **W9 new 2026-10-03: a comma inside a filter value splits into two, so `Greek, Modern` and any publisher with a comma returns nothing silently** · archive app: parent picker TODO · decision D1: filter by code instead of English label |
| Primary collections + search inside a collection · [backend](backend/plans/collection-search.md) · [web task](frontend/plans/primary-collections.md): a primary collection needs only a name (A); `/api/search?collection=<id>` at any depth, skipping hidden subcollections and serial issues (B); a parent required to publish (C) | backend, web | **A + B BUILT** 2026-12-01 on dev (unit tests + API suite pass), no reindex; measured on 50k records: 36 ms median for a whole 4-level tree vs 7 ms plain · web: home tiles + `collection` in the catalog BUILT 2026-12-02 (tile image: `THUMBNAIL`, else first image) · C declined by the library |
| Featured items on the portal home · [backend](backend/plans/featured-items.md) · [web task](frontend/plans/featured-items.md): up to 8 records in a chosen order, edited by those who can publish; home shows the first 4 public, catalogue `?featured=1` all | backend, web | TODO, agreed 2026-12-09 |
| [Material-type field visibility in the item editor](frontend/plans/material-type-field-visibility.md): type picked first, only that type's fields shown, the rest folded into "Other fields"; static map now, schema v2 rules later | web | SUPERSEDED 2026-09-30 by the schema v2 editor |
| [Usage metrics outlive their items](backend/plans/usage-metrics-orphans.md) — deleted items in "most viewed" | backend | TODO, needs a decision |
| [Collection view types](frontend/plans/collection-views.md) — per-`collectionType` layouts | web | PLANNING, needs input |
| [Admin nice-to-have](frontend/plans/admin-nice-to-have.md) — 16 small workflow ideas | web | A1, A2, A3b, A4, A5, A6, A8, A9 built 2026-09-30 with the admin redesign; rest rejected or deferred (B1–B5) |
| [Public portal redesign](frontend/plans/public-redesign.md) — home, catalogue, record, shell, page by page from the public canvas | web | DONE 2026-10-01: shell, home, catalogue, record, about / terms / contact / advanced search (Profile, 403, 404 keep the old look) |
| [Move `user_profiles` out of `public`](backend/plans/postgres-schema-split.md) | backend | DEFERRED (not rejected) |
| [Production incident follow-ups](infrastructure/plans/infrastructure-todo.md) — `10.10.11.1:443`, worker client secret | infrastructure | see doc |
| [Backend → Keycloak internal routing](infrastructure/plans/keycloak-internal-routing-fix.md) — bare-IP hostname breaks JWKS + user sync | infrastructure | plan; check against commit `9705fbc` |

Suggested order: ~~metadata schema v2 backend B8–B12~~ (done 2026-09-25),
~~archive app migration~~ and ~~retire schema v1~~ (done 2026-09-26) → web F2
(the editor's dropdowns lost their v1 source) → wipe + a few example items
(backend plan's deploy notes) → web F1, F3–F5 (the web's task workflow v2
alongside; its dialog uses the same validation error). The web-only material-type visibility plan can run
alongside; its §3b folds into web F1.

### Done / superseded (in `history/`)

| Doc | Done |
|---|---|
| [User directory + attribution snapshots](backend/history/user-directory-sync.md) | 2026-08-13 |
| [Task delegation — background](backend/history/task-delegation.md) · [implementation plan](backend/history/task-delegation-plan.md) | 2026-08-16 |
| [`tasks` + `task_history` rewrite](backend/history/task-history-rewrite.md) | 2026-08-16 |
| [Synchronous COBISS preview](backend/history/archive-cobiss-preview.md) | done (archive app wired, confirmed 2026-09-25) |
| [Task delegation UI](frontend/history/task-delegation.md) | 2026-09-22 |
| Frontend attribution + user directory catch-up | 2026-08-17 (file removed when done) |
| [Material-type field visibility](backend/history/material-type-field-visibility.md) | superseded by metadata schema v2 |

## Adding a doc

- New work → `plans/` of the part it belongs to (or `shared/plans/` + one file
  per side if it spans several), with a `## Status:` line near the top, and a
  row in the board above.
- When done, move it to `history/`, update the board, and fold anything
  permanent (endpoints, tables, rules) into `backend/reference.md` or the
  relevant overview — a plan is not a reference.
