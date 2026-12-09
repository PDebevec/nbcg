<template>
  <!-- HEADER (design canvas: Serial16) -->
  <section class="ser-head" aria-labelledby="ser-h">
    <div class="site-container ser-head__inner">
      <div class="ser-top">
        <nav class="ser-crumb" :aria-label="t('nav.breadcrumb')">
          <router-link to="/" class="ser-crumb__link">{{ t('nav.home') }}</router-link>
          <span aria-hidden="true">/</span>
          <router-link :to="parent ? parentLink(parent) : '/catalog'" class="ser-crumb__link">
            {{ parent ? parent.source.metadata.title : t('catalog.title') }}
          </router-link>
          <span aria-hidden="true">/</span>
          <span class="ser-crumb__current">{{ meta.title }}</span>
        </nav>
        <router-link to="/catalog" class="ser-back">
          <q-icon name="o_arrow_back" size="16px" />
          {{ t('record.backToResults') }}
        </router-link>
      </div>

      <div class="ser-head__grid">
        <div class="ser-front">
          <img v-if="front" :src="front" alt="" />
          <q-icon v-else name="o_newspaper" size="36px" />
        </div>
        <div class="ser-head__text">
          <div class="ser-head__badges">
            <q-badge class="ser-badge ser-badge--kind">{{ t('catalog.scope.serial.kicker') }}</q-badge>
            <q-badge v-if="meta.materialType" class="badge-soft ser-badge" :class="`badge-soft--${materialTone(meta.materialType)}`">
              {{ codeLabel(meta.materialType) }}
            </q-badge>
          </div>
          <h1 id="ser-h" class="ser-head__title">{{ meta.title }}</h1>
          <div v-if="subline" class="ser-head__sub">{{ subline }}</div>
        </div>
        <form class="ser-search" role="search" @submit.prevent="searchSerial">
          <label :for="searchId" class="ser-search__label">{{ t('serialPage.searchTitle') }}</label>
          <div class="ser-search__row">
            <q-input
              :id="searchId"
              v-model="searchText"
              outlined
              dense
              :placeholder="t('serialPage.searchPlaceholder')"
              class="ser-search__input"
            />
            <q-btn type="submit" unelevated no-caps color="secondary" :label="t('common.search')" class="ser-search__submit" />
          </div>
          <q-checkbox v-model="searchFullText" dense :label="t('serialPage.searchText')" class="ser-search__ft" />
        </form>
      </div>
    </div>
  </section>

  <div class="site-container ser-body">
    <div v-if="!firstYear" class="ser-empty">
      <span class="ser-empty__title">{{ t('serialPage.noIssues') }}</span>
    </div>

    <template v-else>
      <!-- YEARS, one row per decade -->
      <nav class="ser-years" aria-labelledby="ser-years-h">
        <h2 id="ser-years-h" class="ser-eyebrow">{{ t('serialPage.years') }}</h2>
        <div class="ser-years__table">
          <div v-for="decade in decades" :key="decade.start" class="ser-decade">
            <span class="ser-decade__label">{{ t('serialPage.decade', { d: decade.start }) }}</span>
            <div class="ser-decade__years">
              <template v-for="y in decade.years" :key="y.year">
                <q-btn
                  v-if="y.inRange"
                  flat
                  dense
                  no-caps
                  :label="String(y.year)"
                  class="ser-year"
                  :class="{ 'ser-year--on': y.year === year }"
                  :aria-pressed="y.year === year ? 'true' : 'false'"
                  @click="pickYear(y.year)"
                />
                <span v-else class="ser-year ser-year--off" aria-hidden="true" />
              </template>
            </div>
          </div>
        </div>
      </nav>

      <!-- THE YEAR -->
      <section class="ser-year-view" aria-labelledby="ser-year-h">
        <div class="ser-year-view__head">
          <h2 id="ser-year-h" class="ser-year-view__title">
            {{ year }}
            <span class="ser-year-view__note">
              <template v-if="volumeLabel">· {{ volumeLabel }} </template>· {{ t('catalog.childIssues', yearIssues.length) }}
            </span>
          </h2>
          <div class="ser-year-view__nav">
            <q-btn
              outline
              no-caps
              icon="o_chevron_left"
              :label="String(year - 1)"
              :disable="year <= firstYear"
              :aria-label="t('serialPage.prevYear')"
              class="ser-nav"
              @click="pickYear(year - 1)"
            />
            <q-btn
              outline
              no-caps
              icon-right="o_chevron_right"
              :label="String(year + 1)"
              :disable="year >= lastYear"
              :aria-label="t('serialPage.nextYear')"
              class="ser-nav"
              @click="pickYear(year + 1)"
            />
          </div>
        </div>

        <!-- Another year: its real calendars (the days are known, only the issues are not), dimmed -->
        <div v-if="yearLoading" class="ser-months ser-months--loading" aria-hidden="true">
          <div v-for="month in months" :key="month.index" class="ser-month">
            <div class="ser-month__head">
              <span class="ser-month__name">{{ month.name }}</span>
            </div>
            <div class="ser-cal">
              <span v-for="(d, i) in weekdays" :key="`w${i}`" class="ser-cal__wd">{{ d }}</span>
              <template v-for="(cell, i) in month.cells" :key="i">
                <span v-if="!cell.day" class="ser-cal__blank" />
                <span v-else class="ser-cal__day">{{ cell.day }}</span>
              </template>
            </div>
          </div>
        </div>

        <div v-else-if="!yearIssues.length" class="ser-empty">
          <span class="ser-empty__title">{{ t('serialPage.noIssuesYear', { year }) }}</span>
          <span class="ser-empty__hint">{{ t('serialPage.noIssuesHint') }}</span>
        </div>

        <template v-else>
          <div class="ser-months">
            <div v-for="month in months" :key="month.index" class="ser-month">
              <div class="ser-month__head">
                <span class="ser-month__name">{{ month.name }}</span>
                <span class="ser-month__count">{{ t('catalog.childIssues', month.count) }}</span>
              </div>
              <div class="ser-cal">
                <span v-for="(d, i) in weekdays" :key="`w${i}`" class="ser-cal__wd" aria-hidden="true">{{ d }}</span>
                <template v-for="(cell, i) in month.cells" :key="i">
                  <span v-if="!cell.day" class="ser-cal__blank" />
                  <router-link
                    v-else-if="cell.issues.length === 1"
                    :to="`/catalog/${cell.issues[0]!.id}`"
                    class="ser-cal__day ser-cal__day--issue"
                    :aria-label="issueLabel(cell.issues[0]!)"
                    :title="issueLabel(cell.issues[0]!)"
                  >
                    {{ cell.day }}
                  </router-link>
                  <q-btn
                    v-else-if="cell.issues.length > 1"
                    unelevated
                    dense
                    :label="String(cell.day)"
                    class="ser-cal__day ser-cal__day--issue ser-cal__day--many"
                    :aria-label="t('serialPage.issuesOnDay', { count: cell.issues.length, day: cell.day })"
                  >
                    <q-menu anchor="bottom middle" self="top middle">
                      <q-list dense class="ser-menu">
                        <q-item v-for="issue in cell.issues" :key="issue.id" clickable :to="`/catalog/${issue.id}`">
                          <q-item-section>{{ issueLabel(issue) }}</q-item-section>
                        </q-item>
                      </q-list>
                    </q-menu>
                  </q-btn>
                  <span v-else class="ser-cal__day">{{ cell.day }}</span>
                </template>
              </div>
              <div v-if="month.dayless.length" class="ser-month__dayless">
                <span>{{ t('serialPage.dayNotGiven') }}:</span>
                <router-link v-for="issue in month.dayless" :key="issue.id" :to="`/catalog/${issue.id}`" class="ser-link">
                  {{ issueNumber(issue) }}
                </router-link>
              </div>
            </div>
          </div>

          <div v-if="undated.length" class="ser-undated">
            <span class="ser-undated__label">{{ t('serialPage.dateNotGiven') }}</span>
            <router-link v-for="issue in undated" :key="issue.id" :to="`/catalog/${issue.id}`" class="ser-link">
              {{ issueLabel(issue) }}
            </router-link>
          </div>
        </template>
      </section>
    </template>

    <!-- ABOUT -->
    <section v-if="meta.summaryNote || aboutRows.length || meta.notes?.length" class="ser-about" aria-labelledby="ser-about-h">
      <h2 id="ser-about-h" class="ser-about__title">{{ t('serialPage.about') }}</h2>
      <p v-if="meta.summaryNote" class="ser-about__text">{{ meta.summaryNote }}</p>
      <ul v-if="meta.notes?.length" class="ser-about__notes">
        <li v-for="(note, i) in meta.notes" :key="i">{{ note }}</li>
      </ul>
      <dl v-if="aboutRows.length" class="ser-dl">
        <template v-for="row in aboutRows" :key="row.label">
          <dt>{{ row.label }}</dt>
          <dd>{{ row.value }}</dd>
        </template>
      </dl>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useI18n } from 'vue-i18n';
