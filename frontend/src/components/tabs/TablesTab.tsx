'use client';

import React from 'react';
import { TableItem } from '@/types/scraping';
import { Download, Table as TableIcon } from 'lucide-react';

export default function TablesTab({ tables }: { tables: TableItem[] }) {
  const downloadTableAsCsv = (table: TableItem) => {
    const csvRows: string[] = [];
    if (table.headers && table.headers.length > 0) {
      csvRows.push(table.headers.map((h) => `"${h.replace(/"/g, '""')}"`).join(','));
    }
    for (const row of table.rows) {
      csvRows.push(row.map((cell) => `"${cell.replace(/"/g, '""')}"`).join(','));
    }
    const blob = new Blob([csvRows.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `table-${table.index}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {tables.length > 0 ? (
        tables.map((table) => (
          <div
            key={table.index}
            className="rounded-xl border border-[#263449] bg-[#111B2E] overflow-hidden shadow-sm"
          >
            {/* Table Header Info */}
            <div className="flex flex-wrap items-center justify-between gap-3 bg-[#18243A] px-5 py-3.5 border-b border-[#263449]">
              <div className="flex items-center gap-2">
                <TableIcon className="h-4 w-4 text-blue-400" />
                <span className="text-sm font-bold text-white">
                  Table #{table.index}: {table.caption || 'Data Matrix'}
                </span>
                <span className="rounded bg-[#0B1220] px-2 py-0.5 text-[11px] font-mono text-slate-400 border border-[#263449]">
                  {table.row_count} rows × {table.col_count} cols
                </span>
              </div>

              <button
                onClick={() => downloadTableAsCsv(table)}
                className="flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#111B2E] px-3 py-1.5 text-xs font-medium text-slate-300 hover:bg-[#263449] hover:text-white transition shadow-sm"
              >
                <Download className="h-3.5 w-3.5 text-blue-400" />
                <span>Export CSV</span>
              </button>
            </div>

            {/* Matrix Scroll */}
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                {table.headers && table.headers.length > 0 && (
                  <thead className="bg-[#18243A] text-slate-300 font-semibold border-b border-[#263449]">
                    <tr>
                      {table.headers.map((h, i) => (
                        <th key={i} className="py-2.5 px-4 whitespace-nowrap">
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                )}
                <tbody className="divide-y divide-[#263449] text-slate-300">
                  {table.rows.map((row, rIdx) => (
                    <tr key={rIdx} className="hover:bg-[#18243A]/40 transition">
                      {row.map((cell, cIdx) => (
                        <td key={cIdx} className="py-2.5 px-4 whitespace-nowrap">
                          {cell}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ))
      ) : (
        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-12 text-center text-slate-400 text-sm shadow-sm">
          No structured tables found on this webpage.
        </div>
      )}
    </div>
  );
}
