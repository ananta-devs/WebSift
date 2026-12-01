'use client';

import React, { useState } from 'react';
import { ScrapingResult } from '@/types/scraping';
import { getDownloadUrl } from '@/lib/api';
import {
  Download,
  Trash2,
  PlusCircle,
  FileText,
  Heading,
  Link2,
  Image as ImageIcon,
  Table as TableIcon,
  Tag,
  Code2,
  Globe,
  FileCode,
  FileSpreadsheet,
} from 'lucide-react';

import OverviewTab from './tabs/OverviewTab';
import TextTab from './tabs/TextTab';
import HeadingsTab from './tabs/HeadingsTab';
import LinksTab from './tabs/LinksTab';
import ImagesTab from './tabs/ImagesTab';
import TablesTab from './tabs/TablesTab';
import MetadataTab from './tabs/MetadataTab';
import StructuredDataTab from './tabs/StructuredDataTab';
import HtmlTab from './tabs/HtmlTab';

interface ResultsDashboardProps {
  result: ScrapingResult;
  onNewJob: () => void;
  onDeleteJob: (jobId: string) => void;
}

type TabType =
  | 'overview'
  | 'text'
  | 'headings'
  | 'links'
  | 'images'
  | 'tables'
  | 'metadata'
  | 'structured'
  | 'html';

