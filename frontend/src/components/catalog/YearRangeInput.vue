<template>
  <div class="years">
    <q-input
      :model-value="from"
      outlined
      dense
      inputmode="numeric"
      mask="####"
      :placeholder="t('catalog.yearFrom')"
      :aria-label="t('catalog.yearFromLabel')"
      class="years__input"
      @update:model-value="from = String($event ?? '')"
      @blur="commit"
      @keydown.enter.prevent="commit"
    />
    <span aria-hidden="true" class="years__dash">–</span>
    <q-input
      :model-value="to"
      outlined
      dense
      inputmode="numeric"
      mask="####"
      :placeholder="t('catalog.yearTo')"
      :aria-label="t('catalog.yearToLabel')"
      class="years__input"
      @update:model-value="to = String($event ?? '')"
      @blur="commit"
      @keydown.enter.prevent="commit"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';

// Years from–to (design canvas: CollectionPage, CatalogTheme9). The search
// takes only 4-digit years, so a half-typed year is not sent: the range is
// applied on Enter or when the field loses focus.

const props = defineProps<{ yearFrom: string; yearTo: string }>();

const emit = defineEmits<{ (e: 'patch', patch: { yearFrom: string; yearTo: string }): void }>();

const { t } = useI18n();

const from = ref(props.yearFrom);
const to = ref(props.yearTo);

watch(
  () => [props.yearFrom, props.yearTo],
  ([f, tt]) => {
    from.value = f ?? '';
    to.value = tt ?? '';
  },
);

const valid = (y: string) => y === '' || /^\d{4}$/.test(y);

function commit() {
  if (!valid(from.value) || !valid(to.value)) return;
  // A reversed range is read the way it was meant
  let [f, tt] = [from.value, to.value];
  if (f && tt && f > tt) [f, tt] = [tt, f];
  if (f === props.yearFrom && tt === props.yearTo) return;
  emit('patch', { yearFrom: f, yearTo: tt });
}
</script>

<style scoped lang="sass">
.years
  display: flex
  align-items: center
  gap: 8px

.years__input
  width: 96px
  :deep(.q-field__control)
    height: 40px
    min-height: 40px
    border-radius: $radius
    background: #FFFFFF
  :deep(.q-field__native)
    font-size: 14px

.years__dash
  color: $muted
</style>
