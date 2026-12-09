<template>
  <!-- Nothing found -->
  <div v-if="!loading && items.length === 0 && !hideEmpty" class="cat-empty">
    <q-icon name="o_search_off" size="36px" class="cat-empty__icon" />
    <div class="cat-empty__title">{{ t('catalog.empty') }}</div>
    <div class="cat-empty__hint">{{ t('catalog.emptyHint') }}</div>
    <q-btn v-if="canClear" outline no-caps color="primary" :label="t('catalog.clearAll')" class="q-mt-md" @click="emit('clear')" />
  </div>

  <!-- First load: a spinner where the results will be. A reload keeps the old hits, dimmed. -->
  <div v-else-if="loading && items.length === 0" class="cat-wait">
    <q-spinner size="36px" color="primary" />
  </div>

  <!-- Grid -->
  <div v-else-if="view === 'grid'" class="cat-grid" :class="{ 'cat-grid--loading': loading }">
    <router-link v-for="item in items" :key="item.id" :to="`/catalog/${item.id}`" class="cat-card">
      <span class="cat-card__cover">
        <img v-if="coverUrl(item)" :src="coverUrl(item)" alt="" loading="lazy" />
        <q-icon v-else :name="materialIcon(item.source.metadata.materialType)" size="28px" class="cat-card__cover-icon" />
        <q-badge v-if="isCollection(item)" class="cat-bubble cat-bubble--cover">
          <q-icon name="o_folder" size="16px" />
          <span class="cat-bubble__kind">{{ bubbleKind(item) }}</span>
          <span class="cat-bubble__rule" aria-hidden="true" />
          <span class="cat-bubble__count">{{ bubbleCount(item) }}</span>
        </q-badge>
        <q-badge
          v-else-if="item.source.metadata.materialType"
          class="badge-soft cat-type"
          :class="`badge-soft--${materialTone(item.source.metadata.materialType)}`"
        >
          {{ codeLabel(item.source.metadata.materialType) }}
        </q-badge>
      </span>
      <span class="cat-card__body">
        <span class="cat-card__title">{{ item.source.metadata.title }}</span>
        <span class="cat-card__creator">{{ creatorLine(item) }}</span>
        <!-- A collection: its years and material type; the extent and scans live on its children -->
        <span v-if="isCollection(item)" class="cat-card__foot">
          <span>{{ yearSpan(item) }}</span>
          <span>{{ typeLabel(item) }}</span>
        </span>
        <span v-else class="cat-card__foot">
          <span>{{ item.source.metadata.publicationDate1 }}</span>
          <span v-if="hasNoFiles(item)" class="cat-card__unscanned">{{ t('catalog.notScanned') }}</span>
          <span v-else>{{ extentLabel(item.source.metadata.extent) }}</span>
        </span>
      </span>
    </router-link>
  </div>

  <!-- List -->
  <div v-else class="cat-list" :class="{ 'cat-grid--loading': loading }">
    <router-link v-for="item in items" :key="item.id" :to="`/catalog/${item.id}`" class="cat-row">
      <span class="cat-row__cover">
        <img v-if="coverUrl(item)" :src="coverUrl(item)" alt="" loading="lazy" />
        <q-icon v-else :name="materialIcon(item.source.metadata.materialType)" size="26px" />
      </span>
      <span class="cat-row__text">
        <span v-if="isCollection(item)" class="cat-row__meta">
          <q-badge class="cat-bubble">
            <q-icon name="o_folder" size="16px" />
            <span class="cat-bubble__kind">{{ bubbleKind(item) }}</span>
            <span class="cat-bubble__rule" aria-hidden="true" />
            <span class="cat-bubble__count">{{ bubbleCount(item) }}</span>
          </q-badge>
          <span v-if="yearSpan(item)" class="cat-row__year">{{ yearSpan(item) }}</span>
          <span v-if="typeLabel(item)" class="cat-row__year">{{ typeLabel(item) }}</span>
        </span>
        <span v-else class="cat-row__meta">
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
    <span class="cat-pages__caption">{{ t('catalog.pageOf', { page, pages, size: CATALOG_PAGE_SIZE }) }}</span>
    <q-pagination
      :model-value="page"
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
      @update:model-value="emit('page', $event)"
    />
  </nav>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n';
import type { SearchHit } from 'src/api/search';
import { useCodeLabel } from 'src/composables/useCodeLabel';
import { useExtentLabel } from 'src/composables/useExtentLabel';
import { CATALOG_PAGE_SIZE } from 'src/composables/useCatalogSearch';
import { coverUrl, creatorLine, hasNoFiles, materialIcon, materialTone } from 'src/utils/publicRecord';

// The catalogue's results (design canvas: Catalogue board): fixed 3:4 covers
// in a grid, or a list, then the pagination. Used by the catalogue and by a
// collection page.

defineProps<{
  items: SearchHit[];
  view: 'grid' | 'list';
  loading: boolean;
  page: number;
  pages: number;
  /** Offer "Clear filters" when nothing is found */
  canClear: boolean;
  /** Show nothing instead of "No results" (e.g. a collection holding only sub-collections) */
  hideEmpty?: boolean;
}>();

const emit = defineEmits<{
  (e: 'page', page: number): void;
  (e: 'clear'): void;
}>();

const { t } = useI18n();
const { codeLabel } = useCodeLabel();
const { extentLabel } = useExtentLabel();

// A collection or serial looks like any item; only its bubble stands out
// (design canvas: Catalogue B3): "COLLECTION | 412 items", "SERIAL | 2318 issues".

function isCollection(hit: SearchHit): boolean {
  return (hit.source.metadata.collectionType ?? 0) > 0;
}

function isSerial(hit: SearchHit): boolean {
  return hit.source.metadata.collectionType === 4;
}

function bubbleKind(hit: SearchHit): string {
  return t(isSerial(hit) ? 'catalog.bubble.serial' : 'catalog.bubble.collection');
}

function bubbleCount(hit: SearchHit): string {
  return t(isSerial(hit) ? 'catalog.childIssues' : 'catalog.childItems', hit.source.metadata.childrenInRecords ?? 0);
}

function yearSpan(hit: SearchHit): string {
  const m = hit.source.metadata;
  return [m.publicationDate1, m.publicationDate2].filter(Boolean).join('–');
}

function typeLabel(hit: SearchHit): string {
  const type = hit.source.metadata.materialType;
  return type ? codeLabel(type) : '';
}
</script>

<style scoped lang="sass">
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

// The collection / serial bubble: a navy pill, the count in gold. On a cover
// it gets a paper outline and a soft shadow to stand off the scan.
.cat-bubble
  display: inline-flex
  align-items: center
  gap: 6px
  height: 30px
  padding: 0 10px 0 8px
  border-radius: 999px
  background: $primary
  color: #fff
  font-size: 12.5px
  font-weight: 700
  line-height: 1
  white-space: nowrap
  &--cover
    position: absolute
    top: 10px
    left: 10px
    max-width: calc(100% - 20px)
    border: 2px solid $surface
    box-shadow: 0 2px 8px rgba($dark, 0.28)

.cat-bubble__kind
  text-transform: uppercase
  letter-spacing: 0.02em

.cat-bubble__rule
  width: 1px
  height: 14px
  background: rgba(255, 255, 255, 0.35)

.cat-bubble__count
  font-weight: 600
  color: #E9C77B
  overflow: hidden
  text-overflow: ellipsis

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

// ── First load, empty, pagination ──────────────────────────────────────────
.cat-wait
  display: flex
  justify-content: center
  padding: 80px 0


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
