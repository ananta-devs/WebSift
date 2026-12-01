import { ScrapingResult } from './scraping';

export interface SearchCandidate {
  id?: number;
  title: string;
  url: string;
  normalized_url: string;
  domain: string;
  snippet?: string | null;
  provider: string;
  source_engine?: string | null;
  original_rank: number;
  language?: string | null;
  published_at?: string | null;
  is_selected: boolean;
}

export interface ResearchSource {
  id?: number;
  source_identifier: string; // "S1", "S2"
  title: string;
  original_url: string;
  final_url?: string | null;
  canonical_url?: string | null;
  domain: string;
  author?: string | null;
  published_at?: string | null;
  retrieved_at?: string | null;
  search_provider: string;
  original_rank: number;
  search_snippet?: string | null;
  scraping_status: 'scraped' | 'partial' | 'discovered_only' | 'robots_disallowed' | 'failed' | 'unsupported';
  extraction_method?: 'static' | 'playwright' | null;
  robots_decision?: string | null;
  http_status?: number | null;
  extraction_error?: string | null;
  extracted_data?: ScrapingResult | null;
}

export interface FindingItem {
  text: string;
  citation_identifier: string; // "S1"
  citations: string[]; // ["S1"]
  source_title: string;
  source_url: string;
  relevance_score: number;
  section_heading?: string | null;
}

export interface ReferenceItem {
  citation_identifier: string; // "S1"
  title: string;
  url: string;
  domain: string;
  published_at?: string | null;
  scraping_status: string;
  provider_rank: number;
}

export interface ResearchOverview {
  query: string;
  normalized_query: string;
  provider: string;
  category: string;
  language: string;
  time_range?: string | null;
  candidates_found: number;
  unique_candidates: number;
  sources_selected: number;
  sources_scraped: number;
  sources_restricted: number;
  sources_failed: number;
  evidence_count: number;
  created_at: string;
  completed_at?: string | null;
  duration_ms?: number | null;
}

export interface ResearchResult {
  job_id: string;
  query: string;
  overview: ResearchOverview;
  findings: FindingItem[];
  sources: ResearchSource[];
  candidates: SearchCandidate[];
  references: ReferenceItem[];
}

export interface ResearchJobSummary {
  id: string;
  query: string;
  normalized_query: string;
  provider: string;
  status: string;
  category: string;
  language: string;
  time_range?: string | null;
  requested_source_limit: number;
  mode: string;
  candidates_found: number;
  sources_selected: number;
  sources_scraped: number;
  sources_failed: number;
  duration_ms?: number | null;
  error_code?: string | null;
  error_message?: string | null;
  created_at: string;
  started_at?: string | null;
  completed_at?: string | null;
  expires_at: string;
}

export interface ResearchJobEvent {
  job_id: string;
  stage: string;
  message: string;
  timestamp: string;
  is_terminal?: boolean;
  status?: string;
  error_code?: string;
  error_message?: string;
  candidate_count?: number;
  sources_selected?: number;
  source_id?: string;
  url?: string;
}
