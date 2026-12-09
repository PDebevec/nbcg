<template>
  <!-- HEADER (design canvas: CollectionPage) -->
  <section class="coll-head" aria-labelledby="coll-h">
    <div class="site-container coll-head__inner">
      <div class="coll-top">
        <nav class="coll-crumb" :aria-label="t('nav.breadcrumb')">
          <router-link to="/" class="coll-crumb__link">{{ t('nav.home') }}</router-link>
          <span aria-hidden="true">/</span>
          <router-link :to="parent ? parentLink(parent) : '/catalog'" class="coll-crumb__link">
            {{ parent ? parent.source.metadata.title : t('catalog.title') }}
          </router-link>
          <span aria-hidden="true">/</span>
          <span class="coll-crumb__current">{{ meta.title }}</span>
        </nav>
        <!-- As on the record page -->
        <router-link to="/catalog" class="coll-back">
          <q-icon name="o_arrow_back" size="16px" />
          {{ t('record.backToResults') }}
        </router-link>
      </div>

      <div class="coll-head__grid">
        <div class="coll-cover">
          <img v-if="cover" :src="cover" alt="" />
          <q-icon v-else name="o_folder" size="48px" />
        </div>
        <div class="coll-head__text">
          <div class="coll-head__badges">
            <q-badge class="coll-badge coll-badge--kind">{{ t('catalog.scope.collection.kicker') }}</q-badge>
            <q-badge v-if="meta.materialType" class="badge-soft coll-badge" :class="`badge-soft--${materialTone(meta.materialType)}`">
              {{ codeLabel(meta.materialType) }}
            </q-badge>
          </div>
          <h1 id="coll-h" class="coll-head__title">{{ meta.title }}</h1>
          <div v-if="meta.subtitle" class="coll-head__subtitle">{{ meta.subtitle }}</div>
          <div v-if="creditLine" class="coll-head__credit">{{ creditLine }}</div>
          <div class="coll-facts">
            <span v-if="itemsCount !== null" class="coll-fact">{{ t('catalog.childItems', itemsCount) }}</span>
            <span v-if="subCollections.length" class="coll-fact">{{ t('collectionPage.subsCount', subCollections.length) }}</span>
            <span v-if="languages" class="coll-fact">{{ languages }}</span>
            <span v-if="extent" class="coll-fact">{{ extent }}</span>
          </div>
          <div class="coll-head__actions">
            <q-btn outline no-caps color="primary" icon="o_link" :label="t('record.copyLink')" class="coll-action" @click="copyLink" />
            <q-btn outline no-caps color="primary" icon="o_format_quote" :label="t('collectionPage.cite')" class="coll-action" @click="copyCitation" />
          </div>
        </div>
      </div>
    </div>
  </section>

  <div class="site-container coll-body">
    <!-- ABOUT -->
    <section v-if="meta.summaryNote || meta.notes?.length || factRows.length" class="coll-about" aria-labelledby="coll-about-h">
      <div class="coll-about__text">
        <h2 id="coll-about-h" class="coll-h2">{{ t('record.aboutCollection') }}</h2>
        <p v-if="meta.summaryNote" class="coll-about__summary">{{ meta.summaryNote }}</p>
        <div v-if="meta.notes?.length" class="coll-notes">
          <div class="coll-notes__label">{{ t('record.notes') }}</div>
          <ul>
            <li v-for="(note, i) in meta.notes" :key="i">{{ note }}</li>
          </ul>
        </div>
      </div>
      <dl v-if="factRows.length || meta.keywords?.length || parent" class="coll-dl">
        <template v-for="row in factRows" :key="row.label">
          <dt>{{ row.label }}</dt>
          <dd>{{ row.value }}</dd>
        </template>
        <template v-if="meta.keywords?.length">
          <dt>{{ t('record.fields.keywords') }}</dt>
          <dd class="coll-dl__keywords">
            <router-link v-for="word in meta.keywords" :key="word" :to="{ path: '/catalog', query: { q: word } }" class="coll-keyword">
              {{ word }}
            </router-link>
          </dd>
        </template>
        <template v-if="parent">
          <dt>{{ t('record.partOf') }}</dt>
          <dd><router-link :to="parentLink(parent)" class="coll-link">{{ parent.source.metadata.title }}</router-link></dd>
        </template>
        <template v-if="meta.cobissId">
          <dt>{{ t('record.fields.cobissId') }}</dt>
          <dd>{{ meta.cobissId }}</dd>
        </template>
      </dl>
    </section>

    <!-- SUB-COLLECTIONS -->
    <section v-if="subCollections.length" class="coll-subs" aria-labelledby="coll-subs-h">
      <h2 id="coll-subs-h" class="coll-h2">{{ t('collectionPage.subs') }}</h2>
      <div class="coll-subs__grid">
        <router-link v-for="sub in visibleSubs" :key="sub.id" :to="`/catalog/${sub.id}`" class="coll-sub">
          <span class="coll-sub__icon" :class="{ 'coll-sub__icon--serial': isSerial(sub) }">
            <q-icon :name="isSerial(sub) ? 'o_newspaper' : 'o_folder'" size="22px" />
          </span>
          <span class="coll-sub__text">
            <span class="coll-sub__name">{{ sub.source.metadata.title }}</span>
            <span class="coll-sub__meta">{{ subCaption(sub) }}</span>
          </span>
          <q-icon name="o_chevron_right" size="16px" class="coll-sub__chevron" />
        </router-link>
      </div>
      <q-btn
        v-if="subCollections.length > SUBS_SHOWN"
        flat
        dense
        no-caps
        :label="allSubs ? t('catalog.showLess') : t('collectionPage.showAllSubs', subCollections.length)"
        class="coll-more"
        @click="allSubs = !allSubs"
      />
    </section>

    <!-- ITEMS: the catalogue's search, scoped to this collection -->
    <section class="coll-items" aria-labelledby="coll-items-h">
      <h2 id="coll-items-h" class="coll-h2">
        {{ t('collectionPage.items') }}
        <!-- No count on the first load, rather than "0 results" -->
        <span v-if="!loading || items.length" class="coll-h2__note">· {{ t('catalog.results', total) }}<template v-if="subCollections.length">, {{ t('collectionPage.subsIncluded') }}</template></span>
      </h2>

      <div class="coll-search">
        <form class="coll-search__row" role="search" @submit.prevent="submitSearch">
          <q-input
            v-model="searchText"
            outlined
            dense
            clearable
            clear-icon="o_close"
            :placeholder="t('collectionPage.searchIn')"
            :aria-label="t('collectionPage.searchIn')"
            class="coll-search__input"
          >
            <template #prepend><q-icon name="o_search" size="18px" /></template>
          </q-input>
          <q-checkbox v-model="fullText" dense :label="t('catalog.fullText')" class="coll-search__fulltext" />
          <q-btn type="submit" unelevated no-caps color="secondary" :label="t('common.search')" class="coll-search__submit" />
        </form>
        <CatalogFilterRow :query="query" :type-options="typeOptions" :language-options="languageOptions" @patch="patch">
          <CatalogToolbar
            v-model:view="view"
            :sort="query.sort"
            :sort-options="sortOptions"
            :view-options="viewOptions"
            @sort="patch({ sort: $event })"
          />
        </CatalogFilterRow>
      </div>

      <CatalogActiveChips :chips="activeChips" @clear="clearAll" />

      <CatalogResults
        :items="items"
        :view="view"
        :loading="loading"
        :page="query.page"
        :pages="pages"
        :can-clear="hasCatalogFilters(query)"
        @page="goToPage"
        @clear="clearAll"
      />
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import { copyToClipboard, useQuasar } from 'quasar';
import { listChildren, searchItems, type RecordMetadata, type SearchHit } from 'src/api/search';
import { useCodeLabel } from 'src/composables/useCodeLabel';
import { useExtentLabel } from 'src/composables/useExtentLabel';
import { useCatalogSearch, useCatalogView } from 'src/composables/useCatalogSearch';
import { formatDate } from 'src/utils/adminFormat';
import { coverUrl, materialTone } from 'src/utils/publicRecord';
import { hasCatalogFilters } from 'src/utils/catalogQuery';
import CatalogFilterRow from 'src/components/catalog/CatalogFilterRow.vue';
import CatalogToolbar from 'src/components/catalog/CatalogToolbar.vue';
import CatalogActiveChips from 'src/components/catalog/CatalogActiveChips.vue';
import CatalogResults from 'src/components/catalog/CatalogResults.vue';

