import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import ResearchHero from '@/components/ResearchHero';
import ResearchDashboard from '@/components/ResearchDashboard';
import { ResearchResult } from '@/types/research';

const mockResearchResult: ResearchResult = {
  job_id: 'test-research-job-1',
  query: 'Renewable Energy Advances',
  overview: {
    query: 'Renewable Energy Advances',
    normalized_query: 'renewable energy advances',
    provider: 'searxng',
    category: 'science',
    language: 'all',
    candidates_found: 15,
    unique_candidates: 12,
    sources_selected: 3,
    sources_scraped: 2,
    sources_restricted: 1,
    sources_failed: 0,
    evidence_count: 2,
    created_at: new Date().toISOString(),
    completed_at: new Date().toISOString(),
    duration_ms: 1500,
  },
  findings: [
    {
      text: 'Next-generation perovskite solar cells have reached 30% operational efficiency under laboratory testing.',
      citation_identifier: 'S1',
      citations: ['S1'],
      source_title: 'Perovskite Photovoltaics Report',
      source_url: 'https://solar-advances.org/perovskite',
      relevance_score: 0.92,
      section_heading: 'Photovoltaic Materials',
    },
    {
      text: 'Offshore floating wind turbines allow power generation in deep sea waters previously inaccessible.',
      citation_identifier: 'S2',
      citations: ['S2'],
      source_title: 'Deepwater Wind Technology',
      source_url: 'https://windenergy.org/deepwater',
      relevance_score: 0.81,
      section_heading: 'Offshore Turbines',
    },
  ],
  sources: [
    {
      id: 1,
      source_identifier: 'S1',
      title: 'Perovskite Photovoltaics Report',
      original_url: 'https://solar-advances.org/perovskite',
      final_url: 'https://solar-advances.org/perovskite',
      domain: 'solar-advances.org',
      search_provider: 'searxng',
      original_rank: 1,
      scraping_status: 'scraped',
      extraction_method: 'static',
      http_status: 200,
      search_snippet: 'Perovskite efficiency reaches milestones.',
      extracted_data: {
        job_id: 'test-1',
        page_info: {
          requested_url: 'https://solar-advances.org/perovskite',
          final_url: 'https://solar-advances.org/perovskite',
          domain: 'solar-advances.org',
          title: 'Perovskite Photovoltaics Report',
          meta_description: null,
          canonical_url: null,
          language: 'en',
          http_status: 200,
          content_type: 'text/html',
          fetch_timestamp: '',
          duration_seconds: 0.5,
          extraction_method: 'static',
          robots_decision: 'allowed',
          warnings: [],
        },
        text: {
          main_text: 'Full extracted text of the solar report.',
          paragraphs: ['Next-generation perovskite solar cells have reached 30% operational efficiency.'],
          word_count: 200,
          character_count: 1200,
        },
        headings: [{ index: 1, level: 1, text: 'Photovoltaic Materials' }],
        links: [],
        images: [],
        tables: [],
        metadata: { standard: {}, open_graph: {}, twitter_card: {}, robots: null, canonical: null },
        structured_data: [],
        sanitized_html: '<p>Sanitized</p>',
        stats: {
          text_length: 1200,
          word_count: 200,
          heading_count: 1,
          link_count: 0,
          internal_link_count: 0,
          external_link_count: 0,
          image_count: 0,
          table_count: 0,
          structured_data_count: 0,
        },
      },
    },
    {
      id: 2,
      source_identifier: 'S2',
      title: 'Deepwater Wind Technology',
      original_url: 'https://windenergy.org/deepwater',
      final_url: 'https://windenergy.org/deepwater',
      domain: 'windenergy.org',
      search_provider: 'searxng',
      original_rank: 2,
      scraping_status: 'scraped',
      extraction_method: 'static',
      http_status: 200,
    },
    {
      id: 3,
      source_identifier: 'S3',
      title: 'Restricted Wind Journal',
      original_url: 'https://restricted-journal.com/wind',
      domain: 'restricted-journal.com',
      search_provider: 'searxng',
      original_rank: 3,
      scraping_status: 'robots_disallowed',
      extraction_error: 'Blocked by robots.txt',
    },
  ],
  candidates: [
    {
      title: 'Perovskite Photovoltaics Report',
      url: 'https://solar-advances.org/perovskite',
      normalized_url: 'https://solar-advances.org/perovskite',
      domain: 'solar-advances.org',
      snippet: 'Perovskite efficiency reaches milestones.',
      provider: 'searxng',
      original_rank: 1,
      is_selected: true,
    },
  ],
  references: [
    {
      citation_identifier: 'S1',
      title: 'Perovskite Photovoltaics Report',
      url: 'https://solar-advances.org/perovskite',
      domain: 'solar-advances.org',
      scraping_status: 'scraped',
      provider_rank: 1,
    },
  ],
};