export default function ResultsDashboard({ result, onNewJob, onDeleteJob }: ResultsDashboardProps) {
  const [activeTab, setActiveTab] = useState<TabType>('overview');
  const [downloadDropdown, setDownloadDropdown] = useState(false);

  const tabs: { key: TabType; label: string; count?: number; icon: any }[] = [
    { key: 'overview', label: 'Overview', icon: Globe },
    { key: 'text', label: 'Text', count: result.stats.word_count, icon: FileText },
    { key: 'headings', label: 'Headings', count: result.stats.heading_count, icon: Heading },
    { key: 'links', label: 'Links', count: result.stats.link_count, icon: Link2 },
    { key: 'images', label: 'Images', count: result.stats.image_count, icon: ImageIcon },
    { key: 'tables', label: 'Tables', count: result.stats.table_count, icon: TableIcon },
    { key: 'metadata', label: 'Metadata', icon: Tag },
    { key: 'structured', label: 'JSON-LD', count: result.stats.structured_data_count, icon: Code2 },
    { key: 'html', label: 'HTML', icon: FileCode },
  ];

  const handleDownload = (format: string) => {
    setDownloadDropdown(false);
    window.location.href = getDownloadUrl(result.job_id, format);
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 space-y-6">
      {/* Top Action Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#263449] pb-6">
        <div>
          <span className="text-xs font-mono text-slate-400">Job: {result.job_id}</span>
          <h2 className="text-xl sm:text-2xl font-bold text-white tracking-tight truncate max-w-2xl mt-0.5">
            {result.page_info.title || result.page_info.domain}
          </h2>
        </div>

        {/* Action Buttons */}
        <div className="flex flex-wrap items-center gap-2.5">
          {/* Download All (ZIP) */}
          <button
            onClick={() => handleDownload('zip')}
            className="flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 shadow-sm transition"
          >
            <Download className="h-3.5 w-3.5" />
            <span>Download All (ZIP)</span>
          </button>

          {/* Format Menu */}
          <div className="relative">
            <button
              onClick={() => setDownloadDropdown(!downloadDropdown)}
              className="flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#111B2E] px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-[#18243A] hover:text-white transition shadow-sm"
            >
              <FileSpreadsheet className="h-3.5 w-3.5 text-blue-400" />
              <span>Export Formats</span>
            </button>

            {downloadDropdown && (
              <div className="absolute right-0 mt-2 w-52 rounded-xl border border-[#263449] bg-[#111B2E] p-1.5 shadow-2xl z-50 text-xs">
                <button
                  onClick={() => handleDownload('json')}
                  className="w-full text-left px-3 py-1.5 rounded-lg text-slate-300 hover:bg-[#18243A] hover:text-white transition"
                >
                  JSON (.json)
                </button>
                <button
                  onClick={() => handleDownload('xlsx')}
                  className="w-full text-left px-3 py-1.5 rounded-lg text-slate-300 hover:bg-[#18243A] hover:text-white transition"
                >
                  Excel Workbook (.xlsx)
                </button>
                <button
                  onClick={() => handleDownload('pdf')}
                  className="w-full text-left px-3 py-1.5 rounded-lg text-slate-300 hover:bg-[#18243A] hover:text-white transition"
                >
                  PDF Report (.pdf)
                </button>
                <button
                  onClick={() => handleDownload('csv')}
                  className="w-full text-left px-3 py-1.5 rounded-lg text-slate-300 hover:bg-[#18243A] hover:text-white transition"
                >
                  CSV Bundle (.zip)
                </button>
                <button
                  onClick={() => handleDownload('markdown')}
                  className="w-full text-left px-3 py-1.5 rounded-lg text-slate-300 hover:bg-[#18243A] hover:text-white transition"
                >
                  Markdown (.md)
                </button>
                <button
                  onClick={() => handleDownload('txt')}
                  className="w-full text-left px-3 py-1.5 rounded-lg text-slate-300 hover:bg-[#18243A] hover:text-white transition"
                >
                  Plain Text (.txt)
                </button>
                <button
                  onClick={() => handleDownload('html')}
                  className="w-full text-left px-3 py-1.5 rounded-lg text-slate-300 hover:bg-[#18243A] hover:text-white transition"
                >
                  Reader HTML (.html)
                </button>
              </div>
            )}
          </div>

          {/* New Scrape */}
          <button
            onClick={onNewJob}
            className="flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#111B2E] px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-[#18243A] hover:text-white transition shadow-sm"
          >
            <PlusCircle className="h-3.5 w-3.5 text-teal-400" />
            <span>New Scrape</span>
          </button>

          {/* Delete Result */}
          <button
            onClick={() => {
              if (confirm('Delete this scraping result and job history?')) {
                onDeleteJob(result.job_id);
              }
            }}
            className="flex items-center gap-1.5 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs font-semibold text-rose-400 hover:bg-rose-500/20 transition shadow-sm"
            title="Delete this result"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Metrics Ribbon Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-3.5 shadow-sm hover:border-slate-500/50 transition">
          <span className="text-[11px] text-slate-400 block font-medium">HTTP Status</span>
          <span className="text-lg font-bold text-teal-400">{result.page_info.http_status}</span>
        </div>

        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-3.5 shadow-sm hover:border-slate-500/50 transition">
          <span className="text-[11px] text-slate-400 block font-medium">Words</span>
          <span className="text-lg font-bold text-white">{result.stats.word_count}</span>
        </div>

        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-3.5 shadow-sm hover:border-slate-500/50 transition">
          <span className="text-[11px] text-slate-400 block font-medium">Headings</span>
          <span className="text-lg font-bold text-blue-400">{result.stats.heading_count}</span>
        </div>

        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-3.5 shadow-sm hover:border-slate-500/50 transition">
          <span className="text-[11px] text-slate-400 block font-medium">Links</span>
          <span className="text-lg font-bold text-teal-400">{result.stats.link_count}</span>
        </div>

        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-3.5 shadow-sm hover:border-slate-500/50 transition">
          <span className="text-[11px] text-slate-400 block font-medium">Images</span>
          <span className="text-lg font-bold text-indigo-400">{result.stats.image_count}</span>
        </div>

        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-3.5 shadow-sm hover:border-slate-500/50 transition">
          <span className="text-[11px] text-slate-400 block font-medium">Tables</span>
          <span className="text-lg font-bold text-amber-400">{result.stats.table_count}</span>
        </div>

        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-3.5 shadow-sm hover:border-slate-500/50 transition col-span-2 sm:col-span-1">
          <span className="text-[11px] text-slate-400 block font-medium">Duration</span>
          <span className="text-lg font-bold text-slate-200">{result.page_info.duration_seconds}s</span>
        </div>
      </div>

      {/* Tabs Bar */}
      <div className="border-b border-[#263449] flex items-center gap-1 overflow-x-auto pb-px">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.key;

          return (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`flex items-center gap-2 px-4 py-2.5 text-xs font-semibold rounded-t-lg transition whitespace-nowrap border-b-2 ${
                isActive
                  ? 'border-blue-500 text-blue-400 bg-[#111B2E]'
                  : 'border-transparent text-slate-400 hover:text-slate-200 hover:bg-[#111B2E]/50'
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              <span>{tab.label}</span>
              {tab.count !== undefined && (
                <span
                  className={`rounded-full px-2 py-0.2 text-[10px] font-mono ${
                    isActive ? 'bg-blue-500/20 text-blue-300' : 'bg-[#18243A] text-slate-400'
                  }`}
                >
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Tab Panels */}
      <div className="pt-2">
        {activeTab === 'overview' && <OverviewTab result={result} />}
        {activeTab === 'text' && <TextTab text={result.text} />}
        {activeTab === 'headings' && <HeadingsTab headings={result.headings} />}
        {activeTab === 'links' && <LinksTab links={result.links} />}
        {activeTab === 'images' && <ImagesTab images={result.images} />}
        {activeTab === 'tables' && <TablesTab tables={result.tables} />}
        {activeTab === 'metadata' && <MetadataTab metadata={result.metadata} />}
        {activeTab === 'structured' && <StructuredDataTab structuredData={result.structured_data} />}
        {activeTab === 'html' && <HtmlTab sanitizedHtml={result.sanitized_html} />}
      </div>
    </div>
  );
}