import { searchItems, type RecordMetadata, type SearchHit } from 'src/api/search';
import { useCodeLabel } from 'src/composables/useCodeLabel';
import { dateLocale } from 'src/utils/adminFormat';
import { coverUrl, materialTone } from 'src/utils/publicRecord';
import { EMPTY_CATALOG_QUERY, toRouteQuery } from 'src/utils/catalogQuery';

// A serial's page (design canvas: Serial16, ANNO-style): title block with a
// search across all issues, the years from the first to the last issue online
// (one row per decade), then the chosen year as twelve month calendars. The
// year's issues come from `issueYearFrom/To` (their `issue.date`); the year is
// in the URL (?year=).

const props = defineProps<{
  item: SearchHit;
  /** Loaded parents; the first one is the breadcrumb */
  parents: SearchHit[];
}>();

const route = useRoute();
const router = useRouter();
const { t, locale } = useI18n();
const { codeLabel } = useCodeLabel();

const meta = computed<RecordMetadata>(() => props.item.source.metadata);
const parent = computed(() => props.parents[0] ?? null);
const searchId = 'ser-search-q';

const ISSUE_FIELDS = 'metadata.title,metadata.issue,file_attachments.id,file_attachments.fileType,file_attachments.role';
/** Requests per year at most: 1,000 issues, more than a daily paper prints */
const MAX_YEAR_PAGES = 10;

