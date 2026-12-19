// App shell built from shadcn/ui components (the sidebar-07 block, trimmed): collapsible Sidebar (icons only when
// collapsed, a Sheet on phones), SidebarInset with a header (SidebarTrigger, Breadcrumb, light/dark toggle), footer
// with the version label. Every shell part is a shadcn/ui component from src/components/ui; add more with
// `npx shadcn@latest add <name>` (see README), never hand-made shell markup.
// When catalog.md > components.map names other shell components (the DS is not shadcn-based), use them instead.
import { House, Moon, Settings } from "lucide-react"
import { NavLink, Outlet, useLocation } from "react-router"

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

export function AppShell() {
  const canToggle = (THEMING.mode?.values?.length ?? 0) > 1
  const { pathname } = useLocation()
  const current = NAV.find((n) => (n.end ? pathname === n.to : pathname.startsWith(n.to))) ?? NAV[0]

  return (
    <SidebarProvider>
      <Sidebar collapsible="icon">
        <SidebarHeader>
          <SidebarMenu>
            <SidebarMenuItem>
              <SidebarMenuButton size="lg" asChild>
                <NavLink to="/">
                  <span className="flex aspect-square size-8 items-center justify-center rounded-lg bg-sidebar-primary text-sidebar-primary-foreground font-semibold">
                    {APP_NAME.slice(0, 1)}
                  </span>
                  <span className="truncate font-semibold">{APP_NAME}</span>
                </NavLink>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarHeader>
        <SidebarContent>
          <SidebarGroup>
            <SidebarGroupContent>
              <SidebarMenu>
                {NAV.map((n) => (
                  <SidebarMenuItem key={n.to}>
                    <SidebarMenuButton asChild isActive={n === current} tooltip={n.label}>
                      <NavLink to={n.to} end={n.end}>
                        <n.icon aria-hidden="true" />
                        <span>{n.label}</span>
                      </NavLink>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                ))}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        </SidebarContent>
        <SidebarRail />
      </Sidebar>

      <SidebarInset>
        <header className="sticky top-0 z-10 flex h-14 shrink-0 items-center gap-2 border-b bg-background px-4">
          <SidebarTrigger className="-ml-1" aria-label="Show or hide the navigation" />
          <Separator orientation="vertical" className="mr-2 data-[orientation=vertical]:h-4" />
          <Breadcrumb className="mr-auto min-w-0">
            <BreadcrumbList>
              <BreadcrumbItem>
                <BreadcrumbPage>{current.label}</BreadcrumbPage>
              </BreadcrumbItem>
            </BreadcrumbList>
          </Breadcrumb>
          {canToggle && (
            <Button variant="ghost" size="icon" aria-label="Switch light or dark mode" title="Light or dark mode" onClick={toggleMode}>
              <Moon aria-hidden="true" />
            </Button>
          )}
        </header>

        <main className="min-w-0 flex-1 p-4 md:p-6">
          <div className="mx-auto flex max-w-5xl flex-col gap-4">
            <Outlet />
          </div>
        </main>

        <footer className="flex flex-wrap justify-between gap-2 border-t px-6 py-3 text-xs text-muted-foreground">
          <span>
            {APP_NAME} · prototype · <span data-mock="true">mock data</span>
          </span>
          <span className="app-version">{versionLabel()}</span>
        </footer>
      </SidebarInset>
    </SidebarProvider>
  )
}
