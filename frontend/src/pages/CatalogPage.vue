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
              <!-- First load: no count yet, rather than "0 results" -->
              <template v-if="!loading || items.length">
                <strong>{{ t('catalog.results', total) }}</strong>
                <template v-if="query.q && !collectionHit"> {{ t('catalog.forQuery', { q: query.q }) }}</template>
                <template v-if="total > 0"> · {{ t('catalog.showingRange', { from: rangeFrom, to: rangeTo }) }}</template>
              </template>
            </div>
          </div>
          <CatalogToolbar
            v-model:view="view"
            :sort="query.sort"
            :sort-options="sortOptions"
            :view-options="viewOptions"
            @sort="patch({ sort: $event })"
          >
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
          </CatalogToolbar>
        </div>

        <CatalogActiveChips :chips="activeChips" @clear="clearAll" />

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
        <div v-if="collectionMissing || scopeMissing" class="cat-empty">
          <q-icon name="o_folder_off" size="36px" class="cat-empty__icon" />
          <div class="cat-empty__title">{{ t('catalog.collectionMissing') }}</div>
          <div class="cat-empty__hint">{{ t('catalog.collectionMissingHint') }}</div>
          <q-btn outline no-caps color="primary" :label="t('index.openCatalog')" class="q-mt-md" @click="patch({ collection: '' })" />
        </div>

        <!-- Grid or list (a collection holding only sub-collections shows just their cards) -->
        <CatalogResults
          v-else
          :items="items"
          :view="view"
          :loading="loading"
          :page="query.page"
          :pages="pages"
          :can-clear="hasCatalogFilters(query)"
          :hide-empty="showContents && !hasCatalogFilters(query)"
          @page="goToPage"
          @clear="clearAll"
        />
      </section>
    </div>
  </q-page>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import { useQuasar } from 'quasar';
import { getItem, listChildren, type SearchHit } from 'src/api/search';
import { apiErrorStatus } from 'src/api/errors';
import { useCatalogSearch, useCatalogView, wholeCatalogLink } from 'src/composables/useCatalogSearch';
import { coverUrl } from 'src/utils/publicRecord';
import { EMPTY_CATALOG_QUERY, hasCatalogFilters, toRouteQuery } from 'src/utils/catalogQuery';
import CatalogFilterPanel from 'src/components/catalog/CatalogFilterPanel.vue';
import CatalogThemeContents from 'src/components/catalog/CatalogThemeContents.vue';
import CatalogToolbar from 'src/components/catalog/CatalogToolbar.vue';
import CatalogActiveChips from 'src/components/catalog/CatalogActiveChips.vue';
import CatalogResults from 'src/components/catalog/CatalogResults.vue';

// The catalogue (design canvas: Catalogue board, filter direction 3). Every
// filter lives in the URL: the panel and the chips patch the route, a watcher
// on the route fetches (useCatalogSearch). The search box is the only field
// that waits for Submit.

const { t } = useI18n();
const $q = useQuasar();

const {
  query,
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
  ready,
} = useCatalogSearch();
const { view, viewOptions } = useCatalogView();

const filtersOpen = ref(false);

/** The current search inside one serial, whose issues carry the scanned text */
function serialTextLink(serialId: string) {
  return { path: '/catalog', query: toRouteQuery({ ...EMPTY_CATALOG_QUERY, collection: serialId, q: query.value.q, fullText: true }) };
}

// ── Inside a collection (?collection=, a theme tile on the home page) ──────
/** The collection named by ?collection=, shown in the search band */
const collectionHit = ref<SearchHit | null>(null);
/** The collection does not exist or the visitor cannot see it (404) */
const collectionMissing = ref(false);
/** Direct children of the collection: the cards' sub-collections and serials, and the makeup counts */
const children = ref<SearchHit[]>([]);
const childrenTotal = ref(0);

const CHILD_FIELDS = 'metadata.title,metadata.collectionType,metadata.childrenInRecords';

async function loadCollection(collectionId: string) {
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
}

// Loaded once, awaited at the end of setup: another ?collection= is a new
// instance of this page (MainLayout keys the catalogue on it).
const collectionLoaded = loadCollection(query.value.collection);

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

// The page renders once what shapes it is in: the collection in the band and
// the filter options. Until then the previous page stays, with the loading
// bar on top (<Suspense> in MainLayout). The results are not awaited: they
// load here, under a spinner (CatalogResults). Last in setup, after
// everything above is registered.
await Promise.all([ready, collectionLoaded]);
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

// ── Collection missing ─────────────────────────────────────────────────────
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

</style>
