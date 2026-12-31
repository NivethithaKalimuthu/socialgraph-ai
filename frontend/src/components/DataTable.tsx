import { useState, type ReactNode } from "react";
import { LuArrowDown, LuArrowUp } from "react-icons/lu";
import { Empty } from "./ui";

export interface Column<T> { key: string; label: string; value: (row: T) => string | number; render?: (row: T) => ReactNode }

/** Client-side searchable and sortable table. */
export function DataTable<T>({ rows, columns, rowKey, onRow, search = true }: {
  rows: T[]; columns: Column<T>[]; rowKey: (row: T) => string | number; onRow?: (row: T) => void; search?: boolean;
}) {
  const [term, setTerm] = useState("");
  const [sort, setSort] = useState<{ key: string; asc: boolean } | null>(null);
  let shown = term ? rows.filter((r) => columns.some((c) => String(c.value(r)).toLowerCase().includes(term.toLowerCase()))) : rows;
  const column = columns.find((c) => c.key === sort?.key);
  if (column && sort) {
    shown = [...shown].sort((a, b) => {
      const x = column.value(a), y = column.value(b);
      const order = typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y));
      return sort.asc ? order : -order;
    });
  }
  return (
    <div>
      {search && <input className="input mb-3 max-w-xs" aria-label="Search table" placeholder="Search…" value={term} onChange={(e) => setTerm(e.target.value)} />}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="text-xs uppercase tracking-wider text-slate-400">
            <tr>{columns.map((c) => (
              <th key={c.key} className="border-b border-edge px-3 py-2">
                <button className="flex cursor-pointer items-center gap-1 uppercase hover:text-aqua"
                  onClick={() => setSort({ key: c.key, asc: sort?.key === c.key ? !sort.asc : true })}>
                  {c.label}{sort?.key === c.key && (sort.asc ? <LuArrowUp /> : <LuArrowDown />)}
                </button>
              </th>))}</tr>
          </thead>
          <tbody>
            {shown.map((r) => (
              <tr key={rowKey(r)} onClick={() => onRow?.(r)} className={`border-b border-edge/50 transition hover:bg-raised ${onRow ? "cursor-pointer" : ""}`}>
                {columns.map((c) => <td key={c.key} className="px-3 py-2 align-top">{c.render ? c.render(r) : c.value(r)}</td>)}
              </tr>))}
          </tbody>
        </table>
      </div>
      {shown.length === 0 && <Empty text="No matching rows." />}
    </div>
  );
}