/** A theme opens in the catalogue; any other collection has its own page */
function parentLink(hit: SearchHit) {
  return hit.source.metadata.collectionType === 1 ? { path: '/catalog', query: { collection: hit.id } } : `/catalog/${hit.id}`;
}

function yearOf(date: string | undefined): number | null {
  const m = date?.match(/^(\d{4})/);
  return m ? Number(m[1]) : null;
}

// ── Span: first and last issue online ──────────────────────────────────────
const firstIssue = ref<SearchHit | null>(null);
const lastIssue = ref<SearchHit | null>(null);

const firstYear = computed(() => yearOf(firstIssue.value?.source.metadata.issue?.date) ?? 0);
const lastYear = computed(() => yearOf(lastIssue.value?.source.metadata.issue?.date) ?? firstYear.value);

// Once per instance (each record is its own page instance: MainLayout keys on
// the path), awaited at the end of setup: the span decides the year table.
async function loadSpan(id: string) {
  try {
    const base = { type: 'records' as const, collection: id, sort: 'issueDate' as const, limit: 1, fields: ISSUE_FIELDS };
    const first = await searchItems(base);
    firstIssue.value = first.hits[0] ?? null;
    // No descending sort: the last issue is the last page of one
    if (first.total > 1) {
      const last = await searchItems({ ...base, page: first.total });
      lastIssue.value = last.hits[0] ?? null;
    } else {
      lastIssue.value = firstIssue.value;
    }
  } catch {
    // keep what loaded; without a first issue the page says there are none
  }
}
const spanLoaded = loadSpan(props.item.id);

