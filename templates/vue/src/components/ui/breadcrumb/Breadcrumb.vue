<!-- shadcn-vue breadcrumb (new-york-v4) from unovue/shadcn-vue@834601f, MIT. Added as source so the app builds without the shadcn-vue CLI. Only kit edit: import paths. Take a new copy from upstream rather than editing. -->
<script lang="ts" setup>
import type { HTMLAttributes } from "vue"

const props = defineProps<{
  class?: HTMLAttributes["class"]
}>()
</script>

<template>
  <nav
    aria-label="breadcrumb"
    data-slot="breadcrumb"
    :class="props.class"
  >
    <slot />
  </nav>
</template>
