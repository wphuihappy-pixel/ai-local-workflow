# Design Document — Todo App Validation

## Overview

**Purpose**: Deliver a minimal Todo CRUD web application to validate the cc-sdd development pipeline end-to-end.

**Users**: A single user managing their task list in a browser tab. No authentication, no multi-user.

**Impact**: Greenfield — no existing system to modify.

### Goals
- CRUD operations on todo items with immediate UI feedback
- Data persists across browser sessions via localStorage
- Status-based filtering (All / Active / Completed)
- Clean, working implementation suitable as pipeline validation

### Non-Goals
- Server-side storage or sync
- User authentication or multi-tenancy
- Due dates, priorities, tags, or categories
- Drag-and-drop reordering
- Accessibility beyond basic semantic HTML
- Responsive/mobile-optimized layout (desktop-first)

## Boundary Commitments

### This Spec Owns
- Todo item data model and its lifecycle (create, read, update, delete)
- Client-side state management for the todo list
- localStorage read/write for persistence
- UI rendering of the todo list, input form, and filter controls
- Input validation (non-empty todo text)

### Out of Boundary
- Any server or API layer
- Authentication, authorization, sessions
- Multi-user data isolation
- Data export, import, or backup
- Analytics or telemetry

### Allowed Dependencies
- React 19 (UI framework)
- TypeScript (type safety)
- Vite (build tooling)
- Tailwind CSS v4 (styling)
- Vitest + React Testing Library (testing)
- Playwright (E2E, optional for this validation)

### Revalidation Triggers
- Data model changes (new fields on Todo)
- Storage backend change (localStorage → API)
- New user-facing features that cross into Out of Boundary scope

## Architecture

### Architecture Pattern & Boundary Map

```mermaid
graph TB
    Browser[Browser]
    Browser --> React[React App]
    React --> TodoInput[TodoInput]
    React --> TodoList[TodoList]
    React --> TodoFilter[TodoFilter]
    TodoList --> TodoItem[TodoItem]
    React --> UseTodos[useTodos Hook]
    UseTodos --> Storage[Storage Service]
    Storage --> LocalStorage[localStorage]
```

Standard React single-page application. Unidirectional data flow: user actions → hook dispatch → state update → re-render. The `useTodos` hook owns all state and exposes action functions. Components are pure presentational except for local input state in `TodoInput`.

### Technology Stack

| Layer | Choice / Version | Role in Feature | Notes |
|-------|------------------|-----------------|-------|
| Frontend | React 19 + TypeScript | UI components and state management | Strict mode, no `any` |
| Build | Vite 6 | Dev server and production bundling | Fast HMR |
| Styling | Tailwind CSS v4 | Utility-first styling | Minimal custom CSS |
| Persistence | localStorage | Client-side data storage | Wrapped in storage service for testability |
| Testing | Vitest + React Testing Library | Unit and component tests | |
| E2E (optional) | Playwright | Critical user flow validation | |

## File Structure Plan

```
src/
├── App.tsx                  # Root component, composes TodoInput + TodoFilter + TodoList
├── main.tsx                 # React DOM entry point, renders App
├── index.css                # Tailwind directives and minimal global styles
├── components/
│   ├── TodoInput.tsx        # Text input + submit button, local input state, validation
│   ├── TodoList.tsx         # Renders filtered list of TodoItem components, empty state
│   ├── TodoItem.tsx         # Single todo row: toggle checkbox, text, delete button
│   └── TodoFilter.tsx       # Filter bar: All/Active/Completed buttons + active count
├── hooks/
│   └── useTodos.ts          # Core state hook: CRUD actions, filter state, persistence
├── lib/
│   └── storage.ts           # localStorage wrapper: load/save with JSON serialization
└── types/
    └── todo.ts              # Todo type definition and filter enum
tests/
├── components/
│   ├── TodoInput.test.tsx
│   ├── TodoList.test.tsx
│   ├── TodoItem.test.tsx
│   └── TodoFilter.test.tsx
├── hooks/
│   └── useTodos.test.ts
└── lib/
    └── storage.test.ts
e2e/
└── todo.spec.ts             # Playwright: create→toggle→filter→delete flow
```

### Modified Files
- None — greenfield project.

## Requirements Traceability

