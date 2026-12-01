'use client';

import React, { useState } from 'react';
import { Copy, Check, Code2 } from 'lucide-react';

export default function StructuredDataTab({ structuredData }: { structuredData: Record<string, any>[] }) {
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null);

  const handleCopy = async (data: any, idx: number) => {
    try {
      await navigator.clipboard.writeText(JSON.stringify(data, null, 2));
      setCopiedIdx(idx);
      setTimeout(() => setCopiedIdx(null), 1500);
    } catch {
      // Fallback
    }
  };

  return (
    <div className="space-y-6">
      {structuredData.length > 0 ? (
        structuredData.map((item, idx) => {
          const schemaType = item['@type'] || 'Structured Entity';
          const jsonString = JSON.stringify(item, null, 2);

          return (
            <div
              key={idx}
              className="rounded-xl border border-[#263449] bg-[#111B2E] overflow-hidden shadow-sm"
            >
              <div className="flex items-center justify-between bg-[#18243A] px-5 py-3 border-b border-[#263449]">
                <div className="flex items-center gap-2">
                  <Code2 className="h-4 w-4 text-teal-400" />
                  <span className="text-sm font-bold text-white">
                    Schema #{idx + 1}: <span className="text-teal-400">{schemaType}</span>
                  </span>
                </div>

                <button
                  onClick={() => handleCopy(item, idx)}
                  className="flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#111B2E] px-3 py-1.5 text-xs font-medium text-slate-300 hover:bg-[#263449] hover:text-white transition shadow-sm"
                >
                  {copiedIdx === idx ? (
                    <Check className="h-3.5 w-3.5 text-teal-400" />
                  ) : (
                    <Copy className="h-3.5 w-3.5 text-blue-400" />
                  )}
                  <span>{copiedIdx === idx ? 'Copied' : 'Copy JSON'}</span>
                </button>
              </div>

              <div className="p-4 bg-[#0B1220] overflow-x-auto">
                <pre className="font-mono text-xs text-slate-300 leading-relaxed">
                  {jsonString}
                </pre>
              </div>
            </div>
          );
        })
      ) : (
        <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-12 text-center text-slate-400 text-sm shadow-sm">
          No JSON-LD or Schema.org structured metadata discovered on this page.
        </div>
      )}
    </div>
  );
}
