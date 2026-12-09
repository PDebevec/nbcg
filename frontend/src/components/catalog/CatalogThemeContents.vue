<template>
  <section class="contents" aria-labelledby="contents-h">
    <div class="contents__head">
      <h2 id="contents-h" class="contents__title">{{ heading }}</h2>
      <span class="contents__legend">
        <span v-if="hasSerials" class="contents__key">
          <span class="contents__swatch contents__swatch--serial" aria-hidden="true" />{{ t('catalog.scope.serial.kicker') }}
        </span>
        <span v-if="hasCollections" class="contents__key">
          <span class="contents__swatch" aria-hidden="true" />{{ t('catalog.scope.collection.kicker') }}
        </span>
      </span>
    </div>
    <div class="contents__cards">
      <router-link
        v-for="child in children"
        :key="child.id"
        :to="{ path: '/catalog', query: { collection: child.id } }"
        class="contents__card"
        :class="{ 'contents__card--serial': isSerial(child) }"
      >
        <span class="contents__name">{{ child.source.metadata.title }}</span>
        <span class="contents__count">
          {{ t(isSerial(child) ? 'catalog.childIssues' : 'catalog.childItems', child.source.metadata.childrenInRecords ?? 0) }}
        </span>
      </router-link>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';
import type { SearchHit } from 'src/api/search';

// The sub-collections and serials directly inside the collection the catalogue
// is scoped to (design canvas: CatalogTheme9). A card scopes the catalogue to
// that child; it becomes a link to the child's own page once those exist.

const props = defineProps<{
  /** Direct children with collectionType > 0 */
  children: SearchHit[];
  heading: string;
}>();

const { t } = useI18n();

function isSerial(hit: SearchHit): boolean {
  return hit.source.metadata.collectionType === 4;
}

const hasSerials = computed(() => props.children.some(isSerial));
const hasCollections = computed(() => props.children.some((c) => !isSerial(c)));
</script>

<style scoped lang="sass">
.contents
  display: flex
  flex-direction: column
  gap: 12px
  padding-bottom: 22px
  border-bottom: 1px solid $divider

.contents__head
  display: flex
  align-items: baseline
  justify-content: space-between
  flex-wrap: wrap
  gap: 8px 16px

.contents__title
  margin: 0
  font-size: 17px
  font-weight: 700
  color: $ink

.contents__legend
  display: flex
  gap: 14px
  font-size: 12.5px
  color: $muted

.contents__key
  display: inline-flex
  align-items: center
  gap: 6px

.contents__swatch
  width: 10px
  height: 10px
  border-radius: 3px
  background: $primary
  &--serial
    background: $secondary

.contents__cards
  display: grid
  grid-template-columns: repeat(auto-fill, minmax(170px, 1fr))
  gap: 12px

.contents__card
  display: flex
  flex-direction: column
  gap: 6px
  min-height: 92px
  padding: 14px
  background: $surface
  border: 1px solid $divider
  border-top: 4px solid $primary
  border-radius: $radius
  color: $ink
  text-decoration: none
  transition: border-color 0.15s, box-shadow 0.15s
  &--serial
    border-top-color: $secondary
  &:hover
    border-color: $primary
    box-shadow: 0 4px 18px rgba($dark, 0.08)
  &--serial:hover
    border-top-color: $secondary

.contents__name
  font-family: $serif
  font-size: 16px
  font-weight: 600
  line-height: 1.25
  color: $primary

.contents__count
  margin-top: auto
  font-size: 13px
  color: $muted

// Phones: one scrolling row instead of a grid
@media (max-width: 599px)
  .contents__cards
    display: flex
    overflow-x: auto
    scroll-snap-type: x mandatory
    padding-bottom: 4px
  .contents__card
    flex: 0 0 200px
    scroll-snap-align: start
</style>
