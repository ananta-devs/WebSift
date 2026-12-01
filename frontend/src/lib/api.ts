import { ScrapingResult, JobSummary } from '@/types/scraping';

const BASE_URL = process.env.NEXT_PUBLIC_API_URL !== undefined ? process.env.NEXT_PUBLIC_API_URL : '';

async function safeFetch(url: string, options?: RequestInit): Promise<Response> {
  try {
    return await fetch(url, options);
  } catch (err: any) {
    if (err instanceof TypeError || err.message?.includes('fetch') || err.message?.includes('Network')) {
      throw new Error('Backend service is currently unavailable. Please verify the service is running.');
    }
    throw err;
  }
}

export async function createJob(url: string, mode: 'auto' | 'static' | 'playwright' = 'auto'): Promise<JobSummary> {
  const resp = await safeFetch(`${BASE_URL}/api/v1/jobs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, mode }),
  });

  if (!resp.ok) {
    const errData = await resp.json().catch(() => ({}));
    throw new Error(errData.detail || `Job creation failed with status ${resp.status}`);
  }

  return resp.json();
}

export async function listRecentJobs(limit: number = 10): Promise<JobSummary[]> {
  const resp = await safeFetch(`${BASE_URL}/api/v1/jobs?limit=${limit}`);
  if (!resp.ok) {
    throw new Error(`Failed to fetch recent jobs: ${resp.status}`);
  }
  return resp.json();
}

export async function getJobStatus(jobId: string): Promise<JobSummary> {
  const resp = await safeFetch(`${BASE_URL}/api/v1/jobs/${jobId}`);
  if (!resp.ok) {
    throw new Error(`Failed to fetch job status: ${resp.status}`);
  }
  return resp.json();
}

export async function getJobResult(jobId: string): Promise<ScrapingResult> {
  const resp = await safeFetch(`${BASE_URL}/api/v1/jobs/${jobId}/result`);
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({}));
    throw new Error(err.detail || `Failed to fetch results: ${resp.status}`);
  }
  return resp.json();
}

export async function deleteJob(jobId: string): Promise<void> {
  const resp = await safeFetch(`${BASE_URL}/api/v1/jobs/${jobId}`, {
    method: 'DELETE',
  });
  if (!resp.ok) {
    throw new Error(`Failed to delete job: ${resp.status}`);
  }
}

export function getDownloadUrl(jobId: string, format: string): string {
  return `${BASE_URL}/api/v1/jobs/${jobId}/download/${format}`;
}

// =============================================================================
// Topic Research API (v1.3.0)
// =============================================================================

import { ResearchJobSummary, ResearchResult, ResearchSource } from '@/types/research';

export interface CreateResearchJobOptions {
  query: string;
  category?: 'general' | 'news' | 'science';
  language?: string;
  time_range?: string | null;
  safesearch?: number;
  source_limit?: number;
  mode?: 'auto' | 'static' | 'playwright';
}

export async function createResearchJob(options: CreateResearchJobOptions): Promise<ResearchJobSummary> {
  const resp = await safeFetch(`${BASE_URL}/api/v1/research/jobs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query: options.query,
      category: options.category || 'general',
      language: options.language || 'all',
      time_range: options.time_range || null,
      safesearch: options.safesearch !== undefined ? options.safesearch : 1,
      source_limit: options.source_limit || 8,
      mode: options.mode || 'auto',
    }),
  });

  if (!resp.ok) {
    const errData = await resp.json().catch(() => ({}));
    throw new Error(errData.detail || `Topic research job creation failed: ${resp.status}`);
  }

  return resp.json();
}

export async function listRecentResearchJobs(limit: number = 10): Promise<ResearchJobSummary[]> {
  const resp = await safeFetch(`${BASE_URL}/api/v1/research/jobs?limit=${limit}`);
  if (!resp.ok) {
    throw new Error(`Failed to fetch recent research jobs: ${resp.status}`);
  }
  return resp.json();
}

export async function getResearchJobStatus(jobId: string): Promise<ResearchJobSummary> {
  const resp = await safeFetch(`${BASE_URL}/api/v1/research/jobs/${jobId}`);
  if (!resp.ok) {
    throw new Error(`Failed to fetch research job status: ${resp.status}`);
  }
  return resp.json();
}

export async function getResearchResult(jobId: string): Promise<ResearchResult> {
  const resp = await safeFetch(`${BASE_URL}/api/v1/research/jobs/${jobId}/result`);
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({}));
    throw new Error(err.detail || `Failed to fetch research results: ${resp.status}`);
  }
  return resp.json();
}

export async function getResearchSourceDetail(jobId: string, sourceId: string): Promise<ResearchSource> {
  const resp = await safeFetch(`${BASE_URL}/api/v1/research/jobs/${jobId}/sources/${sourceId}`);
  if (!resp.ok) {
    throw new Error(`Failed to fetch research source detail: ${resp.status}`);
  }
  return resp.json();
}

export async function deleteResearchJob(jobId: string): Promise<void> {
  const resp = await safeFetch(`${BASE_URL}/api/v1/research/jobs/${jobId}`, {
    method: 'DELETE',
  });
  if (!resp.ok) {
    throw new Error(`Failed to delete research job: ${resp.status}`);
  }
}

export function getResearchDownloadUrl(jobId: string, format: string): string {
  return `${BASE_URL}/api/v1/research/jobs/${jobId}/download/${format}`;
}
