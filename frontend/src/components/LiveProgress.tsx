'use client';

import React, { useEffect, useState } from 'react';
import { CheckCircle2, Clock, Loader2, AlertTriangle, RefreshCw } from 'lucide-react';
import { JobEvent } from '@/types/scraping';

interface LiveProgressProps {
  jobId: string;
  onCompleted: () => void;
  onReset: () => void;
}

const STAGES = [
  { key: 'VALIDATING_URL', label: 'Validating URL & Destination' },
  { key: 'CHECKING_ROBOTS', label: 'Checking Robots.txt (RFC 9309)' },
  { key: 'FETCHING_PAGE', label: 'Fetching Webpage Content' },
  { key: 'RENDERING_PAGE', label: 'Rendering JavaScript (Playwright)' },
  { key: 'EXTRACTING_DATA', label: 'Extracting Content & Datasets' },
  { key: 'NORMALIZING_RESULTS', label: 'Normalizing Data Schema' },
];

export default function LiveProgress({ jobId, onCompleted, onReset }: LiveProgressProps) {
  const [currentStage, setCurrentStage] = useState<string>('VALIDATING_URL');
  const [messages, setMessages] = useState<string[]>(['Initiating scraping pipeline...']);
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
    const eventSource = new EventSource(`${apiBase}/api/v1/jobs/${jobId}/events`);

    const handleProgress = (event: any) => {
      try {
        const data: JobEvent = JSON.parse(event.data);
        if (data.stage) setCurrentStage(data.stage);
        if (data.message) setMessages((prev) => [...prev, data.message]);

        if (data.is_terminal) {
          eventSource.close();
          if (data.stage === 'FAILED' || data.status === 'failed') {
            setIsFailed(true);
            setErrorMessage(data.error_message || data.message || 'Scraping job failed.');
          } else {
            setIsDone(true);
            onCompleted();
          }
        }
      } catch {
        // Ping or non-json message
      }
    };

    eventSource.onmessage = handleProgress;
    eventSource.addEventListener('progress', handleProgress);

    eventSource.addEventListener('completed', (e: any) => {
      try {
        const data = JSON.parse(e.data);
        setCurrentStage('READY');
        setIsDone(true);
        eventSource.close();
        onCompleted();
      } catch {
        setIsDone(true);
        eventSource.close();
        onCompleted();
      }
    });

    eventSource.addEventListener('failed', (e: any) => {
      try {
        const data = JSON.parse(e.data);
        setIsFailed(true);
        setErrorMessage(data.error_message || data.message || 'Scraping job failed.');
      } catch {
        setIsFailed(true);
        setErrorMessage('Scraping job failed.');
      }
      eventSource.close();
    });

    eventSource.onerror = () => {
      // EventSource may reconnect or close
    };

    return () => {
      eventSource.close();
    };
  }, [jobId, onCompleted]);

  const getStageIndex = (stageKey: string) => {
    return STAGES.findIndex((s) => s.key === stageKey);
  };

  const activeIndex = getStageIndex(currentStage);

  return (
    <div className="mx-auto max-w-3xl my-8 rounded-xl border border-[#263449] bg-[#111B2E] p-6 shadow-2xl">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-[#263449] pb-4 mb-6">
        <div>
          <h3 className="text-lg font-bold text-white flex items-center gap-2">
            {!isFailed && !isDone && <Loader2 className="h-5 w-5 animate-spin text-blue-400" />}
            {isDone && <CheckCircle2 className="h-5 w-5 text-teal-400" />}
            {isFailed && <AlertTriangle className="h-5 w-5 text-rose-400" />}
            <span>
              {isFailed ? 'Scraping Halted' : isDone ? 'Extraction Complete' : 'Scraping in Progress...'}
            </span>
          </h3>
          <p className="text-xs font-mono text-slate-400 mt-0.5">Job ID: {jobId}</p>
        </div>

        <div className="flex items-center gap-1.5 text-xs font-mono text-slate-300 bg-[#18243A] px-3 py-1.5 rounded-lg border border-[#263449] shadow-sm">
          <Clock className="h-3.5 w-3.5 text-slate-400" />
          <span>{elapsedSeconds}s elapsed</span>
        </div>
      </div>

      {/* Stepper Stages */}
      <div className="space-y-2.5 mb-6">
        {STAGES.map((stage, idx) => {
          const isCompleted = activeIndex > idx || isDone;
          const isCurrent = activeIndex === idx && !isDone && !isFailed;
          const isPending = activeIndex < idx && !isDone;

          return (
            <div
              key={stage.key}
              className={`flex items-center justify-between rounded-lg px-4 py-2.5 text-xs transition border ${
                isCurrent
                  ? 'border-blue-500/50 bg-blue-500/10 text-blue-900 dark:text-blue-100 font-medium shadow-[0_0_12px_rgba(59,130,246,0.12)]'
                  : isCompleted
                  ? 'border-teal-500/25 bg-teal-500/5 text-teal-800 dark:text-teal-300 font-medium'
                  : 'border-[#263449]/60 bg-[#0B1220]/40 text-slate-500'
              }`}
            >
              <div className="flex items-center gap-3">
                {isCompleted ? (
                  <CheckCircle2 className="h-4 w-4 text-teal-400 flex-shrink-0" />
                ) : isCurrent ? (
                  <Loader2 className="h-4 w-4 animate-spin text-blue-400 flex-shrink-0" />
                ) : (
                  <div className="h-4 w-4 rounded-full border border-slate-600 flex items-center justify-center text-[10px] text-slate-500 font-mono">
                    {idx + 1}
                  </div>
                )}
                <span>{stage.label}</span>
              </div>

              <span className="text-[11px] font-mono">
                {isCompleted ? 'Done' : isCurrent ? 'Running...' : 'Pending'}
              </span>
            </div>
          );
        })}
      </div>

      {/* Failure Box */}
      {isFailed && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 mb-4 shadow-sm">
          <div className="flex items-start gap-3">
            <AlertTriangle className="h-5 w-5 text-rose-400 flex-shrink-0 mt-0.5" />
            <div className="flex-1">
              <h4 className="text-sm font-semibold text-rose-300">Scraping Error</h4>
              <p className="text-xs text-rose-200/90 mt-1">{errorMessage}</p>
            </div>
          </div>
          <button
            onClick={onReset}
            className="mt-4 flex items-center gap-1.5 rounded-lg bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-500 transition shadow-sm"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Try Another URL</span>
          </button>
        </div>
      )}

      {/* Terminal Output Log */}
      <div className="rounded-xl bg-[#0B1220] border border-[#263449] p-3.5 text-[11px] font-mono text-slate-400 max-h-36 overflow-y-auto">
        <div className="text-[10px] uppercase tracking-wider text-slate-500 mb-2 font-semibold">Live Pipeline Stream</div>
        {messages.map((m, i) => (
          <div key={i} className="leading-relaxed">
            <span className="text-blue-400 mr-1.5">&gt;</span>
            <span className="text-slate-300">{m}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
