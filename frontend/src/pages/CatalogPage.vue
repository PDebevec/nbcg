<template>
  <q-page class="catalog">
    <!-- SEARCH BAND: always visible, submits to the URL. With ?collection= it
         also carries that collection (design canvas: CatalogTheme9) and the
         search stays inside it. -->
    <div class="cat-band" :class="{ 'cat-band--scoped': collectionHit }">
      <div class="site-container cat-band__inner">
        <template v-if="collectionHit">
          <nav class="cat-band__crumb" :aria-label="t('nav.breadcrumb')">
            <router-link to="/" class="cat-band__crumb-link">{{ t('nav.home') }}</router-link>
            <span aria-hidden="true">/</span>
            <router-link to="/catalog" class="cat-band__crumb-link">{{ t('catalog.title') }}</router-link>
            <span aria-hidden="true">/</span>
            <span class="cat-band__crumb-current">{{ collectionHit.source.metadata.title }}</span>
          </nav>
          <div class="cat-scope" :class="{ 'cat-scope--image': scopeCover }">
            <div class="cat-scope__text">
              <div class="cat-scope__kicker">{{ t(`catalog.scope.${scopeKind}.kicker`) }}</div>
              <h1 class="cat-scope__title">{{ collectionHit.source.metadata.title }}</h1>
              <p v-if="collectionHit.source.metadata.summaryNote" class="cat-scope__summary">
                {{ collectionHit.source.metadata.summaryNote }}
              </p>
              <div v-if="makeupLine" class="cat-scope__makeup">{{ makeupLine }}</div>
            </div>
            <img v-if="scopeCover" :src="scopeCover" alt="" class="cat-scope__img" />
          </div>
        </template>
        <form class="cat-band__form" role="search" @submit.prevent="submitSearch">
          <q-input
            v-model="searchText"
            borderless
            clearable
            clear-icon="o_close"
            :placeholder="searchPlaceholder"
            :aria-label="searchPlaceholder"
            class="cat-band__input"
          >
            <template #prepend><q-icon name="o_search" size="20px" /></template>
          </q-input>
          <q-checkbox v-model="fullText" dense color="secondary" keep-color :label="t('catalog.fullText')" class="cat-band__fulltext" />
          <q-btn type="submit" unelevated no-caps color="secondary" :label="t('common.search')" class="cat-band__submit" />
        </form>
        <div v-if="collectionHit" class="cat-band__note">
          <span>{{ t(`catalog.scope.${scopeKind}.only`) }}</span>
          <router-link :to="wholeCatalogLink(searchText ?? '', fullText)" class="cat-band__escape">
            {{ t('catalog.wholeCatalog') }}
            <q-icon name="o_arrow_forward" size="15px" />
          </router-link>
        </div>
      </div>
    </div>

    <div class="site-container cat-main">
      <!-- FILTERS: in-flow column on desktop, a side dialog below 1024px -->
      <aside v-if="$q.screen.gt.sm" class="cat-aside" :aria-label="t('catalog.refine')">
        <CatalogFilterPanel
          :query="query"
          :type-options="typeOptions"
          :language-options="languageOptions"
          :hide-collection-group="Boolean(query.collection)"
          @patch="patch"
          @clear="clearAll"
        />
      </aside>
      <q-dialog v-else v-model="filtersOpen" position="left" full-height>
        <q-card class="cat-drawer">
          <div class="cat-drawer__bar">
            <q-btn flat round dense icon="o_close" :aria-label="t('admin.common.close')" @click="filtersOpen = false" />
          </div>
          <CatalogFilterPanel
            :query="query"
            :type-options="typeOptions"
            :language-options="languageOptions"
            :hide-collection-group="Boolean(query.collection)"
            class="cat-drawer__panel"
            @patch="patch"
            @clear="clearAll"
          />
        </q-card>
      </q-dialog>

      <!-- RESULTS -->
      <section class="cat-results" :aria-labelledby="'results-h'">
        <nav v-if="!collectionHit" class="cat-crumb" :aria-label="t('nav.breadcrumb')">
          <router-link to="/" class="cat-crumb__link">{{ t('nav.home') }}</router-link>
          <span aria-hidden="true">/</span>
          <span class="cat-crumb__current">{{ t('catalog.title') }}</span>
        </nav>

        <!-- The collection's own collections and serials, while browsing it -->
        <CatalogThemeContents v-if="showContents" :children="contentChildren" :heading="t(`catalog.scope.${scopeKind}.inside`)" />

        <div class="cat-head">
          <div class="cat-head__text">
            <h2 v-if="collectionHit" id="results-h" class="cat-head__title">
              {{ query.q ? t('catalog.resultsFor', { q: query.q }) : t(`catalog.scope.${scopeKind}.everything`) }}
            </h2>
            <h1 v-else id="results-h" class="cat-head__title">{{ t('catalog.title') }}</h1>
            <div class="cat-head__summary">
              <q-spinner v-if="loading" size="14px" color="primary" class="q-mr-xs" />
              <strong>{{ t('catalog.results', total) }}</strong>
              <template v-if="query.q && !collectionHit"> {{ t('catalog.forQuery', { q: query.q }) }}</template>
              <template v-if="total > 0"> · {{ t('catalog.showingRange', { from: rangeFrom, to: rangeTo }) }}</template>
            </div>
          </div>
          <div class="cat-head__tools">
            <q-btn
              v-if="!$q.screen.gt.sm"
              outline
              no-caps
              icon="o_tune"
              :label="t('catalog.refine')"
              class="cat-tool cat-tool--btn"
              @click="filtersOpen = true"
            >
              <q-badge v-if="activeChips.length" floating color="secondary">{{ activeChips.length }}</q-badge>
            </q-btn>
            <label class="cat-head__sort">
              <span class="cat-head__sort-label">{{ t('catalog.sortBy') }}</span>
              <q-select
                :model-value="query.sort"
                :options="sortOptions"
                outlined
                dense
                emit-value
                map-options
                dropdown-icon="o_expand_more"
                class="cat-tool"
                @update:model-value="patch({ sort: $event })"
              />
            </label>
            <q-btn-toggle
              v-model="view"
              outline
              unelevated
              dense
              toggle-color="primary"
              color="primary"
              :options="viewOptions"
              class="cat-tool cat-view"
              :aria-label="t('catalog.view')"
            />
          </div>
        </div>

        <!-- Active filters as removable chips -->
        <div v-if="activeChips.length" class="cat-chips">
          <span class="cat-chips__label">{{ t('catalog.activeFilters') }}</span>
          <q-chip
            v-for="chip in activeChips"
            :key="chip.key"
            removable
            dense
            icon-remove="o_close"
            class="cat-chip"
            :aria-label="t('catalog.remove', { label: chip.label })"
            @remove="chip.remove()"
          >
            {{ chip.label }}
          </q-chip>
          <q-btn flat dense no-caps :label="t('catalog.clearAll')" class="cat-chips__clear" @click="clearAll" />
        </div>

        <!-- Few hits inside the collection: the whole catalogue may have more -->
        <router-link v-if="collectionHit && wholeTotal > total" :to="wholeCatalogLink(query.q, query.fullText)" class="cat-hint">
          <span>{{ t('catalog.onlyFew', { n: total, m: wholeTotal, q: query.q }) }}</span>
          <span class="cat-hint__action">
            {{ t('catalog.showAll', { m: wholeTotal }) }}
            <q-icon name="o_arrow_forward" size="15px" />
          </span>
        </router-link>

        <!-- Search inside a collection does not reach its serials' issues, where the scanned text is -->
        <div v-if="collectionHit && query.q && query.fullText && serialChildren.length" class="cat-hint cat-hint--static">
          <span>
            {{ t('catalog.serialText') }}
            <template v-for="(serial, i) in serialChildren" :key="serial.id">
              <template v-if="i > 0">, </template>
              <router-link :to="serialTextLink(serial.id)" class="cat-hint__link">{{ serial.source.metadata.title }}</router-link>
            </template>
          </span>
        </div>

        <!-- The collection is gone or not public -->
        <div v-if="collectionMissing" class="cat-empty">
          <q-icon name="o_folder_off" size="36px" class="cat-empty__icon" />
          <div class="cat-empty__title">{{ t('catalog.collectionMissing') }}</div>
          <div class="cat-empty__hint">{{ t('catalog.collectionMissingHint') }}</div>
          <q-btn outline no-caps color="primary" :label="t('index.openCatalog')" class="q-mt-md" @click="patch({ collection: '' })" />
        </div>

        <!-- Grid or list (a collection holding only sub-collections shows just their cards) -->
        <div v-else-if="!loading && items.length === 0 && !(showContents && !hasCatalogFilters(query))" class="cat-empty">
          <q-icon name="o_search_off" size="36px" class="cat-empty__icon" />
          <div class="cat-empty__title">{{ t('catalog.empty') }}</div>
          <div class="cat-empty__hint">{{ t('catalog.emptyHint') }}</div>
          <q-btn v-if="hasCatalogFilters(query)" outline no-caps color="primary" :label="t('catalog.clearAll')" class="q-mt-md" @click="clearAll" />
        </div>

        <div v-else-if="view === 'grid'" class="cat-grid" :class="{ 'cat-grid--loading': loading }">
          <router-link v-for="item in items" :key="item.id" :to="`/catalog/${item.id}`" class="cat-card">
            <span class="cat-card__cover">
              <img v-if="coverUrl(item)" :src="coverUrl(item)" alt="" loading="lazy" />
              <q-icon v-else :name="materialIcon(item.source.metadata.materialType)" size="28px" class="cat-card__cover-icon" />
              <q-badge
                v-if="item.source.metadata.materialType"
                class="badge-soft cat-type"
                :class="`badge-soft--${materialTone(item.source.metadata.materialType)}`"
              >
                {{ codeLabel(item.source.metadata.materialType) }}
              </q-badge>
            </span>
            <span class="cat-card__body">
              <span class="cat-card__title">{{ item.source.metadata.title }}</span>
              <span class="cat-card__creator">{{ creatorLine(item) }}</span>
              <span class="cat-card__foot">
                <span>{{ item.source.metadata.publicationDate1 }}</span>
                <span v-if="hasNoFiles(item)" class="cat-card__unscanned">{{ t('catalog.notScanned') }}</span>
                <span v-else>{{ extentLabel(item.source.metadata.extent) }}</span>
              </span>
            </span>
          </router-link>
        </div>

        <div v-else class="cat-list" :class="{ 'cat-grid--loading': loading }">
          <router-link v-for="item in items" :key="item.id" :to="`/catalog/${item.id}`" class="cat-row">
            <span class="cat-row__cover">
              <img v-if="coverUrl(item)" :src="coverUrl(item)" alt="" loading="lazy" />
              <q-icon v-else :name="materialIcon(item.source.metadata.materialType)" size="26px" />
            </span>
            <span class="cat-row__text">
              <span class="cat-row__meta">
                <q-badge
                  v-if="item.source.metadata.materialType"
                  class="badge-soft cat-type"
                  :class="`badge-soft--${materialTone(item.source.metadata.materialType)}`"
                >
                  {{ codeLabel(item.source.metadata.materialType) }}
                </q-badge>
                <span v-if="item.source.metadata.publicationDate1" class="cat-row__year">{{ item.source.metadata.publicationDate1 }}</span>
                <span v-if="hasNoFiles(item)" class="cat-card__unscanned">{{ t('catalog.notScanned') }}</span>
                <span v-else-if="extentLabel(item.source.metadata.extent)" class="cat-row__year">{{ extentLabel(item.source.metadata.extent) }}</span>
              </span>
              <span class="cat-row__title">{{ item.source.metadata.title }}</span>
              <span class="cat-row__creator">{{ creatorLine(item) }}</span>
            </span>
            <q-icon name="o_arrow_forward" size="16px" class="cat-row__arrow" />
          </router-link>
        </div>

        <!-- Pagination -->
        <nav v-if="pages > 1" class="cat-pages" :aria-label="t('catalog.pagination')">
          <span class="cat-pages__caption">{{ t('catalog.pageOf', { page: query.page, pages, size: PAGE_SIZE }) }}</span>
          <q-pagination
            :model-value="query.page"
            :max="pages"
            :max-pages="6"
            boundary-numbers
            direction-links
            icon-prev="o_chevron_left"
            icon-next="o_chevron_right"
            color="primary"
            active-design="unelevated"
            active-color="primary"
            flat
            class="cat-pages__nav"
            @update:model-value="goToPage"
          />
        </nav>
      </section>
    </div>
  </q-page>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useI18n } from 'vue-i18n';
