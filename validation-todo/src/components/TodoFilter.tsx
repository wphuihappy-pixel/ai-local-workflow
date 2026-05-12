import type { Filter } from '../types/todo';

interface TodoFilterProps {
  filter: Filter;
  activeCount: number;
  onFilterChange: (filter: Filter) => void;
}

const FILTER_LABELS: Record<Filter, string> = {
  all: '全部',
  active: '进行中',
  completed: '已完成',
};

export function TodoFilter({ filter, activeCount, onFilterChange }: TodoFilterProps) {
  return (
    <div className="flex gap-2 items-center mt-4 pt-4 border-t border-gray-200">
      <span className="text-sm text-gray-600">{activeCount} 项待完成</span>
      <div className="flex gap-1 ml-auto">
        {(['all', 'active', 'completed'] as Filter[]).map(f => (
          <button
            key={f}
            onClick={() => onFilterChange(f)}
            className={`px-3 py-1 rounded text-sm ${filter === f ? 'bg-blue-500 text-white' : 'bg-gray-100 hover:bg-gray-200'}`}
          >
            {FILTER_LABELS[f]}
          </button>
        ))}
      </div>
    </div>
  );
}