const front = computed(() => coverUrl(props.item) ?? (lastIssue.value ? coverUrl(lastIssue.value) : null));

const subline = computed(() => {
  const m = meta.value;
  const pub = [m.publication?.place, m.publication?.publisher].filter(Boolean).join(': ');
  const span = firstYear.value ? (lastYear.value > firstYear.value ? `${firstYear.value}–${lastYear.value}` : String(firstYear.value)) : '';
  return [m.subtitle, pub, span || [m.publicationDate1, m.publicationDate2].filter(Boolean).join('–')].filter(Boolean).join(' · ');
});

// ── Search across all issues: the catalogue scoped to this serial ──────────
const searchText = ref('');
const searchFullText = ref(true);

function searchSerial() {
  const q = searchText.value.trim();
  if (!q) return;
  void router.push({
    path: '/catalog',
    query: toRouteQuery({ ...EMPTY_CATALOG_QUERY, collection: props.item.id, q, fullText: searchFullText.value }),
  });
}

// ── The chosen year (?year=, else the last year with issues) ───────────────
const year = computed(() => {
  const asked = Number(route.query.year);
  if (Number.isInteger(asked) && asked >= firstYear.value && asked <= lastYear.value) return asked;
  return lastYear.value;
});

function pickYear(y: number) {
  void router.push({ query: { ...route.query, year: String(y) } });
}

const decades = computed(() => {
  if (!firstYear.value) return [];
  const rows: { start: number; years: { year: number; inRange: boolean }[] }[] = [];
  for (let start = Math.floor(firstYear.value / 10) * 10; start <= lastYear.value; start += 10) {
    rows.push({
      start,
      years: Array.from({ length: 10 }, (_, i) => {
        const y = start + i;
        return { year: y, inRange: y >= firstYear.value && y <= lastYear.value };
      }),
    });
  }
  return rows;
});

const yearIssues = ref<SearchHit[]>([]);
const yearLoading = ref(false);
let yearRequest = 0;
watch(
  [() => props.item.id, year],
  async ([id, y]) => {
    const request = ++yearRequest;
    yearIssues.value = [];
    if (!y) return;
    yearLoading.value = true;
    const found: SearchHit[] = [];
    try {
      for (let page = 1; page <= MAX_YEAR_PAGES; page++) {
        const result = await searchItems({
          type: 'records',
          collection: id,
          issueYearFrom: String(y),
          issueYearTo: String(y),
          sort: 'issueDate',
          limit: 100,
          page,
          fields: ISSUE_FIELDS,
        });
        if (request !== yearRequest) return;
        found.push(...result.hits);
        if (page >= result.pages) break;
      }
      yearIssues.value = found;
    } catch {
      if (request === yearRequest) yearIssues.value = found;
    } finally {
      if (request === yearRequest) yearLoading.value = false;
    }
  },
  { immediate: true },
);

// ── Calendars ──────────────────────────────────────────────────────────────
interface Cell {
  day: number | null;
  issues: SearchHit[];
}

/** Monday first, narrow names in the page's language */
const weekdays = computed(() =>
  Array.from({ length: 7 }, (_, i) =>
    new Date(2024, 0, 1 + i).toLocaleDateString(dateLocale(locale.value), { weekday: 'narrow' }),
  ),
);

function monthName(index: number): string {
  const name = new Date(2024, index, 1).toLocaleDateString(dateLocale(locale.value), { month: 'long' });
  return name.charAt(0).toUpperCase() + name.slice(1);
}