// A collection's page (design canvas: CollectionPage): title block, about with
// a facts list, sub-collections, then everything inside it with the
// catalogue's search (useCatalogSearch, scoped to this collection; its state
// lives in this page's URL).

const props = defineProps<{
  item: SearchHit;
  /** Loaded parents; the first one is the breadcrumb and "Part of" */
  parents: SearchHit[];
}>();

const { t, locale } = useI18n();
const $q = useQuasar();
const { codeLabel } = useCodeLabel();
const { extentLabel } = useExtentLabel();

const meta = computed<RecordMetadata>(() => props.item.source.metadata);
const parent = computed(() => props.parents[0] ?? null);
const cover = computed(() => coverUrl(props.item));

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
  typeOptions,
  languageOptions,
  sortOptions,
  activeChips,
  ready,
} = useCatalogSearch({ scope: () => props.item.id });
const { view, viewOptions } = useCatalogView();

/** A theme opens in the catalogue; any other collection has its own page */
function parentLink(hit: SearchHit) {
  return hit.source.metadata.collectionType === 1 ? { path: '/catalog', query: { collection: hit.id } } : `/catalog/${hit.id}`;
}

// ── Header ─────────────────────────────────────────────────────────────────
const years = computed(() => [meta.value.publicationDate1, meta.value.publicationDate2].filter(Boolean).join('–'));

