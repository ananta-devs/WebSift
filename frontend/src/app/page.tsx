'use client';

import React, { useEffect, useState, useCallback } from 'react';
import { Globe, Sparkles } from 'lucide-react';
import ScraperHero from '@/components/ScraperHero';
import LiveProgress from '@/components/LiveProgress';
import ResultsDashboard from '@/components/ResultsDashboard';
import RecentJobs from '@/components/RecentJobs';
import ResearchHero from '@/components/ResearchHero';
import LiveResearchProgress from '@/components/LiveResearchProgress';
import ResearchDashboard from '@/components/ResearchDashboard';
import {
  createJob,
  getJobResult,
  listRecentJobs,
  deleteJob,
  getJobStatus,
  createResearchJob,
  getResearchResult,
  listRecentResearchJobs,
  deleteResearchJob,
  getResearchJobStatus,
  CreateResearchJobOptions,
} from '@/lib/api';
import { ScrapingResult, JobSummary } from '@/types/scraping';
import { ResearchResult, ResearchJobSummary } from '@/types/research';

export default function HomePage() {
  const [workflow, setWorkflow] = useState<'scrape' | 'research'>('scrape');

  // URL Scraping (Workflow A) State
  const [currentJobId, setCurrentJobId] = useState<string | null>(null);
  const [jobStatus, setJobStatus] = useState<'idle' | 'running' | 'completed' | 'failed'>('idle');
  const [result, setResult] = useState<ScrapingResult | null>(null);
  const [recentJobs, setRecentJobs] = useState<JobSummary[]>([]);

  // Topic Research (Workflow B) State
  const [currentResearchJobId, setCurrentResearchJobId] = useState<string | null>(null);
  const [researchStatus, setResearchStatus] = useState<'idle' | 'running' | 'completed' | 'failed'>('idle');
  const [researchResult, setResearchResult] = useState<ResearchResult | null>(null);
  const [recentResearchJobs, setRecentResearchJobs] = useState<ResearchJobSummary[]>([]);

  const [globalError, setGlobalError] = useState<string | null>(null);

  // Load recent jobs
  const refreshRecentJobs = useCallback(async () => {
    try {
      const jobs = await listRecentJobs(10);
      setRecentJobs(jobs);
    } catch {
      // Offline guard
    }
  }, []);

  const refreshRecentResearchJobs = useCallback(async () => {
    try {
      const jobs = await listRecentResearchJobs(10);
      setRecentResearchJobs(jobs);
    } catch {
      // Offline guard
    }
  }, []);

  useEffect(() => {
    refreshRecentJobs();
    refreshRecentResearchJobs();
  }, [refreshRecentJobs, refreshRecentResearchJobs]);

  // =========================================================================
  // Workflow A: URL Scraping Handlers
  // =========================================================================
  const handleStartScrape = async (url: string, mode: 'auto' | 'static' | 'playwright') => {
    setGlobalError(null);
    setJobStatus('running');
    setResult(null);

    try {
      const newJob = await createJob(url, mode);
      setCurrentJobId(newJob.id);
      refreshRecentJobs();
    } catch (err: any) {
      setJobStatus('idle');
      setGlobalError(err.message || 'Failed to submit scraping job.');
    }
  };

  const handleJobCompleted = async () => {
    if (!currentJobId) return;
    try {
      const data = await getJobResult(currentJobId);
      setResult(data);
      setJobStatus('completed');
      refreshRecentJobs();
    } catch (err: any) {
      setJobStatus('failed');
      setGlobalError(err.message || 'Failed to fetch scraping results.');
    }
  };

  const handleSelectJob = async (jobId: string) => {
    setGlobalError(null);
    setCurrentJobId(jobId);

    try {
      const statusRes = await getJobStatus(jobId);
      if (statusRes.status === 'completed') {
        const data = await getJobResult(jobId);
        setResult(data);
        setJobStatus('completed');
      } else if (statusRes.status === 'running' || statusRes.status === 'pending') {
        setJobStatus('running');
      } else if (statusRes.status === 'failed') {
        setJobStatus('failed');
        setGlobalError(statusRes.error_message || 'Scraping job failed.');
      } else {
        setJobStatus('idle');
      }
    } catch (err: any) {
      setJobStatus('idle');
      setGlobalError(err.message || 'Failed to load selected job.');
    }
  };

  const handleDeleteJob = async (jobId: string) => {
    try {
      await deleteJob(jobId);
      if (currentJobId === jobId) {
        setCurrentJobId(null);
        setJobStatus('idle');
        setResult(null);
      }
      refreshRecentJobs();
    } catch (err: any) {
      alert(`Delete failed: ${err.message}`);
    }
  };

  const handleResetScrape = () => {
    setCurrentJobId(null);
    setJobStatus('idle');
    setResult(null);
    setGlobalError(null);
    refreshRecentJobs();
  };

  // =========================================================================
  // Workflow B: Topic Research Handlers
  // =========================================================================
  const handleStartResearch = async (options: CreateResearchJobOptions) => {
    setGlobalError(null);
    setResearchStatus('running');
    setResearchResult(null);

    try {
      const job = await createResearchJob(options);
      setCurrentResearchJobId(job.id);
      refreshRecentResearchJobs();
    } catch (err: any) {
      setResearchStatus('idle');
      setGlobalError(err.message || 'Failed to submit topic research job.');
    }
  };

  const handleResearchCompleted = async () => {
    if (!currentResearchJobId) return;
    try {
      const data = await getResearchResult(currentResearchJobId);
      setResearchResult(data);
      setResearchStatus('completed');
      refreshRecentResearchJobs();
    } catch (err: any) {
      setResearchStatus('failed');
      setGlobalError(err.message || 'Failed to fetch topic research results.');
    }
  };

  const handleSelectResearchJob = async (jobId: string) => {
    setGlobalError(null);
    setCurrentResearchJobId(jobId);

    try {
      const statusRes = await getResearchJobStatus(jobId);
      if (statusRes.status === 'completed' || statusRes.status === 'completed_with_warnings') {
        const data = await getResearchResult(jobId);
        setResearchResult(data);
        setResearchStatus('completed');
      } else if (statusRes.status === 'failed') {
        setResearchStatus('failed');
        setGlobalError(statusRes.error_message || 'Topic research job failed.');
      } else {
        setResearchStatus('running');
      }
    } catch (err: any) {
      setResearchStatus('idle');
      setGlobalError(err.message || 'Failed to load research job.');
    }
  };

  const handleDeleteResearchJob = async (jobId: string) => {
    try {
      await deleteResearchJob(jobId);
      if (currentResearchJobId === jobId) {
        setCurrentResearchJobId(null);
        setResearchStatus('idle');
        setResearchResult(null);
      }
      refreshRecentResearchJobs();
    } catch (err: any) {
      alert(`Delete failed: ${err.message}`);
    }
  };

  const handleResetResearch = () => {
    setCurrentResearchJobId(null);
    setResearchStatus('idle');
    setResearchResult(null);
    setGlobalError(null);
    refreshRecentResearchJobs();
  };

  return (
    <div className="min-h-full pb-16">
      {/* Workflow Switcher (Only visible when idle) */}
      {(jobStatus === 'idle' && researchStatus === 'idle') && (
        <div className="mx-auto max-w-xs pt-6 px-4">
          <div className="flex items-center justify-center rounded-xl border border-[#263449] bg-[#111B2E] p-1.5 shadow-sm">
            <button
              onClick={() => setWorkflow('scrape')}
              className={`flex-1 flex items-center justify-center gap-1.5 rounded-lg py-2 text-xs font-semibold transition ${
                workflow === 'scrape'
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-[#18243A]/50'
              }`}
            >
              <Globe className="h-3.5 w-3.5" />
              <span>Scrape URL</span>
            </button>

            <button
              onClick={() => setWorkflow('research')}
              className={`flex-1 flex items-center justify-center gap-1.5 rounded-lg py-2 text-xs font-semibold transition ${
                workflow === 'research'
                  ? 'bg-blue-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-[#18243A]/50'
              }`}
            >
              <Sparkles className="h-3.5 w-3.5" />
              <span>Research Topic</span>
            </button>
          </div>
        </div>
      )}

      {/* Global Error Banner */}
      {globalError && (
        <div className="mx-auto max-w-4xl mt-4 px-4">
          <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-300 flex items-center justify-between shadow-sm">
            <span>{globalError}</span>
            <button
              onClick={() => setGlobalError(null)}
              className="text-rose-400 hover:text-white font-bold ml-4"
            >
              ✕
            </button>
          </div>
        </div>
      )}

      {/* =================================================================== */}
      {/* WORKFLOW A: URL SCRAPING                                            */}
      {/* =================================================================== */}
      {workflow === 'scrape' && (
        <>
          {jobStatus === 'idle' && (
            <>
              <ScraperHero onStartScrape={handleStartScrape} isLoading={false} />
              <RecentJobs
                jobs={recentJobs}
                onSelectJob={handleSelectJob}
                onDeleteJob={handleDeleteJob}
              />
            </>
          )}

          {jobStatus === 'running' && currentJobId && (
            <LiveProgress
              jobId={currentJobId}
              onCompleted={handleJobCompleted}
              onReset={handleResetScrape}
            />
          )}

          {jobStatus === 'completed' && result && (
            <ResultsDashboard
              result={result}
              onNewJob={handleResetScrape}
              onDeleteJob={handleDeleteJob}
            />
          )}

          {jobStatus === 'failed' && (
            <div className="mx-auto max-w-xl my-12 text-center space-y-4">
              <p className="text-slate-400 text-sm">The URL scraping job could not be completed.</p>
              <button
                onClick={handleResetScrape}
                className="rounded-lg bg-blue-600 px-5 py-2.5 text-xs font-semibold text-white hover:bg-blue-500 shadow-sm transition"
              >
                Start New Scraping Job
              </button>
            </div>
          )}
        </>
      )}

      {/* =================================================================== */}
      {/* WORKFLOW B: TOPIC RESEARCH                                          */}
      {/* =================================================================== */}
      {workflow === 'research' && (
        <>
          {researchStatus === 'idle' && (
            <>
              <ResearchHero onStartResearch={handleStartResearch} isLoading={false} />

              {/* Recent Research Jobs */}
              {recentResearchJobs.length > 0 && (
                <div className="mx-auto max-w-4xl px-4 mt-8">
                  <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-5 shadow-sm">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-3">
                      Recent Topic Researches
                    </h3>
                    <div className="space-y-2">
                      {recentResearchJobs.map((rj) => (
                        <div
                          key={rj.id}
                          className="flex items-center justify-between p-3 rounded-lg border border-[#263449] bg-[#18243A]/40 hover:bg-[#18243A] hover:border-slate-500/50 transition"
                        >
                          <div
                            onClick={() => handleSelectResearchJob(rj.id)}
                            className="cursor-pointer flex-1 space-y-1"
                          >
                            <div className="text-sm font-semibold text-white flex items-center gap-2">
                              <span>{rj.query}</span>
                              <span className="text-[10px] text-slate-400 font-normal">
                                ({rj.category})
                              </span>
                            </div>
                            <div className="text-xs text-slate-400 flex items-center gap-2">
                              <span
                                className={`rounded px-1.5 py-0.2 text-[10px] font-semibold border ${
                                  rj.status === 'completed' || rj.status === 'completed_with_warnings'
                                    ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
                                    : rj.status === 'failed'
                                    ? 'bg-rose-500/10 text-rose-400 border-rose-500/20'
                                    : 'bg-blue-500/10 text-blue-400 border-blue-500/20'
                                }`}
                              >
                                {rj.status}
                              </span>
                              <span>&bull;</span>
                              <span>{rj.sources_scraped} sources scraped</span>
                              <span>&bull;</span>
                              <span>{new Date(rj.created_at).toLocaleDateString()}</span>
                            </div>
                          </div>

                          <button
                            onClick={() => handleDeleteResearchJob(rj.id)}
                            className="text-xs text-slate-500 hover:text-rose-400 p-2 transition"
                            title="Delete research"
                          >
                            ✕
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </>
          )}

          {researchStatus === 'running' && currentResearchJobId && (
            <LiveResearchProgress
              jobId={currentResearchJobId}
              onCompleted={handleResearchCompleted}
              onReset={handleResetResearch}
            />
          )}

          {researchStatus === 'completed' && researchResult && (
            <ResearchDashboard
              result={researchResult}
              onNewResearch={handleResetResearch}
              onDeleteJob={handleDeleteResearchJob}
            />
          )}

          {researchStatus === 'failed' && (
            <div className="mx-auto max-w-xl my-12 text-center space-y-4">
              <p className="text-slate-400 text-sm">The topic research job could not be completed.</p>
              <button
                onClick={handleResetResearch}
                className="rounded-lg bg-blue-600 px-5 py-2.5 text-xs font-semibold text-white hover:bg-blue-500 shadow-sm transition"
              >
                Start New Research
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
