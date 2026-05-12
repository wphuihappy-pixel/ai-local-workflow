import { useState } from 'react';

interface TodoInputProps {
  onAdd: (text: string) => void;
}

export function TodoInput({ onAdd }: TodoInputProps) {
  const [value, setValue] = useState('');
  const [error, setError] = useState('');

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = value.trim();
    if (!trimmed) {
      setError('请输入待办事项');
      return;
    }
    onAdd(trimmed);
    setValue('');
    setError('');
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-1 mb-4">
      <div className="flex gap-2">
        <input
          value={value}
          onChange={e => { setValue(e.target.value); setError(''); }}
          placeholder="接下来要做什么？"
          className="flex-1 px-3 py-2 border rounded"
        />
        <button type="submit" className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600">添加</button>
      </div>
      {error && <span className="text-red-500 text-sm">{error}</span>}
    </form>
  );
}