export interface PageInfo {
  requested_url: string;
  final_url: string;
  domain: string;
  title: string;
  meta_description: string | null;
  canonical_url: string | null;
  language: string | null;
  http_status: number;
  content_type: string | null;
  fetch_timestamp: string;
  duration_seconds: number;
  extraction_method: 'static' | 'playwright';
  robots_decision: 'allowed' | 'disallowed' | 'missing' | 'error';
  warnings: string[];
}

export interface TextExtraction {
  main_text: string;
  paragraphs: string[];
  list_items?: string[];
  article_content?: string | null;
  word_count: number;
  character_count: number;
}

export interface HeadingItem {
  index: number;
  level: number;
  text: string;
}

export interface LinkItem {
  index: number;
  href: string;
  resolved_url: string;
  text: string;
  is_internal: boolean;
  link_type?: string;
  rel: string[];
  target: string | null;
}

export interface ImageItem {
  index: number;
  src: string;
  resolved_url: string;
  alt: string;
  title: string;
  width: number | null;
  height: number | null;
  loading: string | null;
  srcset: string[];
}

export interface TableItem {
  index: number;
  caption: string | null;
  headers: string[];
  rows: string[][];
  row_count: number;
  col_count: number;
}

export interface MetadataBundle {
  standard: Record<string, string>;
  open_graph: Record<string, string>;
  twitter_card: Record<string, string>;
  robots: string | null;
  canonical: string | null;
}

export interface ExtractionStats {
  text_length: number;
  word_count: number;
  heading_count: number;
  link_count: number;
  internal_link_count: number;
  external_link_count: number;
  image_count: number;
  table_count: number;
  structured_data_count: number;
}

export interface ScrapingResult {
  job_id: string;
  page_info: PageInfo;
  text: TextExtraction;
  headings: HeadingItem[];
  links: LinkItem[];
  images: ImageItem[];
  tables: TableItem[];
  metadata: MetadataBundle;
  structured_data: Record<string, any>[];
  sanitized_html: string;
  stats: ExtractionStats;
}

export interface JobEvent {
  job_id: string;
  stage: string;
  message: string;
  timestamp: string;
  is_terminal?: boolean;
  status?: string;
  error_code?: string;
  error_message?: string;
  http_status?: number;
  duration_ms?: number;
}

export interface JobSummary {
  id: string;
  url: string;
  mode: 'auto' | 'static' | 'playwright';
  status: 'pending' | 'running' | 'completed' | 'failed';
  http_status?: number | null;
  duration_ms?: number | null;
  error_code?: string | null;
  error_message?: string | null;
  created_at: string;
  started_at?: string | null;
  completed_at?: string | null;
  expires_at?: string;
}
