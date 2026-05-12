import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { TodoList } from '../components/TodoList';
import type { Todo } from '../types/todo';

const todos: Todo[] = [
  { id: '1', text: 'Todo 1', completed: false, createdAt: Date.now() },
  { id: '2', text: 'Todo 2', completed: true, createdAt: Date.now() },
];

describe('TodoList', () => {
  it('renders a TodoItem for each todo', () => {
    const onToggle = () => {};
    const onDelete = () => {};
    render(<TodoList todos={todos} onToggle={onToggle} onDelete={onDelete} />);
    expect(screen.getByText('Todo 1')).toBeTruthy();
    expect(screen.getByText('Todo 2')).toBeTruthy();
  });

  it('renders empty state when array is empty', () => {
    render(<TodoList todos={[]} onToggle={() => {}} onDelete={() => {}} />);
    expect(screen.getByText('暂无待办事项')).toBeTruthy();
  });
});