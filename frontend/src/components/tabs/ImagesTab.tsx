'use client';

import React, { useState } from 'react';
import { ImageItem } from '@/types/scraping';
import { Search, LayoutGrid, Table as TableIcon, Copy, Check, ExternalLink, ChevronLeft, ChevronRight } from 'lucide-react';

const PAGE_SIZE = 24;

export default function ImagesTab({ images }: { images: ImageItem[] }) {
  const [viewMode, setViewMode] = useState<'grid' | 'table'>('grid');
  const [searchQuery, setSearchQuery] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null);

  const filteredImages = images.filter((img) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return img.alt.toLowerCase().includes(q) || img.resolved_url.toLowerCase().includes(q);
  });

  const totalPages = Math.ceil(filteredImages.length / PAGE_SIZE) || 1;
  const validCurrentPage = Math.min(currentPage, totalPages);
  const paginatedImages = filteredImages.slice(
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
            placeholder="Search images by alt text or URL..."
            className="w-full rounded-lg border border-[#263449] bg-[#111B2E] pl-9 pr-4 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500/30 transition shadow-sm"
          />
        </div>

        {/* View Toggle */}
        <div className="flex items-center gap-1 rounded-lg border border-[#263449] bg-[#111B2E] p-1 shadow-sm">
          <button
            onClick={() => setViewMode('grid')}
            className={`p-1.5 rounded-md transition ${
              viewMode === 'grid' ? 'bg-blue-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
            }`}
            title="Grid view"
          >
            <LayoutGrid className="h-4 w-4" />
          </button>
          <button
            onClick={() => setViewMode('table')}
            className={`p-1.5 rounded-md transition ${
              viewMode === 'table' ? 'bg-blue-600 text-white shadow-sm' : 'text-slate-400 hover:text-white'
            }`}
            title="Table view"
          >
            <TableIcon className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Grid View */}
      {viewMode === 'grid' && (
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {paginatedImages.length > 0 ? (
            paginatedImages.map((img) => (
              <div
                key={img.index}
                className="rounded-xl border border-[#263449] bg-[#111B2E] overflow-hidden flex flex-col group hover:border-slate-500/60 transition shadow-sm"
              >
                <div className="relative h-44 bg-[#0B1220] flex items-center justify-center p-2 border-b border-[#263449] overflow-hidden">
                  <img
                    src={img.resolved_url}
                    alt={img.alt || 'Scraped image'}
                    className="max-h-full max-w-full object-contain transition duration-200 group-hover:scale-105"
                    onError={(e) => {
                      (e.target as HTMLElement).style.display = 'none';
                    }}
                  />
                  <div className="absolute top-2 right-2 flex items-center gap-1 opacity-0 group-hover:opacity-100 transition">
                    <button
                      onClick={() => handleCopy(img.resolved_url, img.index)}
                      className="p-1.5 rounded-md bg-[#18243A]/90 text-white hover:bg-blue-600 transition shadow"
                      title="Copy URL"
                    >
                      {copiedIdx === img.index ? (
                        <Check className="h-3.5 w-3.5 text-teal-400" />
                      ) : (
                        <Copy className="h-3.5 w-3.5" />
                      )}
                    </button>
                    <a
                      href={img.resolved_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="p-1.5 rounded-md bg-[#18243A]/90 text-white hover:bg-blue-600 transition shadow"
                      title="Open source"
                    >
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  </div>
                </div>

                <div className="p-3 text-xs flex-1 flex flex-col justify-between space-y-2">
                  <p className="text-white font-medium line-clamp-2">
                    {img.alt || <span className="text-slate-500 italic">[No alt description]</span>}
                  </p>
                  <div className="flex items-center justify-between text-[11px] text-slate-400 pt-2 border-t border-[#263449]/50">
                    <span>
                      {img.width && img.height ? `${img.width} × ${img.height}px` : 'Dynamic size'}
                    </span>
                    <span className="font-mono text-slate-500">#{img.index}</span>
                  </div>
                </div>
              </div>
            ))
          ) : (
            <div className="col-span-full py-12 text-center text-slate-400 text-sm">
              No images match your query.
            </div>
          )}
        </div>
      )}

      {/* Table View */}
      {viewMode === 'table' && (
        <div className="rounded-xl border border-[#263449] bg-[#111B2E] overflow-hidden shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#18243A] text-slate-300 font-semibold border-b border-[#263449]">
                <tr>
                  <th className="py-3 px-4 w-12 text-slate-500">#</th>
                  <th className="py-3 px-4 w-16">Preview</th>
                  <th className="py-3 px-4">Resolved Image URL</th>
                  <th className="py-3 px-4 w-1/3">Alt Text</th>
                  <th className="py-3 px-4 w-28">Dimensions</th>
                  <th className="py-3 px-4 w-12 text-center">Copy</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#263449] text-slate-300">
                {paginatedImages.length > 0 ? (
                  paginatedImages.map((img) => (
                    <tr key={img.index} className="hover:bg-[#18243A]/50 transition">
                      <td className="py-3 px-4 font-mono text-slate-500">{img.index}</td>
                      <td className="py-3 px-4">
                        <div className="h-10 w-10 rounded-lg bg-[#0B1220] flex items-center justify-center overflow-hidden border border-[#263449]">
                          <img
                            src={img.resolved_url}
                            alt=""
                            className="h-full w-full object-cover"
                            onError={(e) => ((e.target as HTMLElement).style.display = 'none')}
                          />
                        </div>
                      </td>
                      <td className="py-3 px-4 font-mono text-blue-400 truncate max-w-sm">
                        <a
                          href={img.resolved_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="hover:underline flex items-center gap-1.5"
                        >
                          <span className="truncate">{img.resolved_url}</span>
                          <ExternalLink className="h-3 w-3 flex-shrink-0 text-slate-500" />
                        </a>
                      </td>
                      <td className="py-3 px-4 text-white">
                        {img.alt || <span className="text-slate-500 italic">[None]</span>}
                      </td>
                      <td className="py-3 px-4 font-mono text-slate-400">
                        {img.width && img.height ? `${img.width}x${img.height}` : 'N/A'}
                      </td>
                      <td className="py-3 px-4 text-center">
                        <button
                          onClick={() => handleCopy(img.resolved_url, img.index)}
                          className="text-slate-400 hover:text-white p-1 transition"
                        >
                          {copiedIdx === img.index ? (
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
                      No images match your query.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Pagination Controls */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between px-4 py-3 rounded-xl border border-[#263449] bg-[#111B2E] text-xs text-slate-400 shadow-sm">
          <span>
            Showing {(validCurrentPage - 1) * PAGE_SIZE + 1} to{' '}
            {Math.min(validCurrentPage * PAGE_SIZE, filteredImages.length)} of {filteredImages.length} images
          </span>
          <div className="flex items-center gap-2">
            <button
              disabled={validCurrentPage <= 1}
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
              className="p-1 rounded border border-[#263449] hover:bg-[#18243A] disabled:opacity-40 disabled:pointer-events-none transition"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <span className="font-mono text-white">
              {validCurrentPage} / {totalPages}
            </span>
            <button
              disabled={validCurrentPage >= totalPages}
              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
              className="p-1 rounded border border-[#263449] hover:bg-[#18243A] disabled:opacity-40 disabled:pointer-events-none transition"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