const creditLine = computed(() => {
  const m = meta.value;
  const where = [m.publication?.place, years.value].filter(Boolean).join(', ');
  return [m.firstResponsibility, where].filter(Boolean).join(' · ');
});

const languages = computed(() => meta.value.language?.map(codeLabel).join(', ') ?? '');
const extent = computed(() => extentLabel(meta.value.extent) || meta.value.physicalDescription || '');

/** Everything inside, sub-collections included (the walk), without the sub-collections themselves */
const itemsCount = ref<number | null>(null);

// ── Sub-collections ────────────────────────────────────────────────────────
const SUBS_SHOWN = 9;
const SUB_FIELDS = 'metadata.title,metadata.collectionType,metadata.childrenInRecords,metadata.publicationDate1,metadata.publicationDate2';

const children = ref<SearchHit[]>([]);
const allSubs = ref(false);

const subCollections = computed(() => children.value.filter((c) => c.source.metadata.collectionType > 0));
const visibleSubs = computed(() => (allSubs.value ? subCollections.value : subCollections.value.slice(0, SUBS_SHOWN)));

function isSerial(hit: SearchHit): boolean {
  return hit.source.metadata.collectionType === 4;
}

function subCaption(hit: SearchHit): string {
  const m = hit.source.metadata;
  const count = t(isSerial(hit) ? 'catalog.childIssues' : 'catalog.childItems', m.childrenInRecords ?? 0);
  const span = [m.publicationDate1, m.publicationDate2].filter(Boolean).join('–');
  return [count, span].filter(Boolean).join(' · ');
}

// Once per instance: each record is its own page instance (MainLayout keys on the path)
async function loadChildren(id: string) {
  const [kids, inside] = await Promise.allSettled([
    // One page; a collection has a handful of direct children
    listChildren(id, { type: 'records', limit: 100, fields: SUB_FIELDS }),
    searchItems({ type: 'records', collection: id, collectionType: '0', limit: 1, fields: 'id' }),
  ]);
  if (kids.status === 'fulfilled') children.value = kids.value.hits;
  if (inside.status === 'fulfilled') itemsCount.value = inside.value.total;
}
const childrenLoaded = loadChildren(props.item.id);

// ── About ──────────────────────────────────────────────────────────────────
interface Row {
  label: string;
  value: string;
}

const factRows = computed<Row[]>(() => {
  const m = meta.value;
  const authors = m.authors
    ?.map((a) => [[a.prefix, a.familyName].filter(Boolean).join(' '), a.firstName].filter(Boolean).join(', '))
    .join('; ');
  const list: [string, string | undefined][] = [
    ['record.fields.responsibility', m.firstResponsibility || authors],
    ['record.fields.year', years.value],
    ['record.fields.place', m.publication?.place],
    ['record.fields.publisher', m.publication?.publisher],
    ['record.fields.language', languages.value],
    ['record.fields.extent', extent.value],
  ];
  return list.filter(([, v]) => v).map(([key, value]) => ({ label: t(key), value: value as string }));
});

// ── Link and citation ──────────────────────────────────────────────────────
const permalink = computed(() => `${window.location.origin}${window.location.pathname}#/catalog/${props.item.id}`);

async function copyLink() {
  await copyToClipboard(permalink.value);
  $q.notify({ message: t('record.linkCopied'), icon: 'o_link', color: 'primary' });
}

