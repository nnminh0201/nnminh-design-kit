<!-- shadcn-vue sheet (new-york-v4) from unovue/shadcn-vue@834601f, MIT. Added as source so the app builds without the shadcn-vue CLI. Only kit edits: import paths, and the overlay uses bg-scrim (DS token) instead of a raw black. -->
<script setup lang="ts">
import type { DialogCloseProps } from "reka-ui"
import { DialogClose } from "reka-ui"

const props = defineProps<DialogCloseProps>()
</script>

<template>
  <DialogClose
    data-slot="sheet-close"
    v-bind="props"
  >
    <slot />
  </DialogClose>
</template>
