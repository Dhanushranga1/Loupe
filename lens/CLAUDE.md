# lens (dashboard)

- Vite, React, TypeScript, Tailwind. Not Next.js.
- New pages: `/new-feature <name> --lens` creates `src/features/<name>/`.
- Features never import each other. Shared UI: `src/components/ui/`. Shared
  logic: `src/lib/`. `src/pages/` is legacy: add nothing there.
- All server access goes through a feature's `api.ts` using `lib/http.ts`.
- Response types must match the server's schemas; check the endpoint.
- Before finishing: `npm run check` (lint, format, boundaries, build).
