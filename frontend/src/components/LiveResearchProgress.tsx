'use client';

import React, { useEffect, useState } from 'react';
import { CheckCircle2, Clock, Loader2, AlertTriangle, RefreshCw, Globe } from 'lucide-react';
import { ResearchJobEvent } from '@/types/research';

interface LiveResearchProgressProps {
  jobId: string;
  onCompleted: () => void;
  onReset: () => void;
}

const RESEARCH_STAGES = [
  { key: 'VALIDATING_QUERY', label: 'Validating Query & Filters' },
  { key: 'CONTACTING_PROVIDER', label: 'Contacting Search Provider' },
  { key: 'DISCOVERING_RESULTS', label: 'Discovering Candidate Webpages' },
  { key: 'DEDUPLICATING_URLS', label: 'Deduplicating & Selecting Sources' },
  { key: 'SCRAPING_SOURCES', label: 'Scraping Discovered Sources' },
  { key: 'EXTRACTING_EVIDENCE', label: 'Extracting Evidence & Citations' },
];

export default function LiveResearchProgress({
  jobId,
  onCompleted,
  onReset,
}: LiveResearchProgressProps) {
  const [currentStage, setCurrentStage] = useState<string>('VALIDATING_QUERY');
  const [messages, setMessages] = useState<string[]>(['Initiating research orchestrator...']);
  const [candidatesFound, setCandidatesFound] = useState<number>(0);
  const [sourcesSelected, setSourcesSelected] = useState<number>(0);
  const [sourcesScraped, setSourcesScraped] = useState<number>(0);
  const [sourcesFailed, setSourcesFailed] = useState<number>(0);
  const [currentSource, setCurrentSource] = useState<string | null>(null);
  const [elapsedSeconds, setElapsedSeconds] = useState<number>(0);
  const [isFailed, setIsFailed] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string>('');
  const [isDone, setIsDone] = useState<boolean>(false);

  // Timer
  useEffect(() => {
    if (isDone || isFailed) return;
    const interval = setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
    return () => clearInterval(interval);
  }, [isDone, isFailed]);

  // Connect to SSE stream
  useEffect(() => {
    const apiBase = process.env.NEXT_PUBLIC_API_URL !== undefined ? process.env.NEXT_PUBLIC_API_URL : '';
    const eventSource = new EventSource(`${apiBase}/api/v1/research/jobs/${jobId}/events`);

    const handleEvent = (event: any) => {
      try {
        const data: ResearchJobEvent = JSON.parse(event.data);
        if (data.stage) setCurrentStage(data.stage);
        if (data.message) setMessages((prev) => [...prev, data.message]);

        if (data.candidate_count !== undefined) setCandidatesFound(data.candidate_count);
        if (data.sources_selected !== undefined) setSourcesSelected(data.sources_selected);
        if (data.source_id || data.url) {
          setCurrentSource(data.url || data.source_id || null);
        }

        if (data.stage === 'SOURCE_SCRAPED') {
          setSourcesScraped((prev) => prev + 1);
        } else if (data.stage === 'SOURCE_FAILED' || data.stage === 'SOURCE_RESTRICTED') {
          setSourcesFailed((prev) => prev + 1);
        }

        if (data.is_terminal) {
          eventSource.close();
          if (data.stage === 'FAILED' || data.status === 'failed') {
            setIsFailed(true);
            setErrorMessage(data.error_message || data.message || 'Topic research failed.');
          } else {
            setIsDone(true);
            onCompleted();
          }
        }
      } catch {
        // Safe json parse guard
      }
    };

    eventSource.onmessage = handleEvent;
    eventSource.addEventListener('progress', handleEvent);
    eventSource.addEventListener('completed', handleEvent);
    eventSource.addEventListener('completed_with_warnings', handleEvent);
    eventSource.addEventListener('failed', handleEvent);

    eventSource.onerror = () => {
      // Browser will auto-reconnect or close
    };

    return () => {
      eventSource.close();
    };
  }, [jobId, onCompleted]);

  const getStageStatus = (stageKey: string) => {
    const currentIndex = RESEARCH_STAGES.findIndex((s) => s.key === currentStage);
    const targetIndex = RESEARCH_STAGES.findIndex((s) => s.key === stageKey);

    if (isFailed) {
      if (currentIndex === targetIndex) return 'failed';
      return currentIndex > targetIndex ? 'completed' : 'pending';
    }
    if (isDone) return 'completed';
    if (currentIndex === targetIndex) return 'running';
    if (currentIndex > targetIndex) return 'completed';
    return 'pending';
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-6 shadow-2xl">
        {/* Header */}
        <div className="flex flex-wrap items-center justify-between border-b border-[#263449] pb-4 gap-2">
          <div>
            <h2 className="text-lg font-bold text-white flex items-center gap-2">
              {isDone ? (
                <CheckCircle2 className="h-5 w-5 text-teal-400" />
              ) : isFailed ? (
                <AlertTriangle className="h-5 w-5 text-rose-400" />
              ) : (
                <Loader2 className="h-5 w-5 animate-spin text-blue-400" />
              )}
              {isDone
                ? 'Topic Research Completed'
                : isFailed
                ? 'Research Failed'
                : 'Researching Web Sources...'}
            </h2>
            <p className="text-xs font-mono text-slate-400 mt-0.5">Job ID: {jobId}</p>
          </div>

          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1.5 text-xs text-slate-300 bg-[#18243A] px-3 py-1.5 rounded-lg border border-[#263449] shadow-sm font-mono">
              <Clock className="h-3.5 w-3.5 text-slate-400" />
              <span>{elapsedSeconds}s elapsed</span>
            </div>

            {(isDone || isFailed) && (
              <button
                onClick={onReset}
                className="flex items-center gap-1.5 rounded-lg bg-[#18243A] px-3 py-1.5 text-xs font-semibold text-slate-300 hover:bg-[#263449] hover:text-white border border-[#263449] transition shadow-sm"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                <span>New Research</span>
              </button>
            )}
          </div>
        </div>

        {/* Real-Time Processing Metrics */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 my-6">
          <div className="rounded-xl border border-[#263449] bg-[#18243A] p-3 text-center shadow-sm">
            <div className="text-xl font-bold text-blue-400">{candidatesFound}</div>
            <div className="text-[11px] uppercase tracking-wider text-slate-400 mt-0.5">Candidates Found</div>
          </div>
          <div className="rounded-xl border border-[#263449] bg-[#18243A] p-3 text-center shadow-sm">
            <div className="text-xl font-bold text-teal-400">{sourcesSelected}</div>
            <div className="text-[11px] uppercase tracking-wider text-slate-400 mt-0.5">Sources Selected</div>
          </div>
          <div className="rounded-xl border border-[#263449] bg-[#18243A] p-3 text-center shadow-sm">
            <div className="text-xl font-bold text-emerald-400">{sourcesScraped}</div>
            <div className="text-[11px] uppercase tracking-wider text-slate-400 mt-0.5">Scraped Successfully</div>
          </div>
          <div className="rounded-xl border border-[#263449] bg-[#18243A] p-3 text-center shadow-sm">
            <div className="text-xl font-bold text-amber-400">{sourcesFailed}</div>
            <div className="text-[11px] uppercase tracking-wider text-slate-400 mt-0.5">Restricted / Failed</div>
          </div>
        </div>

        {/* Current Target Source if in scraping stage */}
        {currentSource && !isDone && !isFailed && (
          <div className="mb-6 rounded-lg border border-blue-500/20 bg-blue-500/5 px-4 py-2 text-xs text-blue-300 flex items-center gap-2">
            <Globe className="h-4 w-4 shrink-0 text-blue-400" />
            <span className="truncate">Currently Processing: {currentSource}</span>
          </div>
        )}

        {/* Stepper Grid */}
        <div className="space-y-2.5 mb-6">
          {RESEARCH_STAGES.map((s, idx) => {
            const status = getStageStatus(s.key);
            return (
              <div
                key={s.key}
                className={`flex items-center justify-between rounded-xl border px-4 py-3 text-xs transition ${
                  status === 'running'
                    ? 'border-blue-500/60 bg-blue-500/10 text-blue-900 dark:text-blue-100 font-medium shadow-[0_0_12px_rgba(59,130,246,0.12)]'
                    : status === 'completed'
                    ? 'border-teal-500/30 bg-teal-500/5 text-teal-900 dark:text-slate-300'
                    : status === 'failed'
                    ? 'border-rose-500/50 bg-rose-500/10 text-rose-900 dark:text-rose-300'
                    : 'border-[#263449]/60 bg-[#0B1220]/40 text-slate-500'
                }`}
              >
                <div className="flex items-center gap-3">
                  <span className="flex h-6 w-6 items-center justify-center rounded-full text-[11px] font-bold border border-current font-mono">
                    {idx + 1}
                  </span>
                  <span className="font-medium text-sm">{s.label}</span>
                </div>

                <div>
                  {status === 'running' && (
                    <div className="flex items-center gap-1.5 text-blue-400 font-semibold">
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span>In Progress</span>
                    </div>
                  )}
                  {status === 'completed' && (
                    <div className="flex items-center gap-1.5 text-teal-400 font-medium">
                      <CheckCircle2 className="h-4 w-4" />
                      <span>Done</span>
                    </div>
                  )}
                  {status === 'failed' && (
                    <div className="flex items-center gap-1.5 text-rose-400 font-medium">
                      <AlertTriangle className="h-4 w-4" />
                      <span>Failed</span>
                    </div>
                  )}
                  {status === 'pending' && <span className="font-mono text-slate-500">Waiting</span>}
                </div>
              </div>
            );
          })}
        </div>

        {/* Failure Message */}
        {isFailed && (
          <div className="mb-4 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-300 shadow-sm">
            <strong>Error:</strong> {errorMessage}
          </div>
        )}

        {/* Activity Log Terminal */}
        <div className="rounded-xl border border-[#263449] bg-[#0B1220] p-4 text-left font-mono text-[11px] text-slate-400">
          <div className="text-slate-500 mb-2 uppercase tracking-wider text-[10px] font-semibold">Orchestrator Execution Logs</div>
          <div className="max-h-40 overflow-y-auto space-y-1">
            {messages.map((msg, i) => (
              <div key={i} className="flex gap-2">
                <span className="text-blue-400 select-none mr-1">&gt;</span>
                <span className="text-slate-300">{msg}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
