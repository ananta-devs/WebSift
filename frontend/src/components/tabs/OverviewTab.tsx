'use client';

import React from 'react';
import { ScrapingResult } from '@/types/scraping';
import { ExternalLink, CheckCircle2, AlertTriangle, ShieldCheck, Clock, Globe } from 'lucide-react';

export default function OverviewTab({ result }: { result: ScrapingResult }) {
  const { page_info } = result;

  return (
    <div className="space-y-6">
      {/* Target & Final URL Card */}
      <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-5 shadow-sm">
        <h4 className="text-sm font-semibold text-white mb-4 flex items-center gap-2">
          <Globe className="h-4 w-4 text-blue-400" />
          <span>Page Identity & Destination</span>
        </h4>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div>
            <span className="text-slate-400 block mb-1">Page Title:</span>
            <span className="text-white font-medium text-sm">{page_info.title || 'Untitled Document'}</span>
          </div>

          <div>
            <span className="text-slate-400 block mb-1">Target Domain:</span>
            <span className="text-white font-mono">{page_info.domain}</span>
          </div>

          <div className="col-span-full">
            <span className="text-slate-400 block mb-1">Final Resolved URL:</span>
            <a
              href={page_info.final_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-blue-400 hover:underline flex items-center gap-1 font-mono break-all"
            >
              <span>{page_info.final_url}</span>
              <ExternalLink className="h-3 w-3 flex-shrink-0" />
            </a>
          </div>

          {page_info.canonical_url && (
            <div className="col-span-full">
              <span className="text-slate-400 block mb-1">Canonical Tag URL:</span>
              <span className="text-slate-300 font-mono break-all">{page_info.canonical_url}</span>
            </div>
          )}

          {page_info.meta_description && (
            <div className="col-span-full">
              <span className="text-slate-400 block mb-1">Meta Description:</span>
              <p className="text-slate-300 italic leading-relaxed">{page_info.meta_description}</p>
            </div>
          )}
        </div>
      </div>

      {/* Execution Diagnostics */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-4 shadow-sm">
          <div className="flex items-center gap-2 text-xs text-slate-400 mb-1">
            <Clock className="h-4 w-4 text-blue-400" />
            <span>Execution Duration</span>
          </div>
          <span className="text-xl font-bold text-white">{page_info.duration_seconds}s</span>
          <span className="text-[11px] text-slate-400 block mt-1">
            Method: <strong className="text-blue-400 uppercase">{page_info.extraction_method}</strong>
          </span>
        </div>

        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-4 shadow-sm">
          <div className="flex items-center gap-2 text-xs text-slate-400 mb-1">
            <CheckCircle2 className="h-4 w-4 text-teal-400" />
            <span>HTTP Response Status</span>
          </div>
          <span className="text-xl font-bold text-teal-400">{page_info.http_status} OK</span>
          <span className="text-[11px] text-slate-400 block mt-1 font-mono">
            Type: {page_info.content_type?.split(';')[0] || 'text/html'}
          </span>
        </div>

        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-4 shadow-sm">
          <div className="flex items-center gap-2 text-xs text-slate-400 mb-1">
            <ShieldCheck className="h-4 w-4 text-teal-400" />
            <span>Robots.txt Policy</span>
          </div>
          <span className="text-xl font-bold text-teal-400 uppercase">{page_info.robots_decision}</span>
          <span className="text-[11px] text-slate-400 block mt-1">Evaluated against RFC 9309</span>
        </div>
      </div>

      {/* Warnings Banner if any */}
      {page_info.warnings && page_info.warnings.length > 0 && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 shadow-sm">
          <div className="flex items-center gap-2 text-amber-400 font-semibold text-sm mb-2">
            <AlertTriangle className="h-4 w-4" />
            <span>Extraction Warnings</span>
          </div>
          <ul className="list-disc list-inside space-y-1 text-xs text-amber-200/90">
            {page_info.warnings.map((w, idx) => (
              <li key={idx}>{w}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
