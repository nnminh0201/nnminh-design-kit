# {{APP_NAME}} (react)

Vite + React + TypeScript + Tailwind CSS v4 + shadcn/ui components, themed by the DS profile `{{DS_LABEL}}`.

| Command | Result |
|---|---|
| `npm install` | Install the pinned dependencies |
| `npm run dev` | Local server with hot reload |
| `npm run build` | Type check, then `dist/index.html`: one self-contained file (CSS and JS inlined, hash routing), opens from any folder or by double-click |
| `npm run build:handoff` | `build`, then `scripts/assert-single-file.mjs` checks that `dist/` holds HTML only and no separate `.js` (run before a handoff) |

## Where things are

| Path | What |
|---|---|
| `src/ds/{{DS_BUNDLE_FILE}}` | Copy of the DS bundle (`ds.json > css.bundle`), between the DS markers. Never edit; `sync` replaces it. |
| `src/index.css` | Imports Tailwind and the DS bundle once; maps Tailwind colours and radius to the DS alias variables. |
| `src/App.tsx` | Hash router. One route per page. |
| `src/pages/<Name>.tsx` | Pages. |
| `src/components/ui/` | shadcn/ui components as source: Button, Card (DS-adapted), Sidebar, Sheet, Separator, Tooltip, Input, Skeleton, Breadcrumb, Dropdown menu, Avatar. |
| `src/components/AppShell.tsx` | App shell from shadcn/ui components: Sidebar (`collapsible="icon"`, a Sheet on phones), header with SidebarTrigger, Breadcrumb and the light/dark toggle, footer with the version label. |
| `src/hooks/use-mobile.ts` | shadcn/ui hook the Sidebar uses. |
| `src/components/local/` | Local components, see the README there. |
| `src/lib/theming.ts` | Theming attributes on `<html>` from `ds.json > theming`. |
| `src/lib/mock.ts` | Mock data. |
| `index.html` | `<meta name="{{VERSION_META}}">` with the DS version and the footer label. |

## Adding shadcn/ui components

`components.json` is ready for `npx shadcn@latest add <component>`. The CLI may offer to write colour variables into `src/index.css`: decline, or remove them afterwards. The DS bundle already defines every alias variable for light and dark. With a shadcn-based DS profile (`ds.json > preset.name` is `shadcn`) any registry component may be added; with another DS, only components that `catalog.md > components.map` lists, or after the component gate.

## shadcn first

With a shadcn-based DS profile (the default preset of `adopt`), every first build and sketch uses shadcn/ui: the shell stays the Sidebar shell above, screens use shadcn/ui components and blocks (`dashboard-01`, `sidebar-07`, `login-03`…), and nothing in the shell is hand-made markup. A part shadcn/ui has no component for goes through the component gate of `prototype`.

When the CLI cannot reach the registry (offline or a closed network), copy the source from `https://raw.githubusercontent.com/shadcn-ui/ui/main/apps/v4/registry/new-york-v4/ui/<name>.tsx`, change the import paths to `@/components/ui/…` and `@/lib/utils`, and replace any default-palette colour (such as a black overlay) with the DS alias or token (`bg-scrim`).