import { useQuasar } from 'quasar';
import { getItem, listChildren, searchItems, suggestValues, type ResolvedCode, type SearchHit } from 'src/api/search';
import { apiErrorStatus } from 'src/api/errors';
import { useCodeLabel } from 'src/composables/useCodeLabel';
import { useExtentLabel } from 'src/composables/useExtentLabel';
import { ERAS } from 'src/utils/eras';
import { coverUrl, creatorLine, hasNoFiles, materialIcon, materialTone } from 'src/utils/publicRecord';
import {
  EMPTY_CATALOG_QUERY,
  hasCatalogFilters,
  parseCatalogQuery,
  toRouteQuery,
  type CatalogQuery,
} from 'src/utils/catalogQuery';
import CatalogFilterPanel, { type FacetOption } from 'src/components/catalog/CatalogFilterPanel.vue';
import CatalogThemeContents from 'src/components/catalog/CatalogThemeContents.vue';

// The catalogue (design canvas: Catalogue board, filter direction 3). Every
// filter lives in the URL: the panel and the chips patch the route, a watcher
// on the route fetches. The search box is the only field that waits for Submit.

const route = useRoute();
const router = useRouter();
const { t } = useI18n();
const { codeLabel } = useCodeLabel();
const { extentLabel } = useExtentLabel();
const $q = useQuasar();