describe('Topic Research Frontend Components', () => {
  it('renders ResearchHero with headline, placeholder, and suggestions', () => {
    const handleStart = vi.fn();
    render(<ResearchHero onStartResearch={handleStart} isLoading={false} />);

    expect(screen.getByText('Discover information from across the web.')).toBeDefined();
    expect(screen.getByPlaceholderText(/Enter a topic, keyword or research question/i)).toBeDefined();
    expect(screen.getByText('Start Research')).toBeDefined();
    expect(screen.getByText('Artificial Intelligence')).toBeDefined();
    expect(screen.getByText('Green Computing')).toBeDefined();
  });

  it('validates empty topic query on submission', () => {
    const handleStart = vi.fn();
    render(<ResearchHero onStartResearch={handleStart} isLoading={false} />);

    const submitBtn = screen.getByText('Start Research');
    fireEvent.click(submitBtn);

    expect(screen.getByText('Please enter a research topic or question.')).toBeDefined();
    expect(handleStart).not.toHaveBeenCalled();
  });

  it('submits valid topic query with options', () => {
    const handleStart = vi.fn();
    render(<ResearchHero onStartResearch={handleStart} isLoading={false} />);

    const input = screen.getByPlaceholderText(/Enter a topic, keyword or research question/i);
    fireEvent.change(input, { target: { value: 'Cybersecurity Trends 2026' } });

    const submitBtn = screen.getByText('Start Research');
    fireEvent.click(submitBtn);

    expect(handleStart).toHaveBeenCalledWith(
      expect.objectContaining({
        query: 'Cybersecurity Trends 2026',
        category: 'general',
      })
    );
  });

  it('renders ResearchDashboard with findings and citation badges', () => {
    const handleNew = vi.fn();
    render(<ResearchDashboard result={mockResearchResult} onNewResearch={handleNew} />);

    expect(screen.getByText('Renewable Energy Advances')).toBeDefined();
    expect(screen.getByText(/perovskite solar cells have reached 30%/i)).toBeDefined();
    expect(screen.getByText('[S1]')).toBeDefined();
    expect(screen.getByText('[S2]')).toBeDefined();
  });

  it('switches between ResearchDashboard tabs', () => {
    const handleNew = vi.fn();
    render(<ResearchDashboard result={mockResearchResult} onNewResearch={handleNew} />);

    // Click Sources tab
    const sourcesTabBtn = screen.getByText(/Sources & Extracted Data/i);
    fireEvent.click(sourcesTabBtn);

    expect(screen.getByText('solar-advances.org')).toBeDefined();
    expect(screen.getAllByText('Blocked by robots.txt').length).toBeGreaterThan(0);

    // Click Bibliography tab
    const bibTabBtn = screen.getByText(/Bibliography/i);
    fireEvent.click(bibTabBtn);

    expect(screen.getByText('Bibliography & Primary Sources')).toBeDefined();
  });
});
