'use client';

import React, { useState } from 'react';
import { Search, Sparkles, SlidersHorizontal, ChevronDown, ChevronUp, AlertCircle } from 'lucide-react';
import { CreateResearchJobOptions } from '@/lib/api';

const EXAMPLE_SUGGESTIONS = [
  'Artificial Intelligence',
  'Green Computing',
  'Cybersecurity',
  'Machine Learning',
  'Renewable Energy',
];

interface ResearchHeroProps {
  onStartResearch: (options: CreateResearchJobOptions) => void;
  isLoading: boolean;
}

export default function ResearchHero({ onStartResearch, isLoading }: ResearchHeroProps) {
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState<'general' | 'news' | 'science'>('general');
  const [language, setLanguage] = useState('all');
  const [timeRange, setTimeRange] = useState<string>('');
  const [safesearch, setSafesearch] = useState<number>(1);
  const [sourceLimit, setSourceLimit] = useState<number>(8);
  const [mode, setMode] = useState<'auto' | 'static' | 'playwright'>('auto');
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const trimmed = query.trim();
    if (!trimmed) {
      setError('Please enter a research topic or question.');
      return;
    }
    if (trimmed.length < 2) {
      setError('Search query must be at least 2 characters.');
      return;
    }

    onStartResearch({
      query: trimmed,
      category,
      language,
      time_range: timeRange || null,
      safesearch,
      source_limit: sourceLimit,
      mode,
    });
  };

  const handleSuggestionClick = (suggestion: string) => {
    setQuery(suggestion);
    setError(null);
  };

  return (
    <div className="relative overflow-hidden pt-12 pb-8 px-4 text-center">
      <div className="mx-auto max-w-4xl space-y-4">
        {/* Badge */}
        <div className="inline-flex items-center gap-2 rounded-full border border-teal-500/30 bg-teal-500/10 px-3.5 py-1 text-xs font-medium text-teal-400 shadow-[0_0_15px_-3px_rgba(20,184,166,0.15)]">
          <Sparkles className="h-3.5 w-3.5" />
          <span>Source-Attributed Topic Research</span>
        </div>

        {/* Headline */}
        <h1 className="text-3xl sm:text-4xl md:text-5xl font-extrabold tracking-tight text-white">
          Discover information from across the web.
        </h1>

        {/* Description */}
        <p className="mx-auto max-w-2xl text-sm sm:text-base text-slate-400 leading-relaxed">
          Search a topic, extract relevant webpages and explore their original sources with deterministic citation links.
        </p>

        {/* Search Bar Form */}
        <form onSubmit={handleSubmit} className="mx-auto mt-6 max-w-3xl">
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center rounded-xl border border-[#263449] bg-[#111B2E] p-2 shadow-xl focus-within:border-blue-500 focus-within:ring-2 focus-within:ring-blue-500/20 transition-all">
            <div className="flex flex-1 items-center gap-3 px-3 py-1">
              <Search className="h-5 w-5 text-slate-400 shrink-0" />
              <input
                type="text"
                value={query}
                onChange={(e) => {
                  setQuery(e.target.value);
                  if (error) setError(null);
                }}
                placeholder="Enter a topic, keyword or research question..."
                className="w-full bg-transparent text-sm sm:text-base text-white placeholder-slate-400 focus:outline-none"
                disabled={isLoading}
              />
              {query && (
                <button
                  type="button"
                  onClick={() => setQuery('')}
                  className="text-xs text-slate-400 hover:text-white px-1 transition"
                >
                  ✕
                </button>
              )}
            </div>

            <div className="flex items-center gap-2 mt-2 sm:mt-0 pt-2 sm:pt-0 border-t sm:border-t-0 sm:border-l border-[#263449] px-2 justify-end">
              <button
                type="button"
                onClick={() => setShowAdvanced(!showAdvanced)}
                className={`flex items-center gap-1.5 px-3 py-2 text-xs font-medium rounded-lg border transition shadow-sm ${
                  showAdvanced
                    ? 'border-blue-500/50 bg-blue-500/10 text-blue-300'
                    : 'border-[#263449] bg-[#18243A] text-slate-300 hover:bg-[#263449] hover:text-white'
                }`}
                title="Filters & Advanced Options"
              >
                <SlidersHorizontal className="h-3.5 w-3.5 text-blue-400" />
                <span className="hidden md:inline">Filters</span>
                {showAdvanced ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
              </button>

              <button
                type="submit"
                disabled={isLoading}
                className="rounded-lg bg-blue-600 px-5 py-2.5 text-xs sm:text-sm font-semibold text-white shadow-md hover:bg-blue-500 active:scale-[0.99] disabled:opacity-50 transition-all"
              >
                {isLoading ? 'Searching...' : 'Start Research'}
              </button>
            </div>
          </div>

          {/* Validation Error Message */}
          {error && (
            <div className="mt-2.5 flex items-center justify-center gap-1.5 text-xs text-rose-400">
              <AlertCircle className="h-3.5 w-3.5 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Example Suggestions */}
          <div className="mt-4 flex flex-wrap items-center justify-center gap-2 text-xs text-slate-400">
            <span className="text-slate-500 font-medium">Suggestions:</span>
            {EXAMPLE_SUGGESTIONS.map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => handleSuggestionClick(item)}
                className="rounded-lg border border-[#263449] bg-[#111B2E] px-2.5 py-1 text-slate-300 hover:border-blue-500/50 hover:bg-[#18243A] hover:text-white transition shadow-sm"
              >
                {item}
              </button>
            ))}
          </div>

          {/* Collapsible Advanced Filters */}
          {showAdvanced && (
            <div className="mt-4 rounded-xl border border-[#263449] bg-[#18243A]/80 p-4 text-left shadow-lg transition">
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4 text-xs">
                {/* Category */}
                <div>
                  <label className="block font-medium text-slate-300 mb-1">Search Category</label>
                  <select
                    value={category}
                    onChange={(e: any) => setCategory(e.target.value)}
                    className="w-full rounded-lg border border-[#263449] bg-[#111B2E] px-3 py-1.5 text-slate-200 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500/30"
                  >
                    <option value="general">General Web</option>
                    <option value="news">News</option>
                    <option value="science">Academic & Science</option>
                  </select>
                </div>

                {/* Freshness / Time Range */}
                <div>
                  <label className="block font-medium text-slate-300 mb-1">Freshness / Date Range</label>
                  <select
                    value={timeRange}
                    onChange={(e) => setTimeRange(e.target.value)}
                    className="w-full rounded-lg border border-[#263449] bg-[#111B2E] px-3 py-1.5 text-slate-200 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500/30"
                  >
                    <option value="">Any Time</option>
                    <option value="day">Past 24 Hours</option>
                    <option value="week">Past Week</option>
                    <option value="month">Past Month</option>
                    <option value="year">Past Year</option>
                  </select>
                </div>

                {/* Source Scraping Limit */}
                <div>
                  <label className="block font-medium text-slate-300 mb-1">
                    Max Sources to Scrape ({sourceLimit})
                  </label>
                  <input
                    type="range"
                    min="1"
                    max="12"
                    value={sourceLimit}
                    onChange={(e) => setSourceLimit(Number(e.target.value))}
                    className="w-full accent-blue-500 cursor-pointer"
                  />
                  <div className="flex justify-between text-[10px] text-slate-500 mt-0.5 font-mono">
                    <span>1</span>
                    <span>8 (Default)</span>
                    <span>12 (Max)</span>
                  </div>
                </div>

                {/* Scraping Engine Mode */}
                <div>
                  <label className="block font-medium text-slate-300 mb-1">Scraping Engine</label>
                  <select
                    value={mode}
                    onChange={(e: any) => setMode(e.target.value)}
                    className="w-full rounded-lg border border-[#263449] bg-[#111B2E] px-3 py-1.5 text-slate-200 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500/30"
                  >
                    <option value="auto">Auto (Static first, upgrade if SPA)</option>
                    <option value="static">Static HTTP Only</option>
                    <option value="playwright">Headless Chromium Only</option>
                  </select>
                </div>

                {/* SafeSearch */}
                <div>
                  <label className="block font-medium text-slate-300 mb-1">SafeSearch Level</label>
                  <select
                    value={safesearch}
                    onChange={(e) => setSafesearch(Number(e.target.value))}
                    className="w-full rounded-lg border border-[#263449] bg-[#111B2E] px-3 py-1.5 text-slate-200 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500/30"
                  >
                    <option value="1">Moderate (Default)</option>
                    <option value="2">Strict</option>
                    <option value="0">Off</option>
                  </select>
                </div>

                {/* Language */}
                <div>
                  <label className="block font-medium text-slate-300 mb-1">Language</label>
                  <select
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    className="w-full rounded-lg border border-[#263449] bg-[#111B2E] px-3 py-1.5 text-slate-200 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500/30"
                  >
                    <option value="all">All Languages (Auto)</option>
                    <option value="en">English (en)</option>
                    <option value="de">German (de)</option>
                    <option value="fr">French (fr)</option>
                    <option value="es">Spanish (es)</option>
                    <option value="hi">Hindi (hi)</option>
                    <option value="bn">Bengali (bn)</option>
                  </select>
                </div>
              </div>
            </div>
          )}
        </form>
      </div>
    </div>
  );
}
