import { computed, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useI18n } from 'vue-i18n';
import { searchItems, suggestValues, type ResolvedCode, type SearchHit } from 'src/api/search';
import { apiErrorStatus } from 'src/api/errors';
import { useCodeLabel } from 'src/composables/useCodeLabel';
import { ERAS } from 'src/utils/eras';
import { EMPTY_CATALOG_QUERY, parseCatalogQuery, toRouteQuery, type CatalogQuery } from 'src/utils/catalogQuery';
import type { FacetOption } from 'src/components/catalog/CatalogFilterPanel.vue';

// The catalogue's search, shared by the catalogue page and a collection page.
// Every filter lives in the URL of the page it runs on: patches replace the
// route query, a watcher on it fetches. A collection page passes its own id as
// the scope; the catalogue takes it from ?collection=.

export const CATALOG_PAGE_SIZE = 20;

/** Below this many hits inside a collection, ask how many the whole catalogue has */
const FEW_HITS = 20;

const LIST_FIELDS = [
  'metadata.title',
  'metadata.firstResponsibility',
  'metadata.publicationDate1',
  'metadata.publicationDate2',
  'metadata.materialType',
  'metadata.collectionType',
  'metadata.childrenInRecords',
  'metadata.publication.place',
  'metadata.publication.publisher',
  'metadata.extent',
  'file_attachments.id',
  'file_attachments.fileType',
  'file_attachments.role',
].join(',');

export interface CatalogChip {
  key: string;
  label: string;
  remove: () => void;
}

/** The same search in the whole catalogue: only the text survives. */
export function wholeCatalogLink(text: string, inFullText: boolean) {
  return { path: '/catalog', query: toRouteQuery({ ...EMPTY_CATALOG_QUERY, q: text.trim(), fullText: inFullText }) };
}

export function useCatalogSearch(options: { scope?: () => string } = {}) {
  const route = useRoute();
  const router = useRouter();
  const { t } = useI18n();
  const { codeLabel } = useCodeLabel();

  const query = computed(() => parseCatalogQuery(route.query));
  /** The collection the search runs inside ('' = the whole catalogue) */
  const scope = computed(() => (options.scope ? options.scope() : query.value.collection));

  // ── URL state ────────────────────────────────────────────────────────────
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

  function goToPage(page: number) {
    void navigate({ ...query.value, page }, true);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  // ── Search box (local until submitted) ───────────────────────────────────
  const searchText = ref(query.value.q);
  const fullText = ref(query.value.fullText);
  watch(query, (q) => {
    searchText.value = q.q;
    fullText.value = q.fullText;
  });

  function submitSearch() {
    void navigate({ ...query.value, q: (searchText.value ?? '').trim(), fullText: fullText.value, page: 1 }, true);
  }

  // ── Results ──────────────────────────────────────────────────────────────
  const items = ref<SearchHit[]>([]);
  const total = ref(0);
  const pages = ref(1);
  const loading = ref(false);
  /** The scope does not exist or the visitor cannot see it (404) */
  const scopeMissing = ref(false);
  /** Hits for the same search in the whole catalogue, asked only when the scope has few */
  const wholeTotal = ref(0);
  let requestId = 0;

  async function fetchItems() {
    const q = query.value;
    const inside = scope.value;
    const id = ++requestId;
    loading.value = true;
    scopeMissing.value = false;
    wholeTotal.value = 0;
    // Browsing a collection: its sub-collections and serials are shown apart,
    // so the results list only single items
    const browsingInside = Boolean(inside && !q.q && !q.collectionType);
    try {
      const result = await searchItems({
        type: 'records',
        page: q.page,
        limit: CATALOG_PAGE_SIZE,
        fields: LIST_FIELDS,
        sort: q.sort,
        // A journal's issues are reached through the journal, not listed one by one
        // (the backend ignores this while `collection` is set: its walk decides)
        excludeSerialIssues: true,
        ...(inside ? { collection: inside } : {}),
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
      if (inside && q.q && result.total < FEW_HITS) void fetchWholeTotal(q, id);
    } catch (err) {
      if (id !== requestId) return;
      items.value = [];
      total.value = 0;
      pages.value = 1;
      if (inside && apiErrorStatus(err) === 404) scopeMissing.value = true;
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

  watch([() => route.query, scope], () => void fetchItems(), { immediate: true });

  const rangeFrom = computed(() => (query.value.page - 1) * CATALOG_PAGE_SIZE + 1);
  const rangeTo = computed(() => Math.min(query.value.page * CATALOG_PAGE_SIZE, total.value));

  // ── Filter options with counts (whole catalogue, from /search/suggest) ───
  const typeCodes = ref<{ value: ResolvedCode; count: number }[]>([]);
  const languageCodes = ref<{ value: ResolvedCode; count: number }[]>([]);

  const typeOptions = computed<FacetOption[]>(() =>
    typeCodes.value.map((s) => ({ value: s.value.en, label: codeLabel(s.value), count: s.count })),
  );
  const languageOptions = computed<FacetOption[]>(() =>
    languageCodes.value.map((s) => ({ value: s.value.en, label: codeLabel(s.value), count: s.count })),
  );

  async function fetchFacets() {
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
  }
  const facetsFetch = fetchFacets();

  /**
   * Settles when the filter options are in (never rejects): what shapes the
   * page around the results. A page that awaits it in setup opens with its
   * filters in place; the results load on the page, under a spinner.
   */
  const ready: Promise<void> = facetsFetch;

  // ── Toolbar ──────────────────────────────────────────────────────────────
  const sortOptions = computed(() => [
    { label: t('catalog.sort.relevance'), value: 'relevance' },
    { label: t('catalog.sort.newest'), value: 'newest' },
  ]);

  // ── Active-filter chips ──────────────────────────────────────────────────
  const activeChips = computed<CatalogChip[]>(() => {
    const q = query.value;
    const chips: CatalogChip[] = [];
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
      // Links from the advanced search still carry an era's range
      const era = ERAS.find((e) => (e.from ?? '') === q.yearFrom && (e.to ?? '') === q.yearTo);
      chips.push({
        key: 'period',
        label: t('catalog.chipPeriod', { v: era ? t(`catalog.eras.${era.key}`) : `${q.yearFrom || '…'}–${q.yearTo || '…'}` }),
        remove: () => patch({ yearFrom: '', yearTo: '' }),
      });
    }
    return chips;
  });

  return {
    ready,
    query,
    scope,
    navigate,
    patch,
    clearAll,
    goToPage,
    searchText,
    fullText,
    submitSearch,
    items,
    total,
    pages,
    loading,
    scopeMissing,
    wholeTotal,
    rangeFrom,
    rangeTo,
    typeOptions,
    languageOptions,
    sortOptions,
    activeChips,
  };
}

const VIEW_KEY = 'nbcg-catalog-view';

/** Grid or list, remembered in this browser */
export function useCatalogView() {
  const { t } = useI18n();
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
  return { view, viewOptions };
}
