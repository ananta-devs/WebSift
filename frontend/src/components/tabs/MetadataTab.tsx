'use client';

import React, { useState } from 'react';
import { MetadataBundle } from '@/types/scraping';
import { Copy, Check, Tag } from 'lucide-react';

export default function MetadataTab({ metadata }: { metadata: MetadataBundle }) {
  const [activeCategory, setActiveCategory] = useState<'standard' | 'og' | 'twitter'>('standard');
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const handleCopy = async (val: string, key: string) => {
    try {
      await navigator.clipboard.writeText(val);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 1500);
    } catch {
      // Fallback
    }
  };

  const getActiveDict = () => {
    switch (activeCategory) {
      case 'og':
        return metadata.open_graph;
      case 'twitter':
        return metadata.twitter_card;
      default:
        return metadata.standard;
    }
  };

  const activeDict = getActiveDict();
  const entries = Object.entries(activeDict);

  return (
    <div className="space-y-4">
      {/* Category Pills */}
      <div className="flex items-center gap-2 text-xs">
        <button
          onClick={() => setActiveCategory('standard')}
          className={`px-3 py-1.5 rounded-lg border transition shadow-sm ${
            activeCategory === 'standard'
              ? 'border-blue-500 bg-blue-500/10 text-blue-400 font-semibold'
              : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:text-white hover:bg-[#18243A]'
          }`}
        >
          Standard HTML ({Object.keys(metadata.standard).length})
        </button>

        <button
          onClick={() => setActiveCategory('og')}
          className={`px-3 py-1.5 rounded-lg border transition shadow-sm ${
            activeCategory === 'og'
              ? 'border-teal-500 bg-teal-500/10 text-teal-400 font-semibold'
              : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:text-white hover:bg-[#18243A]'
          }`}
        >
          Open Graph ({Object.keys(metadata.open_graph).length})
        </button>

        <button
          onClick={() => setActiveCategory('twitter')}
          className={`px-3 py-1.5 rounded-lg border transition shadow-sm ${
            activeCategory === 'twitter'
              ? 'border-indigo-500 bg-indigo-500/10 text-indigo-400 font-semibold'
              : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:text-white hover:bg-[#18243A]'
          }`}
        >
          Twitter Cards ({Object.keys(metadata.twitter_card).length})
        </button>
      </div>

      {/* Property Grid */}
      <div className="rounded-xl border border-[#263449] bg-[#111B2E] overflow-hidden shadow-sm">
        {entries.length > 0 ? (
          <div className="divide-y divide-[#263449]">
            {entries.map(([key, value]) => (
              <div
                key={key}
                className="group flex flex-col sm:flex-row sm:items-center justify-between p-3.5 hover:bg-[#18243A]/40 transition text-xs"
              >
                <div className="sm:w-1/3 mb-1 sm:mb-0">
                  <span className="font-mono font-medium text-slate-300 flex items-center gap-1.5">
                    <Tag className="h-3 w-3 text-blue-400 flex-shrink-0" />
                    <span>{key}</span>
                  </span>
                </div>

                <div className="sm:w-2/3 flex items-center justify-between gap-3">
                  <span className="text-white break-all">{value}</span>
                  <button
                    onClick={() => handleCopy(value, key)}
                    className="opacity-0 group-hover:opacity-100 p-1 text-slate-400 hover:text-white transition flex-shrink-0"
                    title="Copy property value"
                  >
                    {copiedKey === key ? (
                      <Check className="h-3.5 w-3.5 text-teal-400" />
                    ) : (
                      <Copy className="h-3.5 w-3.5" />
                    )}
                  </button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="p-8 text-center text-slate-400 text-sm">
            No metadata properties found in this category.
          </div>
        )}
      </div>
    </div>
  );
}
