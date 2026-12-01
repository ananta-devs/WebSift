'use client';

import React, { useState } from 'react';
import { Search, Clipboard, X, Zap, Cpu, Sparkles, AlertCircle } from 'lucide-react';
import { z } from 'zod';

const urlSchema = z.string().trim().min(1, 'Please enter a URL').refine((val) => {
  try {
    const url = new URL(val);
    return url.protocol === 'http:' || url.protocol === 'https:';
  } catch {
    return false;
  }
}, { message: 'Must be a valid HTTP or HTTPS URL' });

interface ScraperHeroProps {
  onStartScrape: (url: string, mode: 'auto' | 'static' | 'playwright') => void;
  isLoading: boolean;
}

export default function ScraperHero({ onStartScrape, isLoading }: ScraperHeroProps) {
  const [url, setUrl] = useState('');
  const [mode, setMode] = useState<'auto' | 'static' | 'playwright'>('auto');
  const [error, setError] = useState<string | null>(null);

  const handlePaste = async () => {
    try {
      const text = await navigator.clipboard.readText();
      setUrl(text.trim());
      setError(null);
    } catch {
      // Permission denied or not supported
    }
  };

  const handleClear = () => {
    setUrl('');
    setError(null);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    let targetUrl = url.trim();
    if (!targetUrl) {
      setError('Please enter a target webpage URL.');
      return;
    }

    if (!targetUrl.includes('://')) {
      targetUrl = `https://${targetUrl}`;
    }

    const validation = urlSchema.safeParse(targetUrl);
    if (!validation.success) {
      setError(validation.error.errors[0].message);
      return;
    }

    onStartScrape(targetUrl, mode);
  };

  return (
    <div className="mx-auto max-w-4xl py-12 px-4 text-center">
      {/* Badge & Title */}
      <div className="inline-flex items-center gap-2 rounded-full border border-blue-500/30 bg-blue-500/10 px-3.5 py-1 text-xs font-medium text-blue-400 mb-4 shadow-[0_0_15px_-3px_rgba(59,130,246,0.15)]">
        <Sparkles className="h-3.5 w-3.5" />
        <span>Unified Single-Page Scraping & Data Normalization</span>
      </div>

      <h2 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-white mb-3">
        Extract Structured Data from Any Webpage
      </h2>
      <p className="text-sm sm:text-base text-slate-400 max-w-2xl mx-auto mb-8 leading-relaxed">
        Input a public URL to extract metadata, readable text, headings, links, images, tables, and JSON-LD schemas.
        Export seamlessly to JSON, Excel, PDF, CSV, or ZIP.
      </p>

      {/* Main Input Box */}
      <form onSubmit={handleSubmit} className="relative mx-auto max-w-3xl">
        <div className="flex flex-col sm:flex-row items-center gap-2 rounded-xl border border-[#263449] bg-[#111B2E] p-2 shadow-xl focus-within:border-blue-500 focus-within:ring-2 focus-within:ring-blue-500/20 transition-all">
          <div className="flex items-center flex-1 w-full px-3">
            <Search className="h-5 w-5 text-slate-400 mr-2 flex-shrink-0" />
            <input
              type="text"
              value={url}
              onChange={(e) => {
                setUrl(e.target.value);
                if (error) setError(null);
              }}
              placeholder="https://example.com/article"
              disabled={isLoading}
              className="w-full bg-transparent text-sm sm:text-base text-white placeholder-slate-500 focus:outline-none"
            />
            {url && (
              <button
                type="button"
                onClick={handleClear}
                title="Clear input"
                className="text-slate-400 hover:text-white p-1 transition"
              >
                <X className="h-4 w-4" />
              </button>
            )}
            <button
              type="button"
              onClick={handlePaste}
              title="Paste from clipboard"
              className="ml-1 flex items-center gap-1.5 rounded-lg bg-[#18243A] px-2.5 py-1.5 text-xs text-slate-300 hover:bg-[#263449] hover:text-white border border-[#263449] transition shadow-sm"
            >
              <Clipboard className="h-3.5 w-3.5" />
              <span className="hidden sm:inline font-medium">Paste</span>
            </button>
          </div>

          <button
            type="submit"
            disabled={isLoading}
            className="w-full sm:w-auto flex items-center justify-center gap-2 rounded-lg bg-blue-600 px-6 py-3 font-semibold text-white shadow-md hover:bg-blue-500 active:scale-[0.99] disabled:opacity-50 transition-all"
          >
            {isLoading ? (
              <>
                <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
                <span>Scraping...</span>
              </>
            ) : (
              <span>Start Scraping</span>
            )}
          </button>
        </div>

        {/* Validation Error Message */}
        {error && (
          <div className="mt-2.5 flex items-center gap-1.5 text-xs text-rose-400 text-left px-2">
            <AlertCircle className="h-3.5 w-3.5 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Mode Selector */}
        <div className="mt-5 flex flex-wrap items-center justify-center gap-2.5 text-xs">
          <span className="text-slate-400 font-medium mr-1">Scraping Engine:</span>

          <label
            className={`flex items-center gap-1.5 cursor-pointer rounded-lg border px-3 py-1.5 transition-all shadow-sm ${
              mode === 'auto'
                ? 'border-blue-500 bg-blue-500/10 text-blue-400 font-semibold shadow-[0_0_10px_rgba(59,130,246,0.15)]'
                : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:border-slate-500 hover:text-slate-200'
            }`}
          >
            <input
              type="radio"
              name="mode"
              value="auto"
              checked={mode === 'auto'}
              onChange={() => setMode('auto')}
              className="hidden"
            />
            <Sparkles className="h-3.5 w-3.5 text-blue-400" />
            <span>Automatic (Recommended)</span>
          </label>

          <label
            className={`flex items-center gap-1.5 cursor-pointer rounded-lg border px-3 py-1.5 transition-all shadow-sm ${
              mode === 'static'
                ? 'border-blue-500 bg-blue-500/10 text-blue-400 font-semibold shadow-[0_0_10px_rgba(59,130,246,0.15)]'
                : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:border-slate-500 hover:text-slate-200'
            }`}
          >
            <input
              type="radio"
              name="mode"
              value="static"
              checked={mode === 'static'}
              onChange={() => setMode('static')}
              className="hidden"
            />
            <Zap className="h-3.5 w-3.5 text-teal-400" />
            <span>Static HTML Only</span>
          </label>

          <label
            className={`flex items-center gap-1.5 cursor-pointer rounded-lg border px-3 py-1.5 transition-all shadow-sm ${
              mode === 'playwright'
                ? 'border-blue-500 bg-blue-500/10 text-blue-400 font-semibold shadow-[0_0_10px_rgba(59,130,246,0.15)]'
                : 'border-[#263449] bg-[#111B2E] text-slate-400 hover:border-slate-500 hover:text-slate-200'
            }`}
          >
            <input
              type="radio"
              name="mode"
              value="playwright"
              checked={mode === 'playwright'}
              onChange={() => setMode('playwright')}
              className="hidden"
            />
            <Cpu className="h-3.5 w-3.5 text-indigo-400" />
            <span>JavaScript Rendered</span>
          </label>
        </div>
      </form>
    </div>
  );
}
