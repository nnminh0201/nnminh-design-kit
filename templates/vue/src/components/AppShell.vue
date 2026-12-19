<script setup lang="ts">
// App shell built from shadcn-vue components (the sidebar-07 block, trimmed): collapsible Sidebar (icons only when
// collapsed, a Sheet on phones), SidebarInset with a header (SidebarTrigger, Breadcrumb, light/dark toggle), footer
// with the version label. Every shell part is a shadcn-vue component from src/components/ui; add more with
// `npx shadcn-vue@latest add <name>` (see README), never hand-made shell markup.
// When catalog.md > components.map names other shell components (the DS is not shadcn-based), use them instead.
import { House, Moon, Settings } from "@lucide/vue"
import { computed } from "vue"
import { RouterLink, RouterView, useRoute } from "vue-router"
import { Breadcrumb, BreadcrumbItem, BreadcrumbList, BreadcrumbPage } from "@/components/ui/breadcrumb"
import { Button } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarRail,
  SidebarTrigger,
} from "@/components/ui/sidebar"
import { THEMING, toggleMode, versionLabel } from "@/lib/theming"

const APP_NAME = "{{APP_NAME}}"
const NAV = [
  { to: "/", label: "Home", icon: House, end: true },
  { to: "/settings", label: "Settings", icon: Settings, end: false },
]
const canToggle = (THEMING.mode?.values?.length ?? 0) > 1
const label = versionLabel()
const route = useRoute()
const current = computed(() => NAV.find((n) => (n.end ? route.path === n.to : route.path.startsWith(n.to))) ?? NAV[0])
</script>

<template>
  <SidebarProvider>
    <Sidebar collapsible="icon">
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton size="lg" as-child>
              <RouterLink to="/">
                <span class="flex aspect-square size-8 items-center justify-center rounded-lg bg-sidebar-primary text-sidebar-primary-foreground font-semibold">
                  {{ APP_NAME.slice(0, 1) }}
                </span>
                <span class="truncate font-semibold">{{ APP_NAME }}</span>
              </RouterLink>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupContent>
            <SidebarMenu>
              <SidebarMenuItem v-for="n in NAV" :key="n.to">
                <SidebarMenuButton as-child :is-active="n === current" :tooltip="n.label">
                  <RouterLink :to="n.to">
                    <component :is="n.icon" aria-hidden="true" />
                    <span>{{ n.label }}</span>
                  </RouterLink>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>
      <SidebarRail />
    </Sidebar>

    <SidebarInset>
      <header class="sticky top-0 z-10 flex h-14 shrink-0 items-center gap-2 border-b bg-background px-4">
        <SidebarTrigger class="-ml-1" aria-label="Show or hide the navigation" />
        <Separator orientation="vertical" class="mr-2 data-[orientation=vertical]:h-4" />
        <Breadcrumb class="mr-auto min-w-0">
          <BreadcrumbList>
            <BreadcrumbItem>
              <BreadcrumbPage>{{ current.label }}</BreadcrumbPage>
            </BreadcrumbItem>
          </BreadcrumbList>
        </Breadcrumb>
        <Button v-if="canToggle" variant="ghost" size="icon" aria-label="Switch light or dark mode" title="Light or dark mode" @click="toggleMode">
          <Moon aria-hidden="true" />
        </Button>
      </header>

      <main class="min-w-0 flex-1 p-4 md:p-6">
        <div class="mx-auto flex max-w-5xl flex-col gap-4">
          <RouterView />
        </div>
      </main>

      <footer class="flex flex-wrap justify-between gap-2 border-t px-6 py-3 text-xs text-muted-foreground">
        <span>{{ APP_NAME }} · prototype · <span data-mock="true">mock data</span></span>
        <span class="app-version">{{ label }}</span>
      </footer>
    </SidebarInset>
  </SidebarProvider>
</template>
