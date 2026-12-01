'use client';

import React, { useState } from 'react';
import { TextExtraction } from '@/types/scraping';
import { Copy, Check, Search, BookOpen, Hash } from 'lucide-react';

export default function TextTab({ text }: { text: TextExtraction }) {
  const [copied, setCopied] = useState(false);
  const [filterQuery, setFilterQuery] = useState('');

  const readingTimeMin = Math.max(1, Math.ceil(text.word_count / 200));

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text.main_text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback
    }
  };

  const filteredParagraphs = text.paragraphs.filter((p) =>
    p.toLowerCase().includes(filterQuery.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Top Metrics Ribbon */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#263449] bg-[#111B2E] p-4 shadow-sm">
        <div className="flex items-center gap-6 text-xs text-slate-300">
          <div className="flex items-center gap-2">
            <Hash className="h-4 w-4 text-blue-400" />
            <span>
              <strong>{text.word_count}</strong> words
            </span>
          </div>

          <div className="flex items-center gap-2">
            <Hash className="h-4 w-4 text-teal-400" />
            <span>
              <strong>{text.character_count}</strong> characters
            </span>
          </div>

          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-amber-400" />
            <span>
              ~<strong>{readingTimeMin}</strong> min read
            </span>
          </div>
        </div>

        <button
          onClick={handleCopy}
          className="flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#18243A] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-[#263449] hover:text-white transition shadow-sm"
        >
          {copied ? <Check className="h-3.5 w-3.5 text-teal-400" /> : <Copy className="h-3.5 w-3.5" />}
          <span>{copied ? 'Copied!' : 'Copy All Text'}</span>
        </button>
      </div>

      {/* Search Bar */}
      <div className="relative">
        <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
        <input
          type="text"
          value={filterQuery}
          onChange={(e) => setFilterQuery(e.target.value)}
          placeholder="Filter paragraphs by keyword..."
          className="w-full rounded-lg border border-[#263449] bg-[#111B2E] pl-9 pr-4 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500/30 transition shadow-sm"
        />
      </div>

      {/* Paragraphs List */}
      <div className="space-y-3">
        {text.article_content && (
          <div className="rounded-xl border border-blue-500/30 bg-blue-500/10 p-4 text-sm text-slate-200 leading-relaxed shadow-sm">
            <div className="text-[10px] font-mono text-blue-400 font-semibold mb-1 uppercase tracking-wider">Semantic Article Content</div>
            <p className="whitespace-pre-line">{text.article_content}</p>
          </div>
        )}

        {filteredParagraphs.length > 0 ? (
          filteredParagraphs.map((para, idx) => (
            <div
              key={idx}
              className="rounded-xl border border-[#263449] bg-[#111B2E] p-4 text-sm text-slate-200 leading-relaxed hover:border-slate-500/60 transition shadow-sm"
            >
              <div className="text-[10px] font-mono text-slate-500 mb-1.5">Paragraph {idx + 1}</div>
              <p>{para}</p>
            </div>
          ))
        ) : (
          <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-8 text-center text-slate-400 text-sm shadow-sm">
            No readable paragraphs match your filter query.
          </div>
        )}

        {text.list_items && text.list_items.length > 0 && (
          <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-4 text-sm text-slate-200 shadow-sm">
            <div className="text-[10px] font-mono text-slate-400 font-semibold mb-2 uppercase tracking-wider">Extracted List Items ({text.list_items.length})</div>
            <ul className="list-disc list-inside space-y-1.5 text-xs text-slate-300">
              {text.list_items.map((item, idx) => (
                <li key={idx} className="leading-relaxed">{item}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
