'use client';

import React, { useState } from 'react';
import { Copy, Check, Eye, Code } from 'lucide-react';

export default function HtmlTab({ sanitizedHtml }: { sanitizedHtml: string }) {
  const [viewSource, setViewSource] = useState(false);
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(sanitizedHtml);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // Fallback
    }
  };

  return (
    <div className="space-y-4">
      {/* Controls */}
      <div className="flex items-center justify-between rounded-xl border border-[#263449] bg-[#111B2E] p-3 text-xs shadow-sm">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setViewSource(false)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border transition shadow-sm ${
              !viewSource
                ? 'border-blue-500 bg-blue-500/10 text-blue-400 font-semibold'
                : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:text-white hover:bg-[#18243A]'
            }`}
          >
            <Eye className="h-3.5 w-3.5 text-blue-400" />
            <span>Reader Preview</span>
          </button>

          <button
            onClick={() => setViewSource(true)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border transition shadow-sm ${
              viewSource
                ? 'border-blue-500 bg-blue-500/10 text-blue-400 font-semibold'
                : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:text-white hover:bg-[#18243A]'
            }`}
          >
            <Code className="h-3.5 w-3.5 text-teal-400" />
            <span>Sanitized Source</span>
          </button>
        </div>

        <button
          onClick={handleCopy}
          className="flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#18243A] px-3 py-1.5 text-xs font-medium text-slate-300 hover:bg-[#263449] hover:text-white transition shadow-sm"
        >
          {copied ? <Check className="h-3.5 w-3.5 text-teal-400" /> : <Copy className="h-3.5 w-3.5" />}
          <span>{copied ? 'Copied' : 'Copy HTML'}</span>
        </button>
      </div>

      {/* Content Container */}
      <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-6 shadow-sm overflow-hidden">
        {viewSource ? (
          <pre className="font-mono text-xs text-slate-300 whitespace-pre-wrap break-all max-h-[600px] overflow-y-auto bg-[#0B1220] p-4 rounded-lg border border-[#263449]">
            {sanitizedHtml}
          </pre>
        ) : (
          <div
            className="prose prose-invert max-w-none text-sm text-slate-200 leading-relaxed max-h-[600px] overflow-y-auto pr-2"
            dangerouslySetInnerHTML={{ __html: sanitizedHtml }}
          />
        )}
      </div>
    </div>
  );
}