const months = computed(() => {
  const y = year.value;
  return Array.from({ length: 12 }, (_, m) => {
    const prefix = `${y}-${String(m + 1).padStart(2, '0')}`;
    const inMonth = yearIssues.value.filter((hit) => hit.source.metadata.issue?.date?.startsWith(prefix));
    const dayless = inMonth.filter((hit) => hit.source.metadata.issue?.date === prefix);
    const lead = (new Date(y, m, 1).getDay() + 6) % 7;
    const days = new Date(y, m + 1, 0).getDate();
    const cells: Cell[] = Array.from({ length: lead }, () => ({ day: null, issues: [] }));
    for (let d = 1; d <= days; d++) {
      const date = `${prefix}-${String(d).padStart(2, '0')}`;
      cells.push({ day: d, issues: inMonth.filter((hit) => hit.source.metadata.issue?.date === date) });
    }
    return { index: m, name: monthName(m), count: inMonth.length, cells, dayless };
  });
});

/** Issues of the year with only the year, or a date that is not YYYY-MM[-DD] */
const undated = computed(() =>
  yearIssues.value.filter((hit) => !/^\d{4}-\d{2}(-\d{2})?$/.test(hit.source.metadata.issue?.date ?? '')),
);

/** "God. 28" or "God. 28–29" when the volume changes within the year */
const volumeLabel = computed(() => {
  const volumes = [...new Set(yearIssues.value.map((hit) => hit.source.metadata.issue?.volume).filter(Boolean))];
  if (!volumes.length) return '';
  const v = volumes.length > 1 ? `${volumes[0]}–${volumes[volumes.length - 1]}` : volumes[0];
  return t('serialPage.volume', { v });
});

function issueNumber(hit: SearchHit): string {
  const n = hit.source.metadata.issue?.number;
  return n ? `${t('record.numberShort')} ${n}` : hit.source.metadata.title;
}

function issueLabel(hit: SearchHit): string {
  const date = hit.source.metadata.issue?.date;
  return [issueNumber(hit), date].filter(Boolean).join(', ');
}

// ── About ──────────────────────────────────────────────────────────────────
const aboutRows = computed(() => {
  const m = meta.value;
  const list: [string, string | undefined][] = [
    ['record.fields.numbering', m.numberingAndDates],
    ['record.fields.language', m.language?.map(codeLabel).join(', ')],
    ['record.fields.issn', m.issn?.join(', ')],
    ['record.fields.cobissId', m.cobissId],
  ];
  return list.filter(([, v]) => v).map(([key, value]) => ({ label: t(key), value: value as string }));
});

// The page (RecordDetailPage, under <Suspense> in MainLayout) renders once the
// span is in, so the year table and the year's head are final. The year's
// issues load on the page, over its calendars (dimmed meanwhile). Last in setup.
await spanLoaded;
</script>

<style scoped lang="sass">
// ── Header ─────────────────────────────────────────────────────────────────
.ser-head
  background: $surface
  border-bottom: 1px solid $divider

.ser-head__inner
  display: flex
  flex-direction: column
  gap: 16px
  padding-top: 20px
  padding-bottom: 24px

.ser-top
  display: flex
  align-items: center
  justify-content: space-between
  gap: 24px

.ser-crumb
  display: flex
  align-items: center
  flex-wrap: wrap
  gap: 8px
  min-width: 0
  font-size: 13.5px
  color: $muted

.ser-crumb__link
  color: $muted
  text-decoration: none
  &:hover
    color: $primary

.ser-crumb__current
  color: $ink
  font-weight: 600

.ser-back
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

.ser-head__grid
  display: grid
  grid-template-columns: 96px minmax(0, 1fr) 440px
  gap: 24px
  align-items: center

.ser-front
  width: 96px
  height: 128px
  display: flex
  align-items: center
  justify-content: center
  border-radius: 6px
  border: 1px solid $divider
  background: $divider-soft
  color: $muted
  overflow: hidden
  img
    width: 100%
    height: 100%
    object-fit: cover
    object-position: top
    display: block

