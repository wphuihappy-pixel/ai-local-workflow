import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { TodoItem } from '../components/TodoItem';
import type { Todo } from '../types/todo';

const todo: Todo = { id: '1', text: 'Test', completed: false, createdAt: Date.now() };

describe('TodoItem', () => {
  it('renders todo text', () => {
    render(<TodoItem todo={todo} onToggle={() => {}} onDelete={() => {}} />);
    expect(screen.getByText('Test')).toBeTruthy();
  });

  it('completed todo shows strikethrough', () => {
    const completed = { ...todo, completed: true };
    render(<TodoItem todo={completed} onToggle={() => {}} onDelete={() => {}} />);
    expect(screen.getByText('Test').classList.contains('line-through')).toBe(true);
  });

  it('checkbox change fires onToggle with id', () => {
    const onToggle = vi.fn();
    render(<TodoItem todo={todo} onToggle={onToggle} onDelete={() => {}} />);
    fireEvent.click(screen.getByRole('checkbox'));
    expect(onToggle).toHaveBeenCalledWith('1');
  });

  it('delete button fires onDelete with id', () => {
    const onDelete = vi.fn();
    render(<TodoItem todo={todo} onToggle={() => {}} onDelete={onDelete} />);
    fireEvent.click(screen.getByText('删除'));
    expect(onDelete).toHaveBeenCalledWith('1');
  });
});