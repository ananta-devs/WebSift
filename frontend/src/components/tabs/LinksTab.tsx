'use client';

import React, { useState } from 'react';
import { LinkItem } from '@/types/scraping';
import { Search, ExternalLink, Copy, Check, ChevronLeft, ChevronRight } from 'lucide-react';

const PAGE_SIZE = 50;

export default function LinksTab({ links }: { links: LinkItem[] }) {
  const [filterType, setFilterType] = useState<'all' | 'internal' | 'external'>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null);

  const internalCount = links.filter((l) => l.is_internal).length;
  const externalCount = links.length - internalCount;

  const filteredLinks = links.filter((link) => {
    if (filterType === 'internal' && !link.is_internal) return false;
    if (filterType === 'external' && link.is_internal) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      return (
        link.text.toLowerCase().includes(q) ||
        link.resolved_url.toLowerCase().includes(q) ||
        link.href.toLowerCase().includes(q)
      );
    }
    return true;
  });

  const totalPages = Math.ceil(filteredLinks.length / PAGE_SIZE) || 1;
  const validCurrentPage = Math.min(currentPage, totalPages);
  const paginatedLinks = filteredLinks.slice(
    (validCurrentPage - 1) * PAGE_SIZE,
    validCurrentPage * PAGE_SIZE
  );

  const handleCopy = async (url: string, idx: number) => {
    try {
      await navigator.clipboard.writeText(url);
      setCopiedIdx(idx);
      setTimeout(() => setCopiedIdx(null), 1500);
    } catch {
      // Fallback
    }
  };

  const handleFilterChange = (type: 'all' | 'internal' | 'external') => {
    setFilterType(type);
    setCurrentPage(1);
  };

  const handleSearchChange = (val: string) => {
    setSearchQuery(val);
    setCurrentPage(1);
  };

  return (
    <div className="space-y-4">
      {/* Controls Bar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
        <div className="relative w-full sm:w-80">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => handleSearchChange(e.target.value)}
            placeholder="Search by anchor text or URL..."
            className="w-full rounded-lg border border-[#263449] bg-[#111B2E] pl-9 pr-4 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500/30 transition shadow-sm"
          />
        </div>

        {/* Filters */}
        <div className="flex items-center gap-2 self-start sm:self-auto text-xs">
          <button
            onClick={() => handleFilterChange('all')}
            className={`px-3 py-1.5 rounded-lg border transition shadow-sm ${
              filterType === 'all'
                ? 'border-blue-500 bg-blue-500/10 text-blue-400 font-semibold'
                : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:text-white hover:bg-[#18243A]'
            }`}
          >
            All ({links.length})
          </button>
          <button
            onClick={() => handleFilterChange('internal')}
            className={`px-3 py-1.5 rounded-lg border transition shadow-sm ${
              filterType === 'internal'
                ? 'border-teal-500 bg-teal-500/10 text-teal-400 font-semibold'
                : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:text-white hover:bg-[#18243A]'
            }`}
          >
            Internal ({internalCount})
          </button>
          <button
            onClick={() => handleFilterChange('external')}
            className={`px-3 py-1.5 rounded-lg border transition shadow-sm ${
              filterType === 'external'
                ? 'border-blue-500 bg-blue-500/10 text-blue-400 font-semibold'
                : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:text-white hover:bg-[#18243A]'
            }`}
          >
            External ({externalCount})
          </button>
        </div>
      </div>

      {/* Links Table */}
      <div className="rounded-xl border border-[#263449] bg-[#111B2E] overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#18243A] text-slate-300 font-semibold border-b border-[#263449]">
              <tr>
                <th className="py-3 px-4 w-12 text-slate-500">#</th>
                <th className="py-3 px-4 w-1/4">Anchor Text</th>
                <th className="py-3 px-4">Resolved Destination URL</th>
                <th className="py-3 px-4 w-24">Type</th>
                <th className="py-3 px-4 w-28">Attributes</th>
                <th className="py-3 px-4 w-12 text-center">Copy</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#263449] text-slate-300">
              {paginatedLinks.length > 0 ? (
                paginatedLinks.map((link) => (
                  <tr key={link.index} className="hover:bg-[#18243A]/50 transition">
                    <td className="py-3 px-4 font-mono text-slate-500">{link.index}</td>
                    <td className="py-3 px-4 font-medium text-white truncate max-w-xs">
                      {link.text || <span className="text-slate-500 italic">[No text]</span>}
                    </td>
                    <td className="py-3 px-4 font-mono text-blue-400 truncate max-w-md">
                      <a
                        href={link.resolved_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="hover:underline flex items-center gap-1.5"
                      >
                        <span className="truncate">{link.resolved_url}</span>
                        <ExternalLink className="h-3 w-3 flex-shrink-0 text-slate-500" />
                      </a>
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`inline-block rounded px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider border ${
                          link.is_internal
                            ? 'bg-teal-500/10 text-teal-400 border-teal-500/20'
                            : 'bg-blue-500/10 text-blue-400 border-blue-500/20'
                        }`}
                      >
                        {link.link_type || (link.is_internal ? 'Internal' : 'External')}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-400 text-[11px]">
                      {link.target && <span className="mr-1 font-mono">[{link.target}]</span>}
                      {link.rel && link.rel.length > 0 && <span>{link.rel.join(', ')}</span>}
                    </td>
                    <td className="py-3 px-4 text-center">
                      <button
                        onClick={() => handleCopy(link.resolved_url, link.index)}
                        className="text-slate-400 hover:text-white p-1 transition"
                        title="Copy URL"
                      >
                        {copiedIdx === link.index ? (
                          <Check className="h-4 w-4 text-teal-400" />
                        ) : (
                          <Copy className="h-4 w-4" />
                        )}
                      </button>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-slate-400 text-sm">
                    No links found matching your query.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Footer */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-[#263449] bg-[#18243A]/50 text-xs text-slate-400">
            <span>
              Showing {(validCurrentPage - 1) * PAGE_SIZE + 1} to{' '}
              {Math.min(validCurrentPage * PAGE_SIZE, filteredLinks.length)} of {filteredLinks.length} links
            </span>
            <div className="flex items-center gap-2">
              <button
                disabled={validCurrentPage <= 1}
                onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                className="p-1 rounded border border-[#263449] hover:bg-[#111B2E] disabled:opacity-40 disabled:pointer-events-none transition"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <span className="font-mono text-white">
                {validCurrentPage} / {totalPages}
              </span>
              <button
                disabled={validCurrentPage >= totalPages}
                onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                className="p-1 rounded border border-[#263449] hover:bg-[#111B2E] disabled:opacity-40 disabled:pointer-events-none transition"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