| Req | Summary | Components | Interfaces |
|-----|---------|------------|------------|
| 1 | View Todo List | TodoList, TodoItem | useTodos.todos, useTodos.filteredTodos |
| 2 | Create Todo Item | TodoInput | useTodos.addTodo(text: string) |
| 3 | Update Todo Status | TodoItem | useTodos.toggleTodo(id: string) |
| 4 | Delete Todo Item | TodoItem | useTodos.deleteTodo(id: string) |
| 5 | Data Persistence | useTodos, storage | storage.load() / storage.save(todos) |
| 6 | Filter by Status | TodoFilter | useTodos.filter, useTodos.setFilter(), useTodos.activeCount |

## Components and Interfaces

| Component | Domain | Intent | Req | Key Dependencies | Contracts |
|-----------|--------|--------|-----|------------------|-----------|
| App | UI | Root layout, composes children | all | useTodos (P0) | State |
| TodoInput | UI | Text input with submit | 2 | useTodos.addTodo (P0) | — |
| TodoList | UI | Renders filtered todo items | 1 | useTodos.filteredTodos (P0) | — |
| TodoItem | UI | Single todo: display, toggle, delete | 1, 3, 4 | useTodos.toggleTodo, deleteTodo (P0) | — |
| TodoFilter | UI | Status filter + active count | 6 | useTodos.filter, setFilter, activeCount (P0) | — |
| useTodos | Logic | All todo state and actions | all | storage (P0) | State |
| storage | Data | localStorage read/write | 5 | none | State |

### Logic Layer

#### useTodos Hook

| Field | Detail |
|-------|--------|
| Intent | Central state management for todo list |
| Requirements | 1, 2, 3, 4, 5, 6 |

**Responsibilities & Constraints**
- Owns the array of Todo items and the active filter
- All mutations go through this hook; components never mutate directly
- Calls storage.save on every mutation synchronously
- Initializes from storage.load on mount
- Derives `filteredTodos` and `activeCount` from current state

**Dependencies**
- Outbound: storage.load / storage.save (P0)

**Contracts**: State [x]

```typescript
type Filter = 'all' | 'active' | 'completed';

interface UseTodosReturn {
  todos: Todo[];
  filteredTodos: Todo[];
  filter: Filter;
  activeCount: number;
  addTodo: (text: string) => void;
  toggleTodo: (id: string) => void;
  deleteTodo: (id: string) => void;
  setFilter: (filter: Filter) => void;
}
```

#### storage Service

| Field | Detail |
|-------|--------|
| Intent | Abstract localStorage access for testability |
| Requirements | 5 |

**Dependencies**
- External: browser localStorage API (P0)

**Contracts**: State [x]

```typescript
interface StorageService {
  load(): Todo[];
  save(todos: Todo[]): void;
}
```

## Data Models

### Domain Model

**Todo** — the sole aggregate. Complete ownership of its fields.

### Logical Data Model

```typescript
interface Todo {
  id: string;        // crypto.randomUUID()
  text: string;      // non-empty, trimmed
  completed: boolean; // default false
  createdAt: number;  // Date.now()
}
```

**Invariants**:
- `id` is unique within the list
- `text` is never empty or whitespace-only after trim
- `completed` is always boolean
- No duplicate checks needed (single user, local only)

**Consistency**: Single synchronous thread — no concurrent mutation concerns.

### Data Contracts

**Storage format** (localStorage key: `"todos"`):
```typescript
// Serialized as JSON array of Todo objects
type StoredData = Todo[];
```

On load failure (corrupted JSON, missing key): return empty array `[]`.

## Error Handling

### Error Strategy
Client-only app with minimal error surface. Input validation is the primary error path.

### Error Categories

| Category | Scenario | Response |
|----------|----------|----------|
| Input validation | Empty or whitespace-only text | Show inline error, disable submit |
| Storage read | Corrupted localStorage JSON | Silently reset to empty array, log warning |
| Storage write | Quota exceeded | Log error, user can continue (data lost on reload) |

## Testing Strategy

### Unit Tests
- `storage.load()` returns parsed todos or empty array on failure
- `storage.save()` writes JSON to localStorage
- `useTodos.addTodo` adds item with correct defaults
- `useTodos.toggleTodo` flips completed flag
- `useTodos.deleteTodo` removes item by id
- `useTodos.setFilter` updates filter state

### Component Tests
- `TodoInput` renders input and button, fires addTodo on submit, blocks empty submit
- `TodoList` renders items from filteredTodos, shows empty state when list is empty
- `TodoItem` displays text and checkbox, fires toggle on click, fires delete on button click
- `TodoFilter` shows active count, highlights active filter, fires setFilter on click

### E2E Tests (optional)
- Create todo → verify it appears → toggle complete → filter active → filter completed → delete → verify empty state
