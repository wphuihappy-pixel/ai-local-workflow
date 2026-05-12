import { describe, it, expect, beforeEach } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useTodos } from '../hooks/useTodos';

const STORAGE_KEY = 'todos';
beforeEach(() => localStorage.removeItem(STORAGE_KEY));

describe('useTodos', () => {
  it('addTodo appends todo with correct fields', () => {
    const { result } = renderHook(() => useTodos());
    act(() => result.current.addTodo('Hello'));
    expect(result.current.todos).toHaveLength(1);
    expect(result.current.todos[0].text).toBe('Hello');
    expect(result.current.todos[0].completed).toBe(false);
  });

  it('addTodo rejects empty text', () => {
    const { result } = renderHook(() => useTodos());
    act(() => result.current.addTodo('   '));
    expect(result.current.todos).toHaveLength(0);
  });

  it('toggleTodo flips completed flag', () => {
    const { result } = renderHook(() => useTodos());
    act(() => result.current.addTodo('test'));
    const id = result.current.todos[0].id;
    act(() => result.current.toggleTodo(id));
    expect(result.current.todos[0].completed).toBe(true);
  });

  it('deleteTodo removes matching todo', () => {
    const { result } = renderHook(() => useTodos());
    act(() => result.current.addTodo('test'));
    const id = result.current.todos[0].id;
    act(() => result.current.deleteTodo(id));
    expect(result.current.todos).toHaveLength(0);
  });

  it('setFilter changes filter state', () => {
    const { result } = renderHook(() => useTodos());
    act(() => result.current.setFilter('active'));
    expect(result.current.filter).toBe('active');
  });

  it('activeCount equals number of incomplete todos', () => {
    const { result } = renderHook(() => useTodos());
    act(() => { result.current.addTodo('a'); result.current.addTodo('b'); });
    expect(result.current.activeCount).toBe(2);
  });

  it('filteredTodos returns correct subset for each filter', () => {
    const { result } = renderHook(() => useTodos());
    act(() => { result.current.addTodo('a'); result.current.addTodo('b'); });
    const id = result.current.todos[0].id;
    act(() => result.current.toggleTodo(id));
    expect(result.current.filteredTodos).toHaveLength(2);
    act(() => result.current.setFilter('active'));
    expect(result.current.filteredTodos).toHaveLength(1);
    act(() => result.current.setFilter('completed'));
    expect(result.current.filteredTodos).toHaveLength(1);
  });
});