---
paths:
  - "frontend/**"
  - "admin_frontend/**"
---

# Frontend (React + TypeScript + MUI, Vite)

- Strict typing; shared types in `src/types/`. RTK Query for server state (`useLazyGetXQuery`, `useXMutation`),
  `useState` for local state.
- Snackbar for success/error feedback; always handle loading + error states.
- Reuse existing components (`CustomGrid`, table patterns); handlers named `handleActionName`; `useNavigate()` for routing.
- `admin_frontend` mirrors `frontend` patterns, plus admin-level permission checks and audit logging.

<!-- TODO(Balaji): lint/format commands, i18n rules, permission-gating helper to use -->
