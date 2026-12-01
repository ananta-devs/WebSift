'use client';

import React, { useState } from 'react';
import { HeadingItem } from '@/types/scraping';
import { Copy, Check, Filter } from 'lucide-react';

export default function HeadingsTab({ headings }: { headings: HeadingItem[] }) {
  const [selectedLevel, setSelectedLevel] = useState<number | 'all'>('all');
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null);

  const filteredHeadings = headings.filter((h) =>
    selectedLevel === 'all' ? true : h.level === selectedLevel
  );

  const handleCopy = async (text: string, idx: number) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedIdx(idx);
      setTimeout(() => setCopiedIdx(null), 1500);
    } catch {
      // Fallback
    }
  };

  const getLevelColor = (level: number) => {
    switch (level) {
      case 1:
        return 'bg-blue-500/20 text-blue-400 border-blue-500/30';
      case 2:
        return 'bg-teal-500/20 text-teal-400 border-teal-500/30';
      case 3:
        return 'bg-indigo-500/20 text-indigo-400 border-indigo-500/30';
      case 4:
        return 'bg-purple-500/20 text-purple-400 border-purple-500/30';
      case 5:
        return 'bg-pink-500/20 text-pink-400 border-pink-500/30';
      default:
        return 'bg-slate-500/20 text-slate-400 border-slate-500/30';
    }
  };

  return (
    <div className="space-y-6">
      {/* Level Filters */}
      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-[#263449] bg-[#111B2E] p-3 text-xs shadow-sm">
        <div className="flex items-center gap-1.5 text-slate-400 mr-2 font-medium">
          <Filter className="h-3.5 w-3.5 text-blue-400" />
          <span>Filter Level:</span>
        </div>

        <button
          onClick={() => setSelectedLevel('all')}
          className={`px-3 py-1 rounded-lg border transition shadow-sm ${
            selectedLevel === 'all'
              ? 'border-blue-500 bg-blue-500/10 text-blue-400 font-semibold'
              : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:text-white hover:bg-[#18243A]'
          }`}
        >
          All ({headings.length})
        </button>

        {[1, 2, 3, 4, 5, 6].map((lvl) => {
          const count = headings.filter((h) => h.level === lvl).length;
          if (count === 0) return null;
          return (
            <button
              key={lvl}
              onClick={() => setSelectedLevel(lvl)}
              className={`px-3 py-1 rounded-lg border transition shadow-sm ${
                selectedLevel === lvl
                  ? 'border-blue-500 bg-blue-500/10 text-blue-400 font-semibold'
                  : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:text-white hover:bg-[#18243A]'
              }`}
            >
              H{lvl} ({count})
            </button>
          );
        })}
      </div>

      {/* Headings Hierarchy Tree */}
      <div className="space-y-2">
        {filteredHeadings.length > 0 ? (
          filteredHeadings.map((h) => {
            const indentMargin = `${(h.level - 1) * 20}px`;

            return (
              <div
                key={h.index}
                style={{ marginLeft: selectedLevel === 'all' ? indentMargin : '0px' }}
                className="group flex items-center justify-between rounded-xl border border-[#263449] bg-[#111B2E] p-3.5 hover:border-slate-500/60 transition shadow-sm"
              >
                <div className="flex items-center gap-3">
                  <span
                    className={`rounded px-2 py-0.5 text-xs font-mono font-bold border ${getLevelColor(
                      h.level
                    )}`}
                  >
                    H{h.level}
                  </span>
                  <span className="text-sm font-medium text-white">{h.text}</span>
                </div>

                <button
                  onClick={() => handleCopy(h.text, h.index)}
                  className="opacity-0 group-hover:opacity-100 p-1 text-slate-400 hover:text-white transition"
                  title="Copy heading text"
                >
                  {copiedIdx === h.index ? (
                    <Check className="h-4 w-4 text-teal-400" />
                  ) : (
                    <Copy className="h-4 w-4" />
                  )}
                </button>
              </div>
            );
          })
        ) : (
          <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-8 text-center text-slate-400 text-sm shadow-sm">
            No headings found for the selected filter.
          </div>
        )}
      </div>
    </div>
  );
}
