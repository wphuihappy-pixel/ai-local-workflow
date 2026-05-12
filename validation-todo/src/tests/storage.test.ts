import { describe, it, expect, beforeEach } from 'vitest';
import { load, save } from '../lib/storage';
import type { Todo } from '../types/todo';

const STORAGE_KEY = 'todos';

function createTodo(text: string, completed = false): Todo {
  return { id: crypto.randomUUID(), text, completed, createdAt: Date.now() };
}

describe('storage', () => {
  beforeEach(() => localStorage.removeItem(STORAGE_KEY));

  it('load returns parsed todos from localStorage', () => {
    const todos = [createTodo('test')];
    localStorage.setItem(STORAGE_KEY, JSON.stringify(todos));
    expect(load()).toEqual(todos);
  });

  it('load returns empty array when key is missing', () => {
    expect(load()).toEqual([]);
  });

  it('load returns empty array when JSON is malformed', () => {
    localStorage.setItem(STORAGE_KEY, 'not valid json');
    expect(load()).toEqual([]);
  });

  it('save writes serialized JSON to localStorage', () => {
    const todos = [createTodo('test')];
    save(todos);
    expect(JSON.parse(localStorage.getItem(STORAGE_KEY)!)).toEqual(todos);
  });
});