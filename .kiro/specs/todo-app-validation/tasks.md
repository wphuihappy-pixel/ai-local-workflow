# Implementation Plan — Todo App Validation

## Phase 1: Foundation

- [x] 1. Project scaffolding
- [x] 1.1 Scaffold Vite + React + TypeScript project
  - Initialize with `npm create vite@latest` using React + TypeScript template
  - Install dependencies: react, react-dom
  - Install dev dependencies: vitest, @testing-library/react, @testing-library/jest-dom, jsdom, tailwindcss, @tailwindcss/vite
  - Project builds and dev server starts without errors
  - _Requirements: 1_

- [x] 1.2 Configure Tailwind CSS and base styles
  - Add Tailwind Vite plugin to vite.config.ts
  - Add `@import "tailwindcss"` to index.css
  - Set minimal base styles (body background, font family)
  - Tailwind utility classes render correctly in dev server
  - _Requirements: 1_

- [x] 2. Types and data layer
- [x] 2.1 Define Todo type and Filter type
  - Todo interface: id (string), text (string), completed (boolean), createdAt (number)
  - Filter type: union of 'all' | 'active' | 'completed'
  - Types are exported from types/todo.ts and importable by other modules
  - _Requirements: 1, 6_
  - _Boundary: types/todo.ts_

- [x] 2.2 Build storage service
  - load() reads "todos" key from localStorage, parses JSON, returns Todo[]
  - load() returns empty array when key is missing or JSON is corrupted
  - save(todos) serializes array to JSON and writes to localStorage key "todos"
  - Corrupted data fallback verified via devtools: manually insert bad JSON, reload, verify empty array returned
  - _Requirements: 5_
  - _Boundary: lib/storage.ts_

- [x] 3. State management
- [x] 3.1 Build useTodos hook
  - Initializes state from storage.load() on mount via lazy initializer
  - addTodo(text): rejects empty/whitespace-only input (throws or returns error), otherwise creates Todo with crypto.randomUUID(), trimmed text, completed=false, createdAt=Date.now()
  - toggleTodo(id): flips completed flag for matching todo
  - deleteTodo(id): removes matching todo from array
  - setFilter(filter): updates current filter state
  - Derives filteredTodos: all todos when filter='all', only incomplete when 'active', only complete when 'completed'
  - Derives activeCount: count of todos where completed=false
  - Calls storage.save(todos) after every mutation (add, toggle, delete)
  - Returns typed UseTodosReturn interface matching design contract
  - _Requirements: 1, 2, 3, 4, 5, 6_
  - _Boundary: hooks/useTodos.ts_

## Phase 2: Core UI

- [x] 4. UI Components — independent leaf components, built in parallel
- [x] 4.1 (P) Build TodoInput component
  - Renders text input and a submit button
  - Maintains local input state, validates non-empty trimmed text before calling addTodo
  - Displays inline validation message when user tries to submit empty text
  - Clears input field after successful addTodo call
  - Refuses submission while input is empty or whitespace-only
  - _Requirements: 2_
  - _Boundary: components/TodoInput.tsx_

- [x] 4.2 (P) Build TodoItem component
  - Accepts todo object plus onToggle/onDelete callbacks as props
  - Renders checkbox (checked = todo.completed), todo text, and delete button
  - Completed todo text renders with line-through and dimmed color
  - Checkbox change fires onToggle(todo.id), delete button fires onDelete(todo.id)
  - _Requirements: 1, 3, 4_
  - _Boundary: components/TodoItem.tsx_

- [x] 4.3 (P) Build TodoFilter component
  - Renders three filter buttons: All, Active, Completed
  - Currently active filter button is visually highlighted
  - Displays "{N} item(s) left" count of active (incomplete) todos
  - Clicking a filter button calls onFilterChange with the corresponding Filter value
  - _Requirements: 6_
  - _Boundary: components/TodoFilter.tsx_

- [x] 5. UI Components — dependent components
- [x] 5.1 Build TodoList component
  - Accepts filteredTodos array and toggleTodo/deleteTodo callbacks as props
  - Maps each todo to a TodoItem component with required props
  - When filteredTodos is empty, renders a human-readable empty state message
  - When a filter other than 'all' is active and list is empty, message reflects the active filter
  - _Requirements: 1, 6_
  - _Boundary: components/TodoList.tsx_

- [x] 6. App integration
- [x] 6.1 Build App root component
  - Calls useTodos hook to get state and action functions
  - Composes layout: TodoInput at top, TodoFilter below, TodoList at bottom
  - Passes correct props from useTodos to each child component
  - Full application renders without console errors and all CRUD operations work end-to-end in browser
  - _Requirements: 1, 2, 3, 4, 6_
  - _Boundary: App.tsx_

- [x] 6.2 Build main.tsx entry point
  - Imports App component, renders it with createRoot into the DOM element with id "root"
  - Application loads in browser with no console errors and full functionality available
  - _Requirements: 1_
  - _Boundary: main.tsx_

## Phase 3: Validation

- [x] 7. Unit and component tests — all test sub-tasks are independently parallel
- [x] 7.1 (P) Write storage service tests
  - Test: load returns parsed Todo[] from valid localStorage JSON
  - Test: load returns empty array when "todos" key is missing
  - Test: load returns empty array when stored JSON is malformed
  - Test: save writes correctly serialized JSON to localStorage under "todos" key
  - All tests pass with `vitest run`
  - _Requirements: 5_

- [x] 7.2 (P) Write useTodos hook tests
  - Test: addTodo appends todo with correct id, text, and default fields
  - Test: addTodo rejects empty or whitespace-only text
  - Test: toggleTodo flips completed field of matching todo
  - Test: deleteTodo removes matching todo from array
  - Test: setFilter changes filter and filteredTodos updates accordingly
  - Test: activeCount equals number of incomplete todos
  - Test: state persists across hook re-initialization (simulate via storage mock)
  - All tests pass with `vitest run`
  - _Requirements: 1, 2, 3, 4, 5, 6_

- [x] 7.3 (P) Write TodoInput component tests
  - Test: renders input field and submit button
  - Test: typing text and clicking submit calls addTodo with trimmed value
  - Test: clicking submit with empty input shows validation message and does not call addTodo
  - Test: input is cleared after successful submission
  - All tests pass with `vitest run`
  - _Requirements: 2_

- [x] 7.4 (P) Write TodoItem component tests
  - Test: renders todo text and checkbox reflecting completed state
  - Test: completed todo text has strikethrough styling
  - Test: clicking checkbox fires onToggle with todo id
  - Test: clicking delete button fires onDelete with todo id
  - All tests pass with `vitest run`
  - _Requirements: 1, 3, 4_

- [x] 7.5 (P) Write TodoFilter component tests
  - Test: renders All, Active, Completed buttons
  - Test: active filter button has distinct visual style
  - Test: displays correct active count text
  - Test: clicking each button calls onFilterChange with correct Filter value
  - All tests pass with `vitest run`
  - _Requirements: 6_

- [x] 7.6 (P) Write TodoList component tests
  - Test: renders a TodoItem for each todo in filteredTodos array
  - Test: renders empty state message when array is empty
  - Test: passes correct onToggle/onDelete callbacks to each TodoItem
  - All tests pass with `vitest run`
  - _Requirements: 1_

- [x] 7.7 Write E2E test
  - Test: user creates a todo → item appears in list with unchecked checkbox
  - Test: user toggles todo → checkbox shows checked and text shows strikethrough
  - Test: user filters by Active → only incomplete items shown; filter by Completed → only complete items shown
  - Test: user deletes a todo → item is removed from list
  - Test: user filters active when none exist → empty state message displayed
  - Full user journey passes in Playwright
  - _Requirements: 1, 2, 3, 4, 6_