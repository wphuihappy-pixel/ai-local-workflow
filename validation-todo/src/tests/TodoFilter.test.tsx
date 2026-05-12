import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { TodoFilter } from '../components/TodoFilter';

describe('TodoFilter', () => {
  it('renders All, Active, Completed buttons', () => {
    render(<TodoFilter filter="all" activeCount={2} onFilterChange={() => {}} />);
    expect(screen.getByText('全部')).toBeTruthy();
    expect(screen.getByText('进行中')).toBeTruthy();
    expect(screen.getByText('已完成')).toBeTruthy();
  });

  it('displays correct active count', () => {
    render(<TodoFilter filter="all" activeCount={3} onFilterChange={() => {}} />);
    expect(screen.getByText('3 项待完成')).toBeTruthy();
  });

  it('clicking each button calls onFilterChange', () => {
    const onFilterChange = vi.fn();
    render(<TodoFilter filter="all" activeCount={0} onFilterChange={onFilterChange} />);
    fireEvent.click(screen.getByText('进行中'));
    expect(onFilterChange).toHaveBeenCalledWith('active');
    fireEvent.click(screen.getByText('已完成'));
    expect(onFilterChange).toHaveBeenCalledWith('completed');
    fireEvent.click(screen.getByText('全部'));
    expect(onFilterChange).toHaveBeenCalledWith('all');
  });
});