<template>
  <div class="frow">
    <label class="frow__field">
      <span class="frow__label">{{ t('catalog.groups.type') }}</span>
      <q-select
        :model-value="query.materialType"
        :options="typeOptions"
        multiple
        outlined
        dense
        emit-value
        map-options
        option-value="value"
        option-label="label"
        :display-value="chosen(query.materialType, typeOptions)"
        dropdown-icon="o_expand_more"
        class="frow__select"
        @update:model-value="emit('patch', { materialType: $event ?? [] })"
      />
    </label>
    <label class="frow__field">
      <span class="frow__label">{{ t('catalog.groups.language') }}</span>
      <q-select
        :model-value="query.language"
        :options="languageOptions"
        multiple
        outlined
        dense
        emit-value
        map-options
        option-value="value"
        option-label="label"
        :display-value="chosen(query.language, languageOptions)"
        dropdown-icon="o_expand_more"
        class="frow__select"
        @update:model-value="emit('patch', { language: $event ?? [] })"
      />
    </label>
    <div class="frow__field">
      <span class="frow__label">{{ t('catalog.groups.period') }}</span>
      <YearRangeInput :year-from="query.yearFrom" :year-to="query.yearTo" @patch="emit('patch', $event)" />
    </div>
    <div class="frow__spacer" />
    <slot />
  </div>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n';
import type { CatalogQuery } from 'src/utils/catalogQuery';
import type { FacetOption } from 'src/components/catalog/CatalogFilterPanel.vue';
import YearRangeInput from 'src/components/catalog/YearRangeInput.vue';

// The catalogue's filters as one row of selects (design canvas: CollectionPage,
// the items' filter bar). Same query and patches as the Refine column. The
// default slot goes on the right (sort and view).

defineProps<{
  query: CatalogQuery;
  typeOptions: FacetOption[];
  languageOptions: FacetOption[];
}>();

const emit = defineEmits<{ (e: 'patch', patch: Partial<CatalogQuery>): void }>();

const { t } = useI18n();

function chosen(values: string[], options: FacetOption[]): string {
  if (!values.length) return t('catalog.any');
  return values.map((v) => options.find((o) => o.value === v)?.label ?? v).join(', ');
}
</script>

<style scoped lang="sass">
.frow
  display: flex
  align-items: flex-end
  gap: 14px
  flex-wrap: wrap

.frow__field
  display: flex
  flex-direction: column
  gap: 5px

.frow__label
  font-size: 13px
  font-weight: 600
  color: $muted

.frow__select
  width: 200px
  :deep(.q-field__control)
    height: 40px
    min-height: 40px
    border-radius: $radius
    background: #FFFFFF
  :deep(.q-field__native)
    font-size: 14px
    min-height: 40px
    padding: 0
    white-space: nowrap
    overflow: hidden
    text-overflow: ellipsis
  :deep(.q-field__marginal)
    height: 40px

.frow__spacer
  flex-grow: 1

@media (max-width: 599px)
  .frow__field,
  .frow__select
    width: 100%
  .frow__spacer
    display: none
</style>