const PAGE_SIZE = 20;

const query = computed(() => parseCatalogQuery(route.query));

// ── Search box (local until submitted) ─────────────────────────────────────
const searchText = ref(query.value.q);
const fullText = ref(query.value.fullText);
watch(query, (q) => {
  searchText.value = q.q;
  fullText.value = q.fullText;
});

function submitSearch() {
  void navigate({ ...query.value, q: (searchText.value ?? '').trim(), fullText: fullText.value, page: 1 }, true);
}

// ── URL state ──────────────────────────────────────────────────────────────
function navigate(next: CatalogQuery, push = false) {
  const location = { query: toRouteQuery(next) };
  return push ? router.push(location) : router.replace(location);
}

function patch(p: Partial<CatalogQuery>) {
  void navigate({ ...query.value, ...p, page: 1 });
}

/** Clears the filters; the collection is the page's scope and stays. */
function clearAll() {
  void navigate({ ...parseCatalogQuery({}), sort: query.value.sort, collection: query.value.collection });
}

/** The same search in the whole catalogue: only the text survives. */
function wholeCatalogLink(text: string, inFullText: boolean) {
  return { path: '/catalog', query: toRouteQuery({ ...EMPTY_CATALOG_QUERY, q: text.trim(), fullText: inFullText }) };
}

