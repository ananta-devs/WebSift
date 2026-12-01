'use client';

import React, { useState } from 'react';
import {
  FileText,
  ExternalLink,
  Download,
  Search,
  Filter,
  CheckCircle2,
  AlertTriangle,
  Clock,
  Layers,
  BookOpen,
  ListOrdered,
  X,
  ChevronRight,
  Database,
  ShieldAlert,
  Calendar,
  Heading,
  Link2,
  Image as ImageIcon,
  Table as TableIcon,
  Tag,
  Code2,
} from 'lucide-react';
import { ResearchResult, ResearchSource } from '@/types/research';
import { getResearchDownloadUrl } from '@/lib/api';

interface ResearchDashboardProps {
  result: ResearchResult;
  onNewResearch: () => void;
  onDeleteJob?: (jobId: string) => void;
}

export default function ResearchDashboard({
  result,
  onNewResearch,
  onDeleteJob,
}: ResearchDashboardProps) {
  const [activeTab, setActiveTab] = useState<'overview' | 'findings' | 'sources' | 'candidates' | 'references'>('findings');
  const [sourceSearch, setSourceSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'scraped' | 'restricted' | 'failed'>('all');
  const [selectedSourceForModal, setSelectedSourceForModal] = useState<ResearchSource | null>(null);
  const [modalTab, setModalTab] = useState<'text' | 'headings' | 'links' | 'images' | 'tables' | 'metadata' | 'structured'>('text');

  const overview = result.overview;

  const handleDownload = (format: string) => {
    const url = getResearchDownloadUrl(result.job_id, format);
    window.open(url, '_blank');
  };

  const handleJumpToSource = (sourceId: string) => {
    setActiveTab('sources');
    const targetSource = result.sources.find((s) => s.source_identifier === sourceId);
    if (targetSource) {
      setSelectedSourceForModal(targetSource);
    }
  };

  // Filter sources
  const filteredSources = result.sources.filter((s) => {
    const matchesSearch =
      s.title.toLowerCase().includes(sourceSearch.toLowerCase()) ||
      s.domain.toLowerCase().includes(sourceSearch.toLowerCase()) ||
      s.source_identifier.toLowerCase().includes(sourceSearch.toLowerCase());

    if (!matchesSearch) return false;

    if (statusFilter === 'scraped') return s.scraping_status === 'scraped';
    if (statusFilter === 'restricted') return s.scraping_status === 'robots_disallowed';
    if (statusFilter === 'failed') return s.scraping_status === 'failed';
    return true;
  });

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 space-y-6">
      {/* Top Banner / Actions */}
      <div className="flex flex-col md:flex-row md:items-center justify-between rounded-xl border border-[#263449] bg-[#111B2E] p-6 shadow-sm gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="rounded-full bg-teal-500/10 px-3 py-0.5 text-xs font-semibold text-teal-400 border border-teal-500/20">
              Topic Research Results
            </span>
            <span className="text-xs text-slate-400">Provider: {overview.provider}</span>
          </div>
          <h1 className="text-2xl font-extrabold text-white mt-1">
            {result.query}
          </h1>
          <p className="text-xs text-slate-400 mt-0.5">
            {overview.sources_scraped} of {overview.sources_selected} sources successfully scraped &bull; {overview.evidence_count} evidence citations &bull; {overview.duration_ms ? `${(overview.duration_ms / 1000).toFixed(1)}s` : ''}
          </p>
        </div>

        {/* Action Controls */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Export Dropdown / Buttons */}
          <div className="flex items-center gap-1.5 rounded-xl border border-[#263449] bg-[#18243A] p-1 shadow-sm">
            <button
              onClick={() => handleDownload('json')}
              className="rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-300 hover:bg-[#263449] hover:text-white transition"
              title="Download JSON Report"
            >
              JSON
            </button>
            <button
              onClick={() => handleDownload('csv')}
              className="rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-300 hover:bg-[#263449] hover:text-white transition"
              title="Download CSV Archive"
            >
              CSV
            </button>
            <button
              onClick={() => handleDownload('xlsx')}
              className="rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-300 hover:bg-[#263449] hover:text-white transition"
              title="Download Excel Workbook"
            >
              XLSX
            </button>
            <button
              onClick={() => handleDownload('pdf')}
              className="rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-300 hover:bg-[#263449] hover:text-white transition"
              title="Download PDF Report"
            >
              PDF
            </button>
            <button
              onClick={() => handleDownload('markdown')}
              className="rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-300 hover:bg-[#263449] hover:text-white transition"
              title="Download Markdown Report"
            >
              MD
            </button>
            <button
              onClick={() => handleDownload('zip')}
              className="flex items-center gap-1 rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-500 transition shadow-sm"
              title="Download All in ZIP Bundle"
            >
              <Download className="h-3.5 w-3.5" />
              <span>ZIP Bundle</span>
            </button>
          </div>

          <button
            onClick={onNewResearch}
            className="rounded-xl border border-[#263449] bg-[#18243A] px-3.5 py-2 text-xs font-semibold text-slate-300 hover:bg-[#263449] hover:text-white transition shadow-sm"
          >
            New Research
          </button>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="flex border-b border-[#263449] mb-6 space-x-1 overflow-x-auto pb-px">
        <button
          onClick={() => setActiveTab('findings')}
          className={`flex items-center gap-2 border-b-2 px-4 py-3 text-xs sm:text-sm font-semibold transition shrink-0 ${
            activeTab === 'findings'
              ? 'border-blue-500 text-blue-400 bg-[#111B2E]'
              : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-[#111B2E]/50'
          }`}
        >
          <BookOpen className="h-4 w-4" />
          <span>Extractive Findings ({result.findings.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('sources')}
          className={`flex items-center gap-2 border-b-2 px-4 py-3 text-xs sm:text-sm font-semibold transition shrink-0 ${
            activeTab === 'sources'
              ? 'border-blue-500 text-blue-400 bg-[#111B2E]'
              : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-[#111B2E]/50'
          }`}
        >
          <Layers className="h-4 w-4" />
          <span>Sources & Extracted Data ({result.sources.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('candidates')}
          className={`flex items-center gap-2 border-b-2 px-4 py-3 text-xs sm:text-sm font-semibold transition shrink-0 ${
            activeTab === 'candidates'
              ? 'border-blue-500 text-blue-400 bg-[#111B2E]'
              : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-[#111B2E]/50'
          }`}
        >
          <Search className="h-4 w-4" />
          <span>Search Discovery ({result.candidates.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('references')}
          className={`flex items-center gap-2 border-b-2 px-4 py-3 text-xs sm:text-sm font-semibold transition shrink-0 ${
            activeTab === 'references'
              ? 'border-blue-500 text-blue-400 bg-[#111B2E]'
              : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-[#111B2E]/50'
          }`}
        >
          <ListOrdered className="h-4 w-4" />
          <span>Bibliography ({result.references.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('overview')}
          className={`flex items-center gap-2 border-b-2 px-4 py-3 text-xs sm:text-sm font-semibold transition shrink-0 ${
            activeTab === 'overview'
              ? 'border-blue-500 text-blue-400 bg-[#111B2E]'
              : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-[#111B2E]/50'
          }`}
        >
          <FileText className="h-4 w-4" />
          <span>Research Overview</span>
        </button>
      </div>

      {/* TAB 1: FINDINGS */}
      {activeTab === 'findings' && (
        <div className="space-y-4">
          <div className="rounded-xl border border-blue-500/20 bg-blue-500/5 p-4 text-xs text-blue-800 dark:text-blue-300 shadow-sm">
            <strong>Deterministic Evidence:</strong> The findings below are verbatim excerpts extracted from verified webpages, scored for topical relevance. Every finding is linked to an immutable source citation. No generative artificial intelligence was used.
          </div>

          {result.findings.length === 0 ? (
            <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-8 text-center text-slate-400 text-sm shadow-sm">
              No evidence passages could be extracted from the scraped sources.
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4">
              {result.findings.map((finding, idx) => (
                <div
                  key={idx}
                  className="rounded-xl border border-[#263449] bg-[#111B2E] p-5 shadow-sm hover:border-slate-500/60 transition"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="space-y-2 flex-1">
                      {finding.section_heading && (
                        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                          Section: {finding.section_heading}
                        </div>
                      )}
                      <p className="text-sm sm:text-base text-slate-200 leading-relaxed">
                        &ldquo;{finding.text}&rdquo;
                      </p>

                      <div className="flex flex-wrap items-center gap-2 pt-2">
                        <button
                          onClick={() => handleJumpToSource(finding.citation_identifier)}
                          className="inline-flex items-center gap-1 rounded-full bg-blue-500/10 px-2.5 py-0.5 text-xs font-bold text-blue-400 border border-blue-500/30 hover:bg-blue-500/20 transition cursor-pointer"
                          title="View source details"
                        >
                          [{finding.citation_identifier}]
                        </button>

                        <a
                          href={finding.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-xs text-slate-400 hover:text-blue-300 flex items-center gap-1 transition"
                        >
                          <span>{finding.source_title}</span>
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      </div>
                    </div>

                    <div className="text-right shrink-0">
                      <span className="rounded-md bg-[#18243A] px-2 py-1 text-[11px] font-medium text-slate-300 border border-[#263449]">
                        Score: {(finding.relevance_score * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: SOURCES */}
      {activeTab === 'sources' && (
        <div className="space-y-4">
          {/* Filter Bar */}
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 rounded-xl border border-[#263449] bg-[#111B2E] p-3 shadow-sm">
            <div className="flex items-center gap-2 flex-1 px-2">
              <Search className="h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={sourceSearch}
                onChange={(e) => setSourceSearch(e.target.value)}
                placeholder="Search sources by title, domain, or ID..."
                className="w-full bg-transparent text-xs sm:text-sm text-white placeholder-slate-400 focus:outline-none"
              />
              {sourceSearch && (
                <button onClick={() => setSourceSearch('')} className="text-xs text-slate-400 hover:text-white transition">
                  ✕
                </button>
              )}
            </div>

            <div className="flex items-center gap-2 border-t sm:border-t-0 sm:border-l border-[#263449] pt-2 sm:pt-0 sm:pl-3">
              <Filter className="h-3.5 w-3.5 text-slate-400" />
              <select
                value={statusFilter}
                onChange={(e: any) => setStatusFilter(e.target.value)}
                className="rounded-lg border border-[#263449] bg-[#18243A] px-2.5 py-1 text-xs text-slate-200 focus:border-blue-500 focus:outline-none"
              >
                <option value="all">All Statuses ({result.sources.length})</option>
                <option value="scraped">Scraped Successfully</option>
                <option value="restricted">Blocked by Robots</option>
                <option value="failed">Failed / HTTP Error</option>
              </select>
            </div>
          </div>

          {/* Source Cards Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {filteredSources.map((source) => {
              const isScraped = source.scraping_status === 'scraped';
              const isRestricted = source.scraping_status === 'robots_disallowed';
              const isFailed = source.scraping_status === 'failed';

              return (
                <div
                  key={source.source_identifier}
                  className="rounded-xl border border-[#263449] bg-[#111B2E] p-5 shadow-sm flex flex-col justify-between hover:border-slate-500/60 transition"
                >
                  <div className="space-y-3">
                    {/* Header */}
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-blue-500/10 text-xs font-bold text-blue-400 border border-blue-500/30">
                          {source.source_identifier}
                        </span>
                        <div>
                          <div className="text-xs font-semibold text-slate-300">{source.domain}</div>
                          <div className="text-[10px] text-slate-400">Rank #{source.original_rank}</div>
                        </div>
                      </div>

                      {/* Status Tag */}
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold border ${
                          isScraped
                            ? 'border-teal-500/30 bg-teal-500/10 text-teal-400'
                            : isRestricted
                            ? 'border-amber-500/30 bg-amber-500/10 text-amber-400'
                            : 'border-rose-500/30 bg-rose-500/10 text-rose-400'
                        }`}
                      >
                        {isScraped
                          ? 'Scraped Successfully'
                          : isRestricted
                          ? 'Blocked by robots.txt'
                          : isFailed
                          ? 'Scrape Failed'
                          : source.scraping_status}
                      </span>
                    </div>

                    {/* Title */}
                    <h3 className="font-bold text-sm text-white line-clamp-2">
                      {source.title}
                    </h3>

                    {/* Search Snippet vs Content Notice */}
                    {source.search_snippet && (
                      <p className="text-xs text-slate-400 line-clamp-3 italic">
                        Snippet: &ldquo;{source.search_snippet}&rdquo;
                      </p>
                    )}

                    {/* Error diagnostics if any */}
                    {source.extraction_error && (
                      <div className="rounded-lg border border-rose-500/20 bg-rose-500/5 p-2 text-[11px] text-rose-300">
                        {source.extraction_error}
                      </div>
                    )}
                  </div>

                  {/* Card Footer Actions */}
                  <div className="mt-4 pt-3 border-t border-[#263449] flex items-center justify-between text-xs">
                    <a
                      href={source.final_url || source.original_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-blue-400 hover:text-blue-300 flex items-center gap-1 font-medium transition"
                    >
                      <span>Visit Webpage</span>
                      <ExternalLink className="h-3 w-3" />
                    </a>

                    {isScraped && source.extracted_data && (
                      <button
                        onClick={() => setSelectedSourceForModal(source)}
                        className="rounded-lg bg-[#18243A] px-3 py-1 text-slate-300 hover:bg-[#263449] hover:text-white border border-[#263449] transition flex items-center gap-1 font-medium shadow-sm"
                      >
                        <span>View Extracted Data</span>
                        <ChevronRight className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* TAB 3: CANDIDATES */}
      {activeTab === 'candidates' && (
        <div className="space-y-4">
          <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-4 text-xs text-slate-300 shadow-sm">
            <strong>Discovered Candidate Index:</strong> Displays all search results discovered by the search provider, including items that were deduplicated or unselected due to source limits.
          </div>

          <div className="overflow-x-auto rounded-xl border border-[#263449] bg-[#111B2E] shadow-sm">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#18243A] border-b border-[#263449] text-slate-300 font-semibold uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="px-4 py-3">Rank</th>
                  <th className="px-4 py-3">Title & URL</th>
                  <th className="px-4 py-3">Domain</th>
                  <th className="px-4 py-3">Selected</th>
                  <th className="px-4 py-3">Snippet</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#263449] text-slate-300">
                {result.candidates.map((cand, idx) => (
                  <tr key={idx} className="hover:bg-[#18243A]/40 transition">
                    <td className="px-4 py-3 font-bold text-slate-400">#{cand.original_rank}</td>
                    <td className="px-4 py-3 font-medium text-white max-w-xs">
                      <div>{cand.title}</div>
                      <a
                        href={cand.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-[11px] text-blue-400 hover:underline flex items-center gap-1 mt-0.5 truncate"
                      >
                        <span className="truncate">{cand.url}</span>
                        <ExternalLink className="h-2.5 w-2.5 shrink-0" />
                      </a>
                    </td>
                    <td className="px-4 py-3 text-slate-300">{cand.domain}</td>
                    <td className="px-4 py-3">
                      {cand.is_selected ? (
                        <span className="rounded bg-teal-500/10 px-2 py-0.5 text-teal-400 font-semibold border border-teal-500/20">
                          Yes
                        </span>
                      ) : (
                        <span className="text-slate-500">No</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-slate-400 max-w-sm line-clamp-2">
                      {cand.snippet || 'No snippet provided.'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 4: BIBLIOGRAPHY */}
      {activeTab === 'references' && (
        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-6 shadow-sm space-y-4">
          <h2 className="text-lg font-bold text-white">Bibliography & Primary Sources</h2>
          <div className="space-y-3">
            {result.references.map((ref, idx) => (
              <div
                key={idx}
                className="flex items-start gap-3 p-3.5 rounded-xl border border-[#263449] bg-[#18243A]/40 hover:bg-[#18243A] hover:border-slate-500/50 transition"
              >
                <span className="flex h-6 w-6 items-center justify-center rounded-md bg-blue-500/10 text-xs font-bold text-blue-400 border border-blue-500/30 shrink-0">
                  {ref.citation_identifier}
                </span>
                <div className="space-y-1 flex-1">
                  <div className="font-semibold text-sm text-white">{ref.title}</div>
                  <div className="text-xs text-slate-400 flex items-center gap-2">
                    <span>{ref.domain}</span>
                    <span>&bull;</span>
                    <a
                      href={ref.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-blue-400 hover:underline flex items-center gap-1"
                    >
                      <span className="truncate max-w-md">{ref.url}</span>
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 5: OVERVIEW */}
      {activeTab === 'overview' && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="md:col-span-2 rounded-xl border border-[#263449] bg-[#111B2E] p-6 space-y-4 shadow-sm">
            <h2 className="text-lg font-bold text-white">Research Metrics Summary</h2>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
              <div className="rounded-xl border border-[#263449] bg-[#18243A] p-4 text-center shadow-sm">
                <div className="text-2xl font-bold text-blue-400">{overview.candidates_found}</div>
                <div className="text-xs uppercase tracking-wider text-slate-400 mt-1 font-medium">Discovered</div>
              </div>
              <div className="rounded-xl border border-[#263449] bg-[#18243A] p-4 text-center shadow-sm">
                <div className="text-2xl font-bold text-teal-400">{overview.sources_selected}</div>
                <div className="text-xs uppercase tracking-wider text-slate-400 mt-1 font-medium">Selected</div>
              </div>
              <div className="rounded-xl border border-[#263449] bg-[#18243A] p-4 text-center shadow-sm">
                <div className="text-2xl font-bold text-emerald-400">{overview.sources_scraped}</div>
                <div className="text-xs uppercase tracking-wider text-slate-400 mt-1 font-medium">Scraped</div>
              </div>
              <div className="rounded-xl border border-[#263449] bg-[#18243A] p-4 text-center shadow-sm">
                <div className="text-2xl font-bold text-amber-400">{overview.sources_restricted}</div>
                <div className="text-xs uppercase tracking-wider text-slate-400 mt-1 font-medium">Restricted</div>
              </div>
              <div className="rounded-xl border border-[#263449] bg-[#18243A] p-4 text-center shadow-sm">
                <div className="text-2xl font-bold text-rose-400">{overview.sources_failed}</div>
                <div className="text-xs uppercase tracking-wider text-slate-400 mt-1 font-medium">Failed</div>
              </div>
              <div className="rounded-xl border border-[#263449] bg-[#18243A] p-4 text-center shadow-sm">
                <div className="text-2xl font-bold text-indigo-400">{overview.evidence_count}</div>
                <div className="text-xs uppercase tracking-wider text-slate-400 mt-1 font-medium">Evidence Items</div>
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-6 space-y-3 shadow-sm">
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-400">Search Configuration</h2>
            <div className="space-y-2 text-xs text-slate-300">
              <div className="flex justify-between border-b border-[#263449] py-1.5">
                <span className="text-slate-400">Provider</span>
                <span className="font-semibold text-white">{overview.provider}</span>
              </div>
              <div className="flex justify-between border-b border-[#263449] py-1.5">
                <span className="text-slate-400">Category</span>
                <span className="font-semibold text-white">{overview.category}</span>
              </div>
              <div className="flex justify-between border-b border-[#263449] py-1.5">
                <span className="text-slate-400">Language</span>
                <span className="font-semibold text-white">{overview.language}</span>
              </div>
              <div className="flex justify-between border-b border-[#263449] py-1.5">
                <span className="text-slate-400">Duration</span>
                <span className="font-semibold text-white">{overview.duration_ms} ms</span>
              </div>
              <div className="flex justify-between py-1.5">
                <span className="text-slate-400">Completed</span>
                <span className="font-semibold text-white">{overview.completed_at ? new Date(overview.completed_at).toLocaleTimeString() : 'N/A'}</span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* MODAL: EXTRACTED CONTENT INSPECTOR */}
      {selectedSourceForModal && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
          <div className="relative max-h-[85vh] w-full max-w-4xl overflow-y-auto rounded-xl border border-[#263449] bg-[#111B2E] p-6 shadow-2xl">
            {/* Modal Header */}
            <div className="flex items-start justify-between border-b border-[#263449] pb-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="rounded-md bg-blue-500/10 px-2 py-0.5 text-xs font-bold text-blue-400 border border-blue-500/30">
                    {selectedSourceForModal.source_identifier}
                  </span>
                  <span className="text-xs text-slate-400">{selectedSourceForModal.domain}</span>
                </div>
                <h3 className="text-lg font-bold text-white mt-1">
                  {selectedSourceForModal.title}
                </h3>
              </div>
              <button
                onClick={() => setSelectedSourceForModal(null)}
                className="text-slate-400 hover:text-white p-1 rounded-lg transition"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="py-4 space-y-4 text-xs text-slate-300">
              <div className="flex flex-wrap items-center justify-between bg-[#18243A] p-3 rounded-lg border border-[#263449] gap-2">
                <span className="truncate max-w-lg font-mono">
                  Original URL: <a href={selectedSourceForModal.original_url} target="_blank" rel="noopener noreferrer" className="text-blue-400 hover:underline">{selectedSourceForModal.original_url}</a>
                </span>
                <span className="text-slate-400 font-mono">Method: {selectedSourceForModal.extraction_method || 'static'}</span>
              </div>

              {selectedSourceForModal.extracted_data ? (
                <div>
                  {/* Modal Sub-tabs */}
                  <div className="flex border-b border-[#263449] mb-4 space-x-1 overflow-x-auto pb-1">
                    <button
                      onClick={() => setModalTab('text')}
                      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition shrink-0 ${
                        modalTab === 'text' ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30' : 'text-slate-400 hover:text-white hover:bg-[#18243A]'
                      }`}
                    >
                      <FileText className="h-3.5 w-3.5" />
                      <span>Text ({selectedSourceForModal.extracted_data.text?.word_count || 0} words)</span>
                    </button>

                    <button
                      onClick={() => setModalTab('headings')}
                      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition shrink-0 ${
                        modalTab === 'headings' ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30' : 'text-slate-400 hover:text-white hover:bg-[#18243A]'
                      }`}
                    >
                      <Heading className="h-3.5 w-3.5" />
                      <span>Headings ({selectedSourceForModal.extracted_data.headings?.length || 0})</span>
                    </button>

                    <button
                      onClick={() => setModalTab('links')}
                      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition shrink-0 ${
                        modalTab === 'links' ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30' : 'text-slate-400 hover:text-white hover:bg-[#18243A]'
                      }`}
                    >
                      <Link2 className="h-3.5 w-3.5" />
                      <span>Links ({selectedSourceForModal.extracted_data.links?.length || 0})</span>
                    </button>

                    <button
                      onClick={() => setModalTab('images')}
                      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition shrink-0 ${
                        modalTab === 'images' ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30' : 'text-slate-400 hover:text-white hover:bg-[#18243A]'
                      }`}
                    >
                      <ImageIcon className="h-3.5 w-3.5" />
                      <span>Images ({selectedSourceForModal.extracted_data.images?.length || 0})</span>
                    </button>

                    <button
                      onClick={() => setModalTab('tables')}
                      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition shrink-0 ${
                        modalTab === 'tables' ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30' : 'text-slate-400 hover:text-white hover:bg-[#18243A]'
                      }`}
                    >
                      <TableIcon className="h-3.5 w-3.5" />
                      <span>Tables ({selectedSourceForModal.extracted_data.tables?.length || 0})</span>
                    </button>

                    <button
                      onClick={() => setModalTab('metadata')}
                      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition shrink-0 ${
                        modalTab === 'metadata' ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30' : 'text-slate-400 hover:text-white hover:bg-[#18243A]'
                      }`}
                    >
                      <Tag className="h-3.5 w-3.5" />
                      <span>Metadata</span>
                    </button>

                    <button
                      onClick={() => setModalTab('structured')}
                      className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition shrink-0 ${
                        modalTab === 'structured' ? 'bg-blue-500/20 text-blue-400 border border-blue-500/30' : 'text-slate-400 hover:text-white hover:bg-[#18243A]'
                      }`}
                    >
                      <Code2 className="h-3.5 w-3.5" />
                      <span>JSON-LD ({selectedSourceForModal.extracted_data.structured_data?.length || 0})</span>
                    </button>
                  </div>

                  {/* Sub-tab 1: Text & Paragraphs */}
                  {modalTab === 'text' && (
                    <div className="space-y-4">
                      <div>
                        <h4 className="font-bold text-sm text-white mb-2">Main Extracted Text</h4>
                        <div className="max-h-56 overflow-y-auto rounded-xl bg-[#0B1220] p-4 text-slate-300 whitespace-pre-line border border-[#263449] text-xs leading-relaxed">
                          {selectedSourceForModal.extracted_data.text?.main_text || 'No main text extracted.'}
                        </div>
                      </div>

                      {selectedSourceForModal.extracted_data.text?.paragraphs?.length > 0 && (
                        <div>
                          <h4 className="font-bold text-sm text-white mb-2">
                            Extracted Paragraphs ({selectedSourceForModal.extracted_data.text.paragraphs.length})
                          </h4>
                          <div className="max-h-56 overflow-y-auto space-y-2">
                            {selectedSourceForModal.extracted_data.text.paragraphs.map((p: string, idx: number) => (
                              <div key={idx} className="rounded-lg bg-[#0B1220] p-3 border border-[#263449] text-xs text-slate-300">
                                <span className="font-mono text-[10px] text-blue-400 font-bold mr-2">P{idx + 1}</span>
                                {p}
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Sub-tab 2: Headings */}
                  {modalTab === 'headings' && (
                    <div className="max-h-96 overflow-y-auto space-y-2">
                      {selectedSourceForModal.extracted_data.headings?.length > 0 ? (
                        selectedSourceForModal.extracted_data.headings.map((h: any, idx: number) => (
                          <div key={idx} className="flex items-center gap-2 rounded-lg bg-[#0B1220] p-2.5 border border-[#263449]">
                            <span className="rounded bg-blue-500/10 px-2 py-0.5 text-[10px] font-bold text-blue-400 border border-blue-500/20 font-mono">
                              H{h.level}
                            </span>
                            <span className="text-white text-xs font-medium">{h.text}</span>
                          </div>
                        ))
                      ) : (
                        <p className="text-slate-400 p-4">No headings found in this webpage.</p>
                      )}
                    </div>
                  )}

                  {/* Sub-tab 3: Links */}
                  {modalTab === 'links' && (
                    <div className="max-h-96 overflow-y-auto rounded-lg border border-[#263449]">
                      {selectedSourceForModal.extracted_data.links?.length > 0 ? (
                        <table className="w-full text-left text-xs">
                          <thead className="bg-[#18243A] text-slate-300 uppercase tracking-wider text-[10px] sticky top-0 border-b border-[#263449]">
                            <tr>
                              <th className="p-2.5">Type</th>
                              <th className="p-2.5">Anchor Text</th>
                              <th className="p-2.5">Target URL</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-[#263449] text-slate-300">
                            {selectedSourceForModal.extracted_data.links.map((link: any, idx: number) => (
                              <tr key={idx} className="hover:bg-[#18243A]/40 transition">
                                <td className="p-2.5">
                                  <span className={`rounded px-1.5 py-0.5 text-[10px] font-semibold border ${
                                    link.is_internal ? 'bg-teal-500/10 text-teal-400 border-teal-500/20' : 'bg-blue-500/10 text-blue-400 border-blue-500/20'
                                  }`}>
                                    {link.is_internal ? 'Internal' : 'External'}
                                  </span>
                                </td>
                                <td className="p-2.5 font-medium text-white max-w-xs truncate">{link.text || '(empty)'}</td>
                                <td className="p-2.5 text-blue-400 max-w-sm truncate font-mono">
                                  <a href={link.resolved_url || link.href} target="_blank" rel="noopener noreferrer" className="hover:underline">
                                    {link.resolved_url || link.href}
                                  </a>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      ) : (
                        <p className="text-slate-400 p-4">No links found in this webpage.</p>
                      )}
                    </div>
                  )}

                  {/* Sub-tab 4: Images */}
                  {modalTab === 'images' && (
                    <div className="max-h-96 overflow-y-auto grid grid-cols-1 sm:grid-cols-2 gap-3">
                      {selectedSourceForModal.extracted_data.images?.length > 0 ? (
                        selectedSourceForModal.extracted_data.images.map((img: any, idx: number) => (
                          <div key={idx} className="rounded-xl border border-[#263449] bg-[#0B1220] p-3 space-y-1">
                            <div className="text-xs font-semibold text-white truncate">{img.alt || 'No alt text'}</div>
                            <div className="text-[11px] text-blue-400 truncate font-mono">
                              <a href={img.resolved_url || img.src} target="_blank" rel="noopener noreferrer" className="hover:underline">
                                {img.resolved_url || img.src}
                              </a>
                            </div>
                            {(img.width || img.height) && (
                              <div className="text-[10px] text-slate-500 font-mono">{img.width || '?'} &times; {img.height || '?'} px</div>
                            )}
                          </div>
                        ))
                      ) : (
                        <p className="text-slate-400 p-4 col-span-2">No images found in this webpage.</p>
                      )}
                    </div>
                  )}

                  {/* Sub-tab 5: Tables */}
                  {modalTab === 'tables' && (
                    <div className="max-h-96 overflow-y-auto space-y-4">
                      {selectedSourceForModal.extracted_data.tables?.length > 0 ? (
                        selectedSourceForModal.extracted_data.tables.map((t: any, idx: number) => (
                          <div key={idx} className="rounded-xl border border-[#263449] bg-[#0B1220] p-3 space-y-2">
                            <div className="font-bold text-xs text-slate-200">
                              Table #{idx + 1} {t.caption ? `— ${t.caption}` : ''} ({t.row_count || t.rows?.length || 0} rows)
                            </div>
                            <div className="overflow-x-auto">
                              <table className="w-full text-left text-xs border border-[#263449]">
                                {t.headers?.length > 0 && (
                                  <thead className="bg-[#18243A] text-slate-300 font-semibold">
                                    <tr>
                                      {t.headers.map((h: string, hi: number) => (
                                        <th key={hi} className="p-2 border border-[#263449]">{h}</th>
                                      ))}
                                    </tr>
                                  </thead>
                                )}
                                <tbody className="divide-y divide-[#263449]">
                                  {(t.rows || []).slice(0, 10).map((row: string[], ri: number) => (
                                    <tr key={ri} className="hover:bg-[#18243A]/40 transition">
                                      {row.map((cell: string, ci: number) => (
                                        <td key={ci} className="p-2 border border-[#263449] text-slate-300">{cell}</td>
                                      ))}
                                    </tr>
                                  ))}
                                </tbody>
                              </table>
                            </div>
                          </div>
                        ))
                      ) : (
                        <p className="text-slate-400 p-4">No structured tables found in this webpage.</p>
                      )}
                    </div>
                  )}

                  {/* Sub-tab 6: Metadata */}
                  {modalTab === 'metadata' && (
                    <div className="max-h-96 overflow-y-auto space-y-3">
                      {selectedSourceForModal.extracted_data.metadata ? (
                        <div className="space-y-3">
                          {selectedSourceForModal.extracted_data.metadata.open_graph && (
                            <div className="rounded-xl bg-[#0B1220] p-3.5 border border-[#263449] space-y-1">
                              <div className="font-bold text-xs text-teal-400">Open Graph Tags</div>
                              {Object.entries(selectedSourceForModal.extracted_data.metadata.open_graph).map(([k, v]) => (
                                <div key={k} className="flex justify-between text-xs py-0.5 border-b border-[#263449]/50">
                                  <span className="text-slate-400 font-mono">{k}:</span>
                                  <span className="text-slate-200 font-medium truncate max-w-md">{String(v)}</span>
                                </div>
                              ))}
                            </div>
                          )}

                          {selectedSourceForModal.extracted_data.metadata.standard && (
                            <div className="rounded-xl bg-[#0B1220] p-3.5 border border-[#263449] space-y-1">
                              <div className="font-bold text-xs text-blue-400">Standard Meta</div>
                              {Object.entries(selectedSourceForModal.extracted_data.metadata.standard).map(([k, v]) => (
                                <div key={k} className="flex justify-between text-xs py-0.5 border-b border-[#263449]/50">
                                  <span className="text-slate-400 font-mono">{k}:</span>
                                  <span className="text-slate-200 font-medium truncate max-w-md">{String(v)}</span>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      ) : (
                        <p className="text-slate-400 p-4">No metadata extracted.</p>
                      )}
                    </div>
                  )}

                  {/* Sub-tab 7: JSON-LD */}
                  {modalTab === 'structured' && (
                    <div className="max-h-96 overflow-y-auto space-y-2">
                      {selectedSourceForModal.extracted_data.structured_data?.length > 0 ? (
                        selectedSourceForModal.extracted_data.structured_data.map((item: any, idx: number) => (
                          <pre key={idx} className="rounded-xl bg-[#0B1220] p-4 text-[11px] font-mono text-teal-400 border border-[#263449] overflow-x-auto leading-relaxed">
                            {JSON.stringify(item, null, 2)}
                          </pre>
                        ))
                      ) : (
                        <p className="text-slate-400 p-4">No JSON-LD structured data found in this webpage.</p>
                      )}
                    </div>
                  )}
                </div>
              ) : (
                <p className="text-slate-400 p-4">No content extracted for this source.</p>
              )}
            </div>

            {/* Modal Footer */}
            <div className="border-t border-[#263449] pt-4 text-right">
              <button
                onClick={() => setSelectedSourceForModal(null)}
                className="rounded-lg bg-[#18243A] px-4 py-2 text-xs font-semibold text-slate-200 hover:bg-[#263449] hover:text-white border border-[#263449] transition shadow-sm"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
