<template>
  <div class="cat-tools">
    <slot />
    <label class="cat-tools__sort">
      <span class="cat-tools__label">{{ t('catalog.sortBy') }}</span>
      <q-select
        :model-value="sort"
        :options="sortOptions"
        outlined
        dense
        emit-value
        map-options
        dropdown-icon="o_expand_more"
        class="cat-tool"
        @update:model-value="emit('sort', $event)"
      />
    </label>
    <q-btn-toggle
      :model-value="view"
      outline
      unelevated
      dense
      toggle-color="primary"
      color="primary"
      :options="viewOptions"
      class="cat-tool cat-view"
      :aria-label="t('catalog.view')"
      @update:model-value="emit('update:view', $event)"
    />
  </div>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n';
import type { CatalogQuery } from 'src/utils/catalogQuery';

// Sort and grid / list above the catalogue's results. The default slot comes
// first (the catalogue puts its "Refine" button for phones there).

defineProps<{
  sort: CatalogQuery['sort'];
  sortOptions: { label: string; value: string }[];
  view: 'grid' | 'list';
  viewOptions: { value: string; icon: string; attrs: Record<string, string> }[];
}>();

const emit = defineEmits<{
  (e: 'sort', sort: CatalogQuery['sort']): void;
  (e: 'update:view', view: 'grid' | 'list'): void;
}>();

const { t } = useI18n();
</script>

<style scoped lang="sass">
.cat-tools
  display: flex
  align-items: center
  gap: 10px
  flex-wrap: wrap

.cat-tools__sort
  display: flex
  align-items: center
  gap: 10px

.cat-tools__label
  font-size: 13.5px
  color: $muted

// Also styles the slotted Refine button (`.cat-tool--btn`)
.cat-tools :deep(.cat-tool)
  .q-field__control
    height: 40px
    min-height: 40px
    border-radius: $radius
    background: $surface
    &:before
      border-color: $field-border
  .q-field__native
    font-size: 14px
    font-weight: 600
    color: $primary
    padding: 0
  .q-field__marginal
    height: 40px
  &.cat-tool--btn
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
</style>
