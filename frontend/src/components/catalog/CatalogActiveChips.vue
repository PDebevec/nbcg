<template>
  <div v-if="chips.length" class="cat-chips">
    <span class="cat-chips__label">{{ t('catalog.activeFilters') }}</span>
    <q-chip
      v-for="chip in chips"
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
    <q-btn flat dense no-caps :label="t('catalog.clearAll')" class="cat-chips__clear" @click="emit('clear')" />
  </div>
</template>

<script setup lang="ts">
import { useI18n } from 'vue-i18n';
import type { CatalogChip } from 'src/composables/useCatalogSearch';

// Active filters as removable chips, with Clear filters at the end.

defineProps<{ chips: CatalogChip[] }>();

const emit = defineEmits<{ (e: 'clear'): void }>();

const { t } = useI18n();
</script>

<style scoped lang="sass">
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
</style>
