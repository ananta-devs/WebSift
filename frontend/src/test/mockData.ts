import { ScrapingResult, JobSummary } from '@/types/scraping';

export const mockScrapingResult: ScrapingResult = {
  job_id: 'test-job-uuid-1234',
  page_info: {
    requested_url: 'https://example.com/blog/article',
    final_url: 'https://example.com/blog/article',
    domain: 'example.com',
    title: 'Sample Article Title for WebSift Testing',
    meta_description: 'A comprehensive guide on modern web scraping best practices.',
    canonical_url: 'https://example.com/blog/article',
    language: 'en',
    http_status: 200,
    content_type: 'text/html',
    fetch_timestamp: '2026-11-22T12:00:00Z',
    duration_seconds: 1.25,
    extraction_method: 'static',
    robots_decision: 'allowed',
    warnings: [],
  },
  text: {
    main_text: 'First paragraph with meaningful content.\n\nSecond paragraph with statistical details.\n\nThird paragraph containing the conclusion.',
    paragraphs: [
      'First paragraph with meaningful content.',
      'Second paragraph with statistical details.',
      'Third paragraph containing the conclusion.',
    ],
    list_items: ['Item alpha', 'Item beta'],
    article_content: 'Dedicated article content for testing.',
    word_count: 18,
    character_count: 140,
  },
  headings: [
    { index: 1, level: 1, text: 'Main Page Heading' },
    { index: 2, level: 2, text: 'Section Heading Two' },
    { index: 3, level: 3, text: 'Sub-topic Heading Three' },
  ],
  links: [
    {
      index: 1,
      href: '/docs/start',
      resolved_url: 'https://example.com/docs/start',
      text: 'Getting Started Guide',
      is_internal: true,
      link_type: 'internal',
      rel: ['nofollow'],
      target: '_blank',
    },
    {
      index: 2,
      href: 'https://external-api.org/v1',
      resolved_url: 'https://external-api.org/v1',
      text: 'External Reference API',
      is_internal: false,
      link_type: 'external',
      rel: ['noopener'],
      target: '_blank',
    },
  ],
  images: [
    {
      index: 1,
      src: '/images/hero.webp',
      resolved_url: 'https://example.com/images/hero.webp',
      alt: 'Hero visual representation',
      title: 'Hero banner',
      width: 1200,
      height: 630,
      loading: 'eager',
      srcset: ['https://example.com/images/hero-600.webp', 'https://example.com/images/hero-1200.webp'],
    },
  ],
  tables: [
    {
      index: 1,
      caption: 'Monthly Performance Metrics',
      headers: ['Month', 'Requests', 'Uptime'],
      rows: [
        ['January', '10,000', '99.9%'],
        ['February', '15,000', '100%'],
      ],
      row_count: 2,
      col_count: 3,
    },
  ],
  metadata: {
    standard: {
      author: 'WebSift Team',
      viewport: 'width=device-width, initial-scale=1',
    },
    open_graph: {
      'og:title': 'Sample Article Title for WebSift Testing',
      'og:type': 'article',
    },
    twitter_card: {
      'twitter:card': 'summary_large_image',
    },
    robots: 'index, follow',
    canonical: 'https://example.com/blog/article',
  },
  structured_data: [
    {
      '@context': 'https://schema.org',
      '@type': 'Article',
      headline: 'Sample Article Title for WebSift Testing',
      author: { '@type': 'Person', name: 'WebSift Engineer' },
    },
  ],
  sanitized_html: '<main><h1>Main Page Heading</h1><p>Cleaned HTML reader view.</p></main>',
  stats: {
    text_length: 140,
    word_count: 18,
    heading_count: 3,
    link_count: 2,
    internal_link_count: 1,
    external_link_count: 1,
    image_count: 1,
    table_count: 1,
    structured_data_count: 1,
  },
};

export const mockRecentJobs: JobSummary[] = [
  {
    id: 'job-1111',
    url: 'https://example.com/first',
    mode: 'auto',
    status: 'completed',
    http_status: 200,
    duration_ms: 850,
    created_at: '2026-11-22T10:00:00Z',
  },
  {
    id: 'job-2222',
    url: 'https://example.com/second',
    mode: 'playwright',
    status: 'running',
    created_at: '2026-11-22T10:05:00Z',
  },
  {
    id: 'job-3333',
    url: 'https://example.com/third-failed',
    mode: 'static',
    status: 'failed',
    error_code: 'ROBOTS_DISALLOWED',
    error_message: 'Blocked by robots.txt',
    created_at: '2026-11-22T10:10:00Z',
  },
];
