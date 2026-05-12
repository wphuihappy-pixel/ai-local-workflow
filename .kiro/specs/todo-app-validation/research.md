# Research Log — Todo App Validation

## Discovery Scope
Minimal — simple greenfield CRUD app for pipeline validation. No external APIs, no complex integration.

## Key Findings

### Architecture Pattern
**Decision**: Standard React SPA with unidirectional data flow. No router needed (single view).

**Rationale**: Simplest pattern that satisfies all requirements. Component tree is small enough (5 components, 1 hook) that context or state management libraries are unnecessary overhead.

### Persistence Strategy
**Decision**: localStorage via a thin wrapper service (`lib/storage.ts`).

**Alternatives considered**:
- IndexedDB: Overkill for <100KB of JSON todo data. Added complexity for schema migrations.
- sessionStorage: Data lost on tab close, violates Req 5 persistence requirement.
- Server API: Out of scope for validation project (see Boundary Commitments).

**Risk**: localStorage quota (~5MB) is not a concern for todo data. Corrupted JSON is handled by falling back to empty array.

### Build Tooling
**Decision**: Vite 6 + React 19 + TypeScript strict mode.

**Rationale**: Vite is the current React community standard, zero-config for TypeScript. No need for Next.js since there's no routing, SSR, or API routes in scope.

## Design Decisions Log

| Decision | Date | Rationale |
|----------|------|-----------|
| React SPA over Next.js | 2026-05-12 | Single view, no routing, no SSR needed |
| localStorage over IndexedDB | 2026-05-12 | Simplicity, sufficient capacity |
| useReducer in useTodos hook | 2026-05-12 | Predictable state transitions, easy testing |
| crypto.randomUUID() for IDs | 2026-05-12 | No external UUID dependency, browser-native |
| Tailwind CSS v4 | 2026-05-12 | Fast styling, no CSS file management overhead |

## Risks
- **localStorage corruption**: Mitigated by try/catch in storage.load, returning empty array on failure
- **No TypeScript strict for CI**: Must include `tsc --noEmit` in CI pipeline to enforce type safety during implementation
