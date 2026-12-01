'use client';

import React from 'react';
import { JobSummary } from '@/types/scraping';
import { Clock, Trash2, ArrowRight } from 'lucide-react';

interface RecentJobsProps {
  jobs: JobSummary[];
  onSelectJob: (jobId: string) => void;
  onDeleteJob: (jobId: string) => void;
}

export default function RecentJobs({ jobs, onSelectJob, onDeleteJob }: RecentJobsProps) {
  if (!jobs || jobs.length === 0) return null;

  return (
    <div className="mx-auto max-w-4xl py-6 px-4">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
          <Clock className="h-3.5 w-3.5 text-blue-400" />
          <span>Recent Scraping History</span>
        </h3>
      </div>

      <div className="rounded-xl border border-[#263449] bg-[#111B2E] overflow-hidden shadow-sm">
        <div className="divide-y divide-[#263449]">
          {jobs.map((job) => (
            <div
              key={job.id}
              className="flex items-center justify-between p-3.5 hover:bg-[#18243A]/50 transition text-xs"
            >
              <div
                onClick={() => job.status === 'completed' && onSelectJob(job.id)}
                className={`flex items-center gap-3 truncate max-w-lg ${job.status === 'completed' ? 'cursor-pointer group' : ''}`}
              >
                <span
                  className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase border ${
                    job.status === 'completed'
                      ? 'bg-teal-500/10 text-teal-400 border-teal-500/20'
                      : job.status === 'failed'
                      ? 'bg-rose-500/10 text-rose-400 border-rose-500/20'
                      : 'bg-blue-500/10 text-blue-400 border-blue-500/20'
                  }`}
                >
                  {job.status}
                </span>

                <span className="font-mono text-white truncate group-hover:text-blue-400 transition-colors">{job.url}</span>

                <span className="text-[11px] text-slate-500 font-mono hidden sm:inline">
                  {job.mode}
                </span>
              </div>

              <div className="flex items-center gap-2 flex-shrink-0">
                {job.duration_ms && (
                  <span className="text-[11px] font-mono text-slate-400 hidden sm:inline">
                    {(job.duration_ms / 1000).toFixed(2)}s
                  </span>
                )}

                {job.status === 'completed' && (
                  <button
                    onClick={() => onSelectJob(job.id)}
                    className="flex items-center gap-1 rounded-lg bg-[#18243A] px-2.5 py-1 text-slate-300 hover:text-white hover:bg-[#263449] border border-[#263449] transition shadow-sm font-medium"
                  >
                    <span>View</span>
                    <ArrowRight className="h-3 w-3" />
                  </button>
                )}

                <button
                  onClick={() => onDeleteJob(job.id)}
                  className="p-1 text-slate-500 hover:text-rose-400 transition"
                  title="Delete job"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