.ser-head__text
  display: flex
  flex-direction: column
  gap: 8px
  min-width: 0

.ser-head__badges
  display: flex
  align-items: center
  gap: 8px
  flex-wrap: wrap

.ser-badge
  height: 24px
  padding: 0 10px
  border-radius: 999px
  font-size: 12px
  font-weight: 700
  letter-spacing: 0.05em
  text-transform: uppercase
  &--kind
    background: $eyebrow
    color: #FFFFFF

.ser-head__title
  margin: 0
  font-family: $serif
  font-size: 34px
  font-weight: 600
  line-height: 1.08
  color: $primary

.ser-head__sub
  font-size: 15.5px
  color: $ink-soft

.ser-search
  display: flex
  flex-direction: column
  gap: 8px
  padding: 16px 18px
  background: $paper-deep
  border-radius: 10px

.ser-search__label
  font-size: 14px
  font-weight: 700

.ser-search__row
  display: flex
  gap: 8px

.ser-search__input
  flex-grow: 1
  min-width: 0
  :deep(.q-field__control)
    height: 44px
    border-radius: $radius
    background: #FFFFFF

.ser-search__submit
  height: 44px
  padding: 0 16px
  border-radius: $radius
  font-weight: 700

.ser-search__ft
  font-size: 13.5px
  color: $ink-soft

// ── Body ───────────────────────────────────────────────────────────────────
.ser-body
  display: flex
  flex-direction: column
  gap: 28px
  padding-top: 28px
  padding-bottom: 64px

.ser-empty
  display: flex
  flex-direction: column
  gap: 6px
  padding: 28px
  background: $surface
  border: 1px dashed $field-border
  border-radius: 12px

.ser-empty__title
  font-family: $serif
  font-size: 20px
  font-weight: 600

.ser-empty__hint
  font-size: 15px
  color: $muted

.ser-eyebrow
  margin: 0
  font-size: 12.5px
  font-weight: 700
  letter-spacing: 0.1em
  text-transform: uppercase
  color: $eyebrow

// ── Years ──────────────────────────────────────────────────────────────────
.ser-years
  display: flex
  flex-direction: column
  gap: 10px

.ser-years__table
  border: 1px solid $divider
  border-bottom: none

.ser-decade
  display: grid
  grid-template-columns: 80px minmax(0, 1fr)
  border-bottom: 1px solid $divider

.ser-decade__label
  display: flex
  align-items: center
  padding: 0 10px
  font-family: $serif
  font-size: 15px
  font-weight: 600
  background: $paper-deep
  border-right: 1px solid $divider

.ser-decade__years
  display: grid
  grid-template-columns: repeat(10, minmax(0, 1fr))

.ser-year
  height: 38px
  border-radius: 0
  border-right: 1px solid $divider-soft
  background: $surface
  color: $primary
  font-size: 14px
  font-weight: 600
  &--on
    background: $primary
    color: #FFFFFF
  &--off
    background: $paper

// ── The year ───────────────────────────────────────────────────────────────
.ser-year-view
  display: flex
  flex-direction: column
  gap: 16px

.ser-year-view__head
  display: flex
  align-items: flex-end
  justify-content: space-between
  gap: 20px
  flex-wrap: wrap
  padding-bottom: 14px
  border-bottom: 1px solid $divider

.ser-year-view__title
  margin: 0
  font-family: $serif
  font-size: 34px
  font-weight: 600
  line-height: 1.1

.ser-year-view__note
  font-family: $typography-font-family
  font-size: 16px
  font-weight: 500
  color: $muted

.ser-year-view__nav
  display: flex
  gap: 8px

.ser-nav
  height: 40px
  border-radius: $radius
  font-weight: 600
  &:before
    border-color: $field-border

