import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { TodoInput } from '../components/TodoInput';

describe('TodoInput', () => {
  it('renders input and button', () => {
    render(<TodoInput onAdd={() => {}} />);
    expect(screen.getByPlaceholderText('接下来要做什么？')).toBeTruthy();
    expect(screen.getByRole('button', { name: /添加/i })).toBeTruthy();
  });

  it('calls onAdd with trimmed value on submit', () => {
    const onAdd = vi.fn();
    render(<TodoInput onAdd={onAdd} />);
    fireEvent.change(screen.getByPlaceholderText('接下来要做什么？'), { target: { value: '  买牛奶  ' } });
    fireEvent.click(screen.getByRole('button', { name: /添加/i }));
    expect(onAdd).toHaveBeenCalledWith('买牛奶');
  });

  it('shows error on empty submit', () => {
    const onAdd = vi.fn();
    render(<TodoInput onAdd={onAdd} />);
    fireEvent.click(screen.getByRole('button', { name: /添加/i }));
    expect(onAdd).not.toHaveBeenCalled();
    expect(screen.getByText('请输入待办事项')).toBeTruthy();
  });

  it('clears input after successful submission', () => {
    const onAdd = vi.fn();
    render(<TodoInput onAdd={onAdd} />);
    const input = screen.getByPlaceholderText('接下来要做什么？');
    fireEvent.change(input, { target: { value: '写代码' } });
    fireEvent.click(screen.getByRole('button', { name: /添加/i }));
    expect((input as HTMLInputElement).value).toBe('');
  });
});