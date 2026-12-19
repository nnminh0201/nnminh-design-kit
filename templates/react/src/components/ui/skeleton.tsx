// shadcn/ui skeleton (new-york-v4) from shadcn-ui/ui@b37b8de, MIT. Added as source so the app builds without the shadcn CLI.
// Colours come from the DS alias variables through the Tailwind theme in src/index.css. Only kit edit: import paths. Take a new copy from upstream rather than editing.
import { cn } from "@/lib/utils"

function Skeleton({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="skeleton"
      className={cn("animate-pulse rounded-md bg-accent", className)}
      {...props}
    />
  )
}

export { Skeleton }
