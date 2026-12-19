<!-- shadcn-vue sheet (new-york-v4) from unovue/shadcn-vue@834601f, MIT. Added as source so the app builds without the shadcn-vue CLI. Only kit edits: import paths, and the overlay uses bg-scrim (DS token) instead of a raw black. -->
<script setup lang="ts">
import type { DialogTriggerProps } from "reka-ui"
import { DialogTrigger } from "reka-ui"

const props = defineProps<DialogTriggerProps>()
</script>

<template>
  <DialogTrigger
    data-slot="sheet-trigger"
    v-bind="props"
  >
    <slot />
  </DialogTrigger>
</template>