/** The current search inside one serial, whose issues carry the scanned text */
function serialTextLink(serialId: string) {
  return { path: '/catalog', query: toRouteQuery({ ...EMPTY_CATALOG_QUERY, collection: serialId, q: query.value.q, fullText: true }) };
}

function goToPage(page: number) {
  void navigate({ ...query.value, page }, true);
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ── Results ────────────────────────────────────────────────────────────────
const items = ref<SearchHit[]>([]);
const total = ref(0);
const pages = ref(1);
const loading = ref(false);
let requestId = 0;

/** The collection named by ?collection=, shown as the page's header */
const collectionHit = ref<SearchHit | null>(null);
/** The collection does not exist or the visitor cannot see it (404) */
const collectionMissing = ref(false);
/** Hits for the same search in the whole catalogue, asked only when the collection has few */
const wholeTotal = ref(0);

/** Below this many hits inside a collection, ask how many the whole catalogue has */
const FEW_HITS = 20;

const LIST_FIELDS = [
  'metadata.title',
  'metadata.firstResponsibility',
  'metadata.publicationDate1',
  'metadata.materialType',
  'metadata.publication.place',
  'metadata.publication.publisher',
  'metadata.extent',
  'file_attachments.id',
  'file_attachments.fileType',
  'file_attachments.role',
].join(',');

async function fetchItems() {
  const q = query.value;
  const id = ++requestId;
  loading.value = true;
  wholeTotal.value = 0;
  // Browsing a collection: its sub-collections and serials are the cards above
  // the results, so the grid lists only single items
  const browsingInside = Boolean(q.collection && !q.q && !q.collectionType);
  try {
    const result = await searchItems({
      type: 'records',
      page: q.page,
      limit: PAGE_SIZE,
      fields: LIST_FIELDS,
      sort: q.sort,
      // A journal's issues are reached through the journal, not listed one by one
      // (the backend ignores this while `collection` is set: its walk decides)
      excludeSerialIssues: true,
      ...(q.collection ? { collection: q.collection } : {}),
      // The checkbox switches the text from the metadata to the scanned text
      ...(q.q ? (q.fullText ? { fullText: q.q } : { q: q.q }) : {}),
      ...(q.title ? { title: q.title } : {}),
      ...(q.author ? { author: q.author } : {}),
      ...(q.publisher ? { publisher: q.publisher } : {}),
      ...(q.materialType.length ? { materialType: q.materialType.join(',') } : {}),
      ...(q.language.length ? { language: q.language.join(',') } : {}),
      ...(q.collectionType ? { collectionType: q.collectionType } : browsingInside ? { collectionType: '0' } : {}),
      ...(q.yearFrom ? { yearFrom: q.yearFrom } : {}),
      ...(q.yearTo ? { yearTo: q.yearTo } : {}),
    });
    if (id !== requestId) return; // a newer request is on its way
    items.value = result.hits;
    total.value = result.total;
    pages.value = Math.max(1, result.pages);
    if (q.collection && q.q && result.total < FEW_HITS) void fetchWholeTotal(q, id);
  } catch (err) {
    if (id !== requestId) return;
    items.value = [];
    total.value = 0;
    pages.value = 1;
    if (q.collection && apiErrorStatus(err) === 404) collectionMissing.value = true;
  } finally {
    if (id === requestId) loading.value = false;
  }
}

/** The whole catalogue's count for the same text, sent the way the catalogue sends it */
async function fetchWholeTotal(q: CatalogQuery, id: number) {
  try {
    const result = await searchItems({
      type: 'records',
      limit: 1,
      fields: 'id',
      excludeSerialIssues: true,
      ...(q.fullText ? { fullText: q.q } : { q: q.q }),
    });
    if (id === requestId) wholeTotal.value = result.total;
  } catch {
    // no hint
  }
}

watch(() => route.query, () => void fetchItems(), { immediate: true });

// ── Inside a collection (?collection=, a theme tile on the home page) ──────
/** Direct children of the collection: the cards' sub-collections and serials, and the makeup counts */
const children = ref<SearchHit[]>([]);
const childrenTotal = ref(0);

const CHILD_FIELDS = 'metadata.title,metadata.collectionType,metadata.childrenInRecords';

watch(
  () => query.value.collection,
  async (collectionId) => {
    collectionHit.value = null;
    collectionMissing.value = false;
    children.value = [];
    childrenTotal.value = 0;
    if (!collectionId) return;
    try {
      const hit = await getItem(collectionId);
      if (query.value.collection !== collectionId) return;
      collectionHit.value = hit;
      // A serial's children are its issues: counted on the serial itself
      if (hit.source.metadata.collectionType === 4) return;
      // One page; a theme has a handful of direct children
      const result = await listChildren(collectionId, { type: 'records', limit: 100, fields: CHILD_FIELDS });
      if (query.value.collection !== collectionId) return;
      children.value = result.hits;
      childrenTotal.value = result.total;
    } catch (err) {
      if (query.value.collection === collectionId && apiErrorStatus(err) === 404) collectionMissing.value = true;
    }
  },
  { immediate: true },
);

type ScopeKind = 'theme' | 'collection' | 'serial';

const scopeKind = computed<ScopeKind>(() => {
  const type = collectionHit.value?.source.metadata.collectionType;
  return type === 1 ? 'theme' : type === 4 ? 'serial' : 'collection';
});

const scopeCover = computed(() => (collectionHit.value ? coverUrl(collectionHit.value) : null));

const searchPlaceholder = computed(() =>
  collectionHit.value
    ? t('catalog.searchIn', { title: collectionHit.value.source.metadata.title })
    : t('catalog.searchPlaceholder'),
);

/** Sub-collections and serials, the biggest first */
const contentChildren = computed(() =>
  children.value
    .filter((c) => c.source.metadata.collectionType > 0)
    .sort((a, b) => (b.source.metadata.childrenInRecords ?? 0) - (a.source.metadata.childrenInRecords ?? 0)),
);
const serialChildren = computed(() => contentChildren.value.filter((c) => c.source.metadata.collectionType === 4));

const showContents = computed(() => Boolean(collectionHit.value) && !query.value.q && contentChildren.value.length > 0);

/** "2 serial publications · 3 collections · 6 single items", or a serial's issue count */
const makeupLine = computed(() => {
  const hit = collectionHit.value;
  if (!hit) return '';
  if (scopeKind.value === 'serial') {
    const issues = hit.source.metadata.childrenInRecords ?? 0;
    return issues ? t('catalog.makeup.issues', issues) : '';
  }
  const serials = serialChildren.value.length;
  const parts: [number, string][] = [
    [serials, 'serials'],
    [contentChildren.value.length - serials, 'collections'],
    [childrenTotal.value - contentChildren.value.length, 'singles'],
  ];
  return parts
    .filter(([n]) => n > 0)
    .map(([n, key]) => t(`catalog.makeup.${key}`, n))
    .join(' · ');
});

const rangeFrom = computed(() => (query.value.page - 1) * PAGE_SIZE + 1);
const rangeTo = computed(() => Math.min(query.value.page * PAGE_SIZE, total.value));

// ── Filter options with counts (whole catalogue, from /search/suggest) ─────
const typeCodes = ref<{ value: ResolvedCode; count: number }[]>([]);
const languageCodes = ref<{ value: ResolvedCode; count: number }[]>([]);

const typeOptions = computed<FacetOption[]>(() =>
  typeCodes.value.map((s) => ({ value: s.value.en, label: codeLabel(s.value), count: s.count })),
);
const languageOptions = computed<FacetOption[]>(() =>
  languageCodes.value.map((s) => ({ value: s.value.en, label: codeLabel(s.value), count: s.count })),
);

onMounted(async () => {
  try {
    const [types, langs] = await Promise.all([
      suggestValues({ field: 'materialType', limit: 50, type: 'records' }),
      suggestValues({ field: 'language', limit: 50, type: 'records' }),
    ]);
    typeCodes.value = types.suggestions;
    languageCodes.value = langs.suggestions;
  } catch {
    typeCodes.value = [];
    languageCodes.value = [];
  }
});

// ── Toolbar ────────────────────────────────────────────────────────────────
const sortOptions = computed(() => [
  { label: t('catalog.sort.relevance'), value: 'relevance' },
  { label: t('catalog.sort.newest'), value: 'newest' },
]);

const VIEW_KEY = 'nbcg-catalog-view';
const view = ref<'grid' | 'list'>('grid');
try {
  if (localStorage.getItem(VIEW_KEY) === 'list') view.value = 'list';
} catch {
  // storage unavailable: grid
}
watch(view, (v) => {
  try {
    localStorage.setItem(VIEW_KEY, v);
  } catch {
    // ignore
  }
});

const viewOptions = computed(() => [
  { value: 'grid', icon: 'o_grid_view', attrs: { 'aria-label': t('catalog.gridView') } },
  { value: 'list', icon: 'o_view_list', attrs: { 'aria-label': t('catalog.listView') } },
]);

const filtersOpen = ref(false);

// ── Active-filter chips ────────────────────────────────────────────────────
interface Chip {
  key: string;
  label: string;
  remove: () => void;
}

const activeChips = computed<Chip[]>(() => {
  const q = query.value;
  const chips: Chip[] = [];
  if (q.q) chips.push({ key: 'q', label: t('catalog.chipSearch', { q: q.q }), remove: () => patch({ q: '', fullText: false }) });
  if (q.title) chips.push({ key: 'title', label: t('catalog.chipTitle', { v: q.title }), remove: () => patch({ title: '' }) });
  if (q.author) chips.push({ key: 'author', label: t('catalog.chipAuthor', { v: q.author }), remove: () => patch({ author: '' }) });
  if (q.publisher) {
    chips.push({ key: 'publisher', label: t('catalog.chipPublisher', { v: q.publisher }), remove: () => patch({ publisher: '' }) });
  }
  for (const type of q.materialType) {
    chips.push({
      key: `type:${type}`,
      label: typeOptions.value.find((o) => o.value === type)?.label ?? type,
      remove: () => patch({ materialType: q.materialType.filter((v) => v !== type) }),
    });
  }
  for (const lang of q.language) {
    chips.push({
      key: `lang:${lang}`,
      label: languageOptions.value.find((o) => o.value === lang)?.label ?? lang,
      remove: () => patch({ language: q.language.filter((v) => v !== lang) }),
    });
  }
  if (q.collectionType) {
    chips.push({
      key: 'collection',
      label: q.collectionType === '0' ? t('catalog.collection.single') : t('catalog.collection.only'),
      remove: () => patch({ collectionType: '' }),
    });
  }
  if (q.yearFrom || q.yearTo) {
    const era = ERAS.find((e) => (e.from ?? '') === q.yearFrom && (e.to ?? '') === q.yearTo);
    chips.push({
      key: 'period',
      label: t('catalog.chipPeriod', { v: era ? t(`catalog.eras.${era.key}`) : `${q.yearFrom || '…'}–${q.yearTo || '…'}` }),
      remove: () => patch({ yearFrom: '', yearTo: '' }),
    });
  }
  return chips;
});

</script>

<style scoped lang="sass">
// ── Search band ────────────────────────────────────────────────────────────
.cat-band
  background: $primary
  padding: 20px 0

.cat-band__inner
  display: flex
  flex-direction: column
  gap: 22px

.cat-band__form
  display: flex
  align-items: center
  gap: 16px

// ── The collection in the band (?collection=) ──────────────────────────────
.cat-band--scoped
  padding: 22px 0 26px

.cat-band__crumb
  display: flex
  align-items: center
  flex-wrap: wrap
  gap: 8px
  font-size: 13.5px
  color: $on-navy

.cat-band__crumb-link
  color: $on-navy
  text-decoration: none
  &:hover
    color: #FFFFFF

.cat-band__crumb-current
  color: #FFFFFF
  font-weight: 600

.cat-scope
  display: grid
  grid-template-columns: minmax(0, 1fr)
  gap: 48px
  align-items: center
  &--image
    grid-template-columns: minmax(0, 1fr) 380px

.cat-scope__text
  display: flex
  flex-direction: column
  gap: 12px
  min-width: 0

.cat-scope__kicker
  font-size: 12.5px
  font-weight: 700
  letter-spacing: 0.12em
  text-transform: uppercase
  color: $gold

.cat-scope__title
  margin: 0
  font-family: $serif
  font-size: 44px
  font-weight: 600
  line-height: 1.08
  color: #FFFFFF

.cat-scope__summary
  margin: 0
  max-width: 720px
  font-size: 17px
  line-height: 1.6
  color: $on-navy-strong

.cat-scope__makeup
  font-size: 15px
  font-weight: 600
  color: $on-navy-strong

.cat-scope__img
  width: 380px
  height: 220px
  object-fit: cover
  border-radius: 12px
  display: block

.cat-band__note
  display: flex
  align-items: center
  flex-wrap: wrap
  gap: 4px 8px
  margin-top: -8px
  font-size: 14px
  color: $on-navy

.cat-band__escape
  display: inline-flex
  align-items: center
  gap: 6px
  color: $gold
  font-weight: 600
  text-decoration: underline
  text-decoration-color: rgba($gold, 0.5)
  text-underline-offset: 3px
  &:hover
    color: #FFFFFF

@media (max-width: 1023px)
  .cat-scope--image
    grid-template-columns: minmax(0, 1fr) 260px
    gap: 32px
  .cat-scope__img
    width: 260px
    height: 160px

@media (max-width: 699px)
  .cat-scope--image
    grid-template-columns: minmax(0, 1fr)
  .cat-scope__img
    display: none
  .cat-scope__title
    font-size: 32px
  .cat-scope__summary
    font-size: 15.5px

.cat-band__input
  flex-grow: 1
  min-width: 0
  height: 52px
  padding: 0 8px 0 16px
  background: $surface
  border-radius: $radius
  :deep(.q-field__control)
    height: 52px
  :deep(.q-field__native)
    font-size: 16px
    color: $ink
  :deep(.q-field__prepend)
    color: $muted
  :deep(.q-field__append)
    color: $muted

.cat-band__fulltext
  color: $on-navy-strong
  white-space: nowrap
  :deep(.q-checkbox__label)
    color: $on-navy-strong
    font-size: 14.5px

.cat-band__submit
  height: 52px
  padding: 0 24px
  font-size: 15px
  font-weight: 700
  border-radius: $radius

@media (max-width: 699px)
  .cat-band__form
    flex-wrap: wrap
    gap: 12px
  .cat-band__input
    flex-basis: 100%
  .cat-band__submit
    margin-left: auto
    height: 44px

// ── Columns ────────────────────────────────────────────────────────────────
.cat-main
  display: grid
  grid-template-columns: 280px minmax(0, 1fr)
  gap: 36px
  align-items: start
  padding-top: 28px
  padding-bottom: 48px

@media (max-width: 1023px)
  .cat-main
    grid-template-columns: minmax(0, 1fr)
    padding-top: 20px

.cat-aside
  padding-right: 24px
  border-right: 1px solid #D8CCB3
  align-self: stretch

.cat-drawer
  width: 340px
  max-width: 90vw
  display: flex
  flex-direction: column
  background: $paper

.cat-drawer__bar
  display: flex
  justify-content: flex-end
  padding: 8px 8px 0

.cat-drawer__panel
  padding: 0 20px 24px
  overflow: auto

// ── Results head ───────────────────────────────────────────────────────────
.cat-results
  display: flex
  flex-direction: column
  gap: 18px
  min-width: 0

.cat-crumb
  display: flex
  align-items: center
  gap: 8px
  font-size: 13.5px
  color: $muted

.cat-crumb__link
  color: $muted
  text-decoration: none
  &:hover
    color: $primary

.cat-crumb__current
  color: $ink
  font-weight: 600

.cat-head
  display: flex
  align-items: flex-end
  justify-content: space-between
  gap: 24px
  flex-wrap: wrap

.cat-head__text
  flex: 1 1 420px
  min-width: 0
  display: flex
  flex-direction: column
  gap: 6px

.cat-head__title
  margin: 0
  font-family: $serif
  font-size: 32px
  font-weight: 600
  line-height: 1.15
  color: $ink

.cat-head__summary
  font-size: 14.5px
  color: $muted
  strong
    color: $ink
    font-weight: 600

.cat-head__tools
  display: flex
  align-items: center
  gap: 10px
  flex-wrap: wrap

.cat-head__sort
  display: flex
  align-items: center
  gap: 10px

.cat-head__sort-label
  font-size: 13.5px
  color: $muted

.cat-tool
  :deep(.q-field__control)
    height: 40px
    min-height: 40px
    border-radius: $radius
    background: $surface
    &:before
      border-color: $field-border
  :deep(.q-field__native)
    font-size: 14px
    font-weight: 600
    color: $primary
    padding: 0
  :deep(.q-field__marginal)
    height: 40px
  &--btn
    height: 40px
    border-radius: $radius
    font-weight: 600
    &:before
      border-color: $field-border

.cat-view
  border-radius: $radius
  :deep(.q-btn)
    width: 42px
    height: 40px
    padding: 0
  :deep(.q-btn:before)
    border-color: $field-border

// ── Chips ──────────────────────────────────────────────────────────────────
.cat-chips
  display: flex
  align-items: center
  gap: 8px
  flex-wrap: wrap

.cat-chips__label
  font-size: 13px
  color: $muted
  margin-right: 4px

.cat-chip
  margin: 0
  height: 30px
  padding: 0 6px 0 12px
  background: $soft-primary
  color: $primary
  font-size: 13.5px
  font-weight: 600
  :deep(.q-chip__icon--remove)
    color: $primary
    opacity: 0.8

.cat-chips__clear
  margin-left: 4px
  color: $eyebrow
  font-weight: 600
  font-size: 13.5px

// ── Hints above the results (inside a collection) ──────────────────────────
.cat-hint
  display: flex
  align-items: center
  justify-content: space-between
  flex-wrap: wrap
  gap: 8px 16px
  padding: 14px 18px
  background: $paper-deep
  border: 1px solid $divider
  border-radius: 10px
  font-size: 15px
  line-height: 1.5
  color: $ink
  text-decoration: none
  &:not(.cat-hint--static):hover
    border-color: $primary

.cat-hint__action
  display: inline-flex
  align-items: center
  gap: 6px
  font-size: 14.5px
  font-weight: 700
  color: $primary
  white-space: nowrap

.cat-hint__link
  color: $primary
  font-weight: 600

// ── Grid ───────────────────────────────────────────────────────────────────
.cat-grid
  display: grid
  grid-template-columns: repeat(4, minmax(0, 1fr))
  gap: 20px
  transition: opacity 0.15s
  &--loading
    opacity: 0.6

@media (max-width: 1279px)
  .cat-grid
    grid-template-columns: repeat(3, minmax(0, 1fr))

@media (max-width: 799px)
  .cat-grid
    grid-template-columns: repeat(2, minmax(0, 1fr))
    gap: 14px

.cat-card
  display: flex
  flex-direction: column
  background: $surface
  border: 1px solid $divider
  border-radius: $radius
  overflow: hidden
  color: $ink
  text-decoration: none
  transition: border-color 0.15s, box-shadow 0.15s
  &:hover
    border-color: $primary
    box-shadow: 0 4px 18px rgba($dark, 0.08)

.cat-card__cover
  position: relative
  display: flex
  align-items: center
  justify-content: center
  aspect-ratio: 3 / 4
  background: $divider-soft
  color: #9A9182
  img
    position: absolute
    inset: 0
    width: 100%
    height: 100%
    object-fit: cover
    display: block

.cat-type
  position: absolute
  top: 10px
  left: 10px
  text-transform: uppercase
  letter-spacing: 0.04em
  font-size: 11.5px
  font-weight: 700

.cat-card__body
  display: flex
  flex-direction: column
  gap: 5px
  flex-grow: 1
  padding: 12px 14px 14px

.cat-card__title
  font-size: 15px
  font-weight: 600
  line-height: 1.3
  color: $primary
  overflow: hidden
  display: -webkit-box
  -webkit-line-clamp: 2
  -webkit-box-orient: vertical

.cat-card__creator
  font-size: 13.5px
  line-height: 1.35
  color: $muted
  overflow: hidden
  display: -webkit-box
  -webkit-line-clamp: 2
  -webkit-box-orient: vertical

.cat-card__foot
  margin-top: auto
  padding-top: 8px
  display: flex
  justify-content: space-between
  gap: 8px
  font-size: 13px
  color: $muted

.cat-card__unscanned
  color: $eyebrow

// ── List ───────────────────────────────────────────────────────────────────
.cat-list
  display: flex
  flex-direction: column
  gap: 12px
  transition: opacity 0.15s

.cat-row
  display: flex
  align-items: center
  gap: 18px
  padding: 11px 20px 11px 12px
  background: $surface
  border: 1px solid $divider
  border-radius: 10px
  color: $ink
  text-decoration: none
  transition: border-color 0.15s, box-shadow 0.15s
  &:hover
    border-color: $primary
    box-shadow: 0 4px 18px rgba($dark, 0.08)

.cat-row__cover
  width: 70px
  height: 90px
  flex-shrink: 0
  display: flex
  align-items: center
  justify-content: center
  padding: 6px
  border-radius: 6px
  background: $divider-soft
  color: $muted
  overflow: hidden
  img
    width: 100%
    height: 100%
    object-fit: contain
    display: block

.cat-row__text
  display: flex
  flex-direction: column
  gap: 5px
  flex-grow: 1
  min-width: 0

.cat-row__meta
  display: flex
  align-items: center
  gap: 10px
  flex-wrap: wrap
  .cat-type
    position: static

.cat-row__year
  font-size: 13px
  color: $muted

.cat-row__title
  font-family: $serif
  font-size: 19px
  font-weight: 600
  line-height: 1.2
  color: $primary

.cat-row__creator
  font-size: 13.5px
  color: $muted
  white-space: nowrap
  overflow: hidden
  text-overflow: ellipsis

.cat-row__arrow
  flex-shrink: 0
  color: $primary

// ── Empty, pagination ──────────────────────────────────────────────────────
.cat-empty
  display: flex
  flex-direction: column
  align-items: center
  text-align: center
  padding: 56px 16px
  background: $surface
  border: 1px dashed $field-border
  border-radius: 10px

.cat-empty__icon
  color: $muted
  margin-bottom: 10px

.cat-empty__title
  font-family: $serif
  font-size: 22px
  font-weight: 600
  color: $ink

.cat-empty__hint
  margin-top: 4px
  font-size: 14.5px
  color: $muted

.cat-pages
  display: flex
  align-items: center
  justify-content: space-between
  gap: 16px
  flex-wrap: wrap
  margin-top: 8px
  padding-top: 18px
  border-top: 1px solid $divider

.cat-pages__caption
  font-size: 13.5px
  color: $muted

.cat-pages__nav
  :deep(.q-btn)
    min-width: 40px
    height: 40px
    border-radius: $radius
    font-weight: 600
</style>