.ser-months
  display: grid
  grid-template-columns: repeat(4, minmax(0, 1fr))
  gap: 14px

.ser-months--loading
  opacity: 0.5
  transition: opacity 0.15s

.ser-month
  display: flex
  flex-direction: column
  gap: 8px
  padding: 12px 12px 10px
  background: $surface
  border: 1px solid $divider

.ser-month__head
  display: flex
  align-items: baseline
  justify-content: space-between
  gap: 8px

.ser-month__name
  font-family: $serif
  font-size: 16px
  font-weight: 600

.ser-month__count
  font-size: 12px
  color: $muted

.ser-cal
  display: grid
  grid-template-columns: repeat(7, minmax(0, 1fr))
  gap: 2px

.ser-cal__wd
  text-align: center
  font-size: 11px
  font-weight: 700
  color: $muted
  text-transform: uppercase

.ser-cal__day
  display: flex
  align-items: center
  justify-content: center
  min-height: 30px
  font-size: 12.5px
  color: #B3AA98
  &--issue
    border-radius: 6px
    background: $primary
    color: #FFFFFF
    font-weight: 700
    text-decoration: none
    &:hover
      background: $eyebrow
  &--many
    padding: 0
    min-width: 0
    box-shadow: inset 0 -3px 0 $gold

.ser-month__dayless
  display: flex
  flex-wrap: wrap
  gap: 4px 8px
  padding-top: 6px
  border-top: 1px solid $divider-soft
  font-size: 12.5px
  color: $muted

.ser-undated
  display: flex
  align-items: center
  flex-wrap: wrap
  gap: 8px 20px
  padding: 14px 18px
  background: $surface
  border: 1px solid $divider
  border-radius: 10px
  font-size: 14.5px

.ser-undated__label
  font-weight: 700

.ser-link
  color: $primary
  font-weight: 600
  text-decoration: none
  &:hover
    text-decoration: underline

.ser-menu
  min-width: 200px

// ── About ──────────────────────────────────────────────────────────────────
.ser-about
  display: flex
  flex-direction: column
  gap: 10px
  max-width: 860px
  padding-top: 20px
  border-top: 1px solid $divider

.ser-about__title
  margin: 0
  font-family: $serif
  font-size: 20px
  font-weight: 600

.ser-about__text
  margin: 0
  font-size: 15px
  line-height: 1.6
  color: $ink-soft

.ser-about__notes
  margin: 0
  padding-left: 20px
  font-size: 15px
  line-height: 1.55
  color: $ink-soft

.ser-dl
  margin: 0
  display: grid
  grid-template-columns: 140px minmax(0, 1fr)
  gap: 6px 20px
  font-size: 15px
  dt
    color: $muted
  dd
    margin: 0
    overflow-wrap: anywhere

// ── Smaller screens ────────────────────────────────────────────────────────
@media (max-width: 1023px)
  .ser-head__grid
    grid-template-columns: 96px minmax(0, 1fr)
  .ser-search
    grid-column: 1 / -1
  .ser-months
    grid-template-columns: repeat(3, minmax(0, 1fr))

@media (max-width: 699px)
  .ser-top .ser-back
    display: none
  .ser-head__grid
    grid-template-columns: 64px minmax(0, 1fr)
    gap: 16px
  .ser-front
    width: 64px
    height: 86px
  .ser-head__title
    font-size: 26px
  .ser-decade
    grid-template-columns: 64px minmax(0, 1fr)
  .ser-decade__years
    grid-template-columns: repeat(5, minmax(0, 1fr))
  .ser-months
    grid-template-columns: repeat(2, minmax(0, 1fr))
  .ser-cal__day
    min-height: 36px
  .ser-year-view__title
    font-size: 28px
  .ser-dl
    grid-template-columns: minmax(0, 1fr)

@media (max-width: 399px)
  .ser-months
    grid-template-columns: minmax(0, 1fr)
</style>