async function copyCitation() {
  const m = meta.value;
  const pub = [m.publication?.place, m.publication?.publisher].filter(Boolean).join(': ');
  const head = [m.title, [pub, years.value].filter(Boolean).join(', ')].filter(Boolean).join(', ');
  const short = permalink.value.replace(/^https?:\/\//, '').replace('/#/', '/');
  const accessed = formatDate(new Date().toISOString(), locale.value);
  await copyToClipboard(`${head}. ${t('record.citeSource')}. ${short}, ${t('record.citeAccessed', { date: accessed })}.`);
  $q.notify({ message: t('record.citationCopied'), icon: 'o_content_copy', color: 'primary' });
}

// The page (RecordDetailPage, under <Suspense> in MainLayout) renders once
// the counts, the sub-collections and the filter options are in; the items
// load on the page, under a spinner (CatalogResults). Last in setup.
await Promise.all([childrenLoaded, ready]);
</script>

<style scoped lang="sass">
// ── Header ─────────────────────────────────────────────────────────────────
.coll-head
  background: $surface
  border-bottom: 1px solid $divider

.coll-head__inner
  display: flex
  flex-direction: column
  gap: 24px
  padding-top: 24px
  padding-bottom: 44px

.coll-top
  display: flex
  align-items: center
  justify-content: space-between
  gap: 24px

.coll-crumb
  display: flex
  align-items: center
  flex-wrap: wrap
  gap: 8px
  min-width: 0
  font-size: 13.5px
  color: $muted

.coll-back
  display: inline-flex
  align-items: center
  gap: 6px
  flex-shrink: 0
  font-size: 14px
  font-weight: 600
  color: $primary
  text-decoration: none
  white-space: nowrap
  &:hover
    text-decoration: underline

.coll-crumb__link
  color: $muted
  text-decoration: none
  &:hover
    color: $primary

.coll-crumb__current
  color: $ink
  font-weight: 600

.coll-head__grid
  display: grid
  grid-template-columns: 260px minmax(0, 1fr)
  gap: 44px
  align-items: start

.coll-cover
  width: 260px
  height: 340px
  display: flex
  align-items: center
  justify-content: center
  border-radius: 10px
  border: 1px solid $divider
  background: $divider-soft
  color: $muted
  overflow: hidden
  img
    width: 100%
    height: 100%
    object-fit: cover
    display: block

.coll-head__text
  display: flex
  flex-direction: column
  gap: 14px
  min-width: 0
  padding-top: 4px

.coll-head__badges
  display: flex
  align-items: center
  gap: 8px
  flex-wrap: wrap

.coll-badge
  height: 24px
  padding: 0 10px
  border-radius: 999px
  font-size: 12px
  font-weight: 700
  letter-spacing: 0.05em
  text-transform: uppercase
  &--kind
    background: $primary
    color: #FFFFFF

.coll-head__title
  margin: 0
  font-family: $serif
  font-size: 44px
  font-weight: 600
  line-height: 1.1
  color: $primary

.coll-head__subtitle
  font-size: 19px
  line-height: 1.4
  color: $ink-soft

.coll-head__credit
  font-size: 15.5px
  line-height: 1.5
  color: $muted

.coll-facts
  display: flex
  align-items: center
  gap: 8px
  flex-wrap: wrap
  padding-top: 4px

.coll-fact
  display: inline-flex
  align-items: center
  height: 30px
  padding: 0 12px
  border-radius: 6px
  border: 1px solid $field-border
  font-size: 13.5px
  color: $ink-soft

.coll-head__actions
  display: flex
  gap: 10px
  flex-wrap: wrap
  padding-top: 8px

.coll-action
  height: 44px
  border-radius: $radius
  font-weight: 600
  &:before
    border-color: $field-border

// ── Body ───────────────────────────────────────────────────────────────────
.coll-body
  display: flex
  flex-direction: column
  gap: 56px
  padding-top: 48px
  padding-bottom: 72px

.coll-h2
  margin: 0
  font-family: $serif
  font-size: 26px
  font-weight: 600
  color: $ink

.coll-h2__note
  font-family: $typography-font-family
  font-size: 16px
  font-weight: 500
  color: $muted

// ── About ──────────────────────────────────────────────────────────────────
.coll-about
  display: grid
  grid-template-columns: minmax(0, 7fr) minmax(0, 5fr)
  gap: 48px
  align-items: start

.coll-about__text
  display: flex
  flex-direction: column
  gap: 16px

.coll-about__summary
  margin: 0
  font-size: 17px
  line-height: 1.65
  color: $ink-soft

.coll-notes
  display: flex
  flex-direction: column
  gap: 8px
  ul
    margin: 0
    padding-left: 20px
    display: flex
    flex-direction: column
    gap: 6px
    font-size: 15.5px
    line-height: 1.55
    color: $ink-soft

.coll-notes__label
  font-size: 12.5px
  font-weight: 700
  letter-spacing: 0.1em
  text-transform: uppercase
  color: $eyebrow

.coll-dl
  margin: 0
  display: grid
  grid-template-columns: 130px minmax(0, 1fr)
  column-gap: 20px
  padding: 14px 24px
  background: $surface
  border: 1px solid $divider
  border-radius: 12px
  font-size: 15px
  line-height: 1.45
  dt
    padding: 8px 0
    color: $muted
    border-bottom: 1px solid $divider-soft
  dd
    margin: 0
    padding: 8px 0
    border-bottom: 1px solid $divider-soft
    min-width: 0
    overflow-wrap: anywhere
  dt:last-of-type,
  dd:last-of-type
    border-bottom: none

.coll-dl__keywords
  display: flex
  flex-wrap: wrap
  gap: 6px

.coll-keyword
  display: inline-flex
  align-items: center
  height: 26px
  padding: 0 9px
  border-radius: 6px
  background: $soft-muted
  font-size: 13.5px
  color: $ink-soft
  text-decoration: none
  &:hover
    color: $primary

.coll-link
  color: $primary
  font-weight: 600

// ── Sub-collections ────────────────────────────────────────────────────────
.coll-subs
  display: flex
  flex-direction: column
  gap: 16px

.coll-subs__grid
  display: grid
  grid-template-columns: repeat(3, minmax(0, 1fr))
  gap: 16px

.coll-sub
  display: flex
  align-items: center
  gap: 14px
  padding: 16px 18px
  background: $surface
  border: 1px solid $divider
  border-radius: 10px
  color: $ink
  text-decoration: none
  transition: border-color 0.15s, box-shadow 0.15s
  &:hover
    border-color: $primary
    box-shadow: 0 4px 18px rgba($dark, 0.08)

.coll-sub__icon
  width: 48px
  height: 48px
  flex-shrink: 0
  display: flex
  align-items: center
  justify-content: center
  border-radius: 10px
  background: $soft-muted
  color: $primary
  &--serial
    color: $secondary

.coll-sub__text
  display: flex
  flex-direction: column
  gap: 3px
  min-width: 0
  flex-grow: 1

.coll-sub__name
  font-size: 16px
  font-weight: 600

.coll-sub__meta
  font-size: 13.5px
  color: $muted

.coll-sub__chevron
  color: $muted

.coll-more
  align-self: flex-start
  color: $primary
  font-weight: 600

// ── Items ──────────────────────────────────────────────────────────────────
.coll-items
  display: flex
  flex-direction: column
  gap: 20px

.coll-search
  display: flex
  flex-direction: column
  gap: 14px
  padding: 18px 20px
  background: $surface
  border: 1px solid $divider
  border-radius: 12px

.coll-search__row
  display: flex
  align-items: center
  gap: 14px

.coll-search__input
  flex-grow: 1
  min-width: 0
  :deep(.q-field__control)
    height: 48px
    border-radius: $radius
    background: #FFFFFF
  :deep(.q-field__marginal)
    height: 48px
  :deep(.q-field__native)
    font-size: 15px

.coll-search__fulltext
  font-size: 14.5px
  color: $ink-soft
  white-space: nowrap

.coll-search__submit
  height: 48px
  padding: 0 22px
  border-radius: $radius
  font-weight: 700

// ── Smaller screens ────────────────────────────────────────────────────────
@media (max-width: 1023px)
  .coll-head__grid
    grid-template-columns: 180px minmax(0, 1fr)
    gap: 28px
  .coll-cover
    width: 180px
    height: 236px
  .coll-about
    grid-template-columns: minmax(0, 1fr)
    gap: 28px
  .coll-subs__grid
    grid-template-columns: repeat(2, minmax(0, 1fr))

@media (max-width: 699px)
  .coll-head__inner
    padding-bottom: 28px
  .coll-head__grid
    grid-template-columns: minmax(0, 1fr)
    gap: 20px
  .coll-cover
    width: 120px
    height: 158px
  .coll-head__title
    font-size: 32px
  .coll-body
    gap: 40px
    padding-top: 32px
  .coll-subs__grid
    grid-template-columns: minmax(0, 1fr)
  .coll-dl
    grid-template-columns: minmax(0, 1fr)
    dt
      padding-bottom: 0
      border-bottom: none
  .coll-search__row
    flex-wrap: wrap
  .coll-search__input
    flex-basis: 100%
  .coll-search__submit
    margin-left: auto
</style>
