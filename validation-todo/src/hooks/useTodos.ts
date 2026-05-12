import { useState, useCallback, useMemo } from 'react';
import type { Todo, Filter } from '../types/todo';
import { load, save } from '../lib/storage';

export interface UseTodosReturn {
  todos: Todo[];
  filteredTodos: Todo[];
  activeCount: number;
  filter: Filter;
  addTodo: (text: string) => void;
  toggleTodo: (id: string) => void;
  deleteTodo: (id: string) => void;
  setFilter: (filter: Filter) => void;
}

export function useTodos(): UseTodosReturn {
  const [todos, setTodos] = useState<Todo[]>(load);
  const [filter, setFilter] = useState<Filter>('all');

  const activeCount = useMemo(() => todos.filter(t => !t.completed).length, [todos]);

  const filteredTodos = useMemo(() => {
    if (filter === 'active') return todos.filter(t => !t.completed);
    if (filter === 'completed') return todos.filter(t => t.completed);
    return todos;
  }, [todos, filter]);

  const addTodo = useCallback((text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    const newTodo: Todo = {
      id: crypto.randomUUID(),
      text: trimmed,
      completed: false,
      createdAt: Date.now(),
    };
    setTodos(prev => {
      const next = [...prev, newTodo];
      save(next);
      return next;
    });
  }, []);

  const toggleTodo = useCallback((id: string) => {
    setTodos(prev => {
      const next = prev.map(t => t.id === id ? { ...t, completed: !t.completed } : t);
      save(next);
      return next;
    });
  }, []);

  const deleteTodo = useCallback((id: string) => {
    setTodos(prev => {
      const next = prev.filter(t => t.id !== id);
      save(next);
      return next;
    });
  }, []);

  return { todos, filteredTodos, activeCount, filter, addTodo, toggleTodo, deleteTodo, setFilter };
}