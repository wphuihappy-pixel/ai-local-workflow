import { useTodos } from './hooks/useTodos';
import { TodoInput } from './components/TodoInput';
import { TodoList } from './components/TodoList';
import { TodoFilter } from './components/TodoFilter';

export default function App() {
  const { filteredTodos, activeCount, filter, addTodo, toggleTodo, deleteTodo, setFilter } = useTodos();

  return (
    <div className="max-w-md mx-auto p-6">
      <h1 className="text-2xl font-bold mb-4">待办事项</h1>
      <TodoInput onAdd={addTodo} />
      <TodoList todos={filteredTodos} onToggle={toggleTodo} onDelete={deleteTodo} />
      <TodoFilter filter={filter} activeCount={activeCount} onFilterChange={setFilter} />
    </div>
  );
}