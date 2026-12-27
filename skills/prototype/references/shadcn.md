# shadcn-based DS

Read this only when `ds.json > preset.name` is `shadcn`.

**shadcn-based DS** (`ds.json > preset.name` is `shadcn`, the kit default for projects without their own DS): every first build uses shadcn. `react` and `vue` apps: shadcn/ui or shadcn-vue components from `src/components/ui` and the names in `components.map`; start a new layout from the matching shadcn block (`dashboard-01`, `sidebar-07`, `login-03`, …) rather than hand-made markup; keep the app shell (`AppShell`: Sidebar, SidebarInset, Breadcrumb). A registry component the app does not have yet: add it (`npx shadcn@latest add <name>`, or copy it as the template README says) before writing your own; only what shadcn has no component for goes to the component gate (step 4). `html` apps: the DS classes, which follow the shadcn recipes. A project with its own DS (another `preset`, or none) never switches to shadcn.
