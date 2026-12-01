import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import ResultsDashboard from '@/components/ResultsDashboard';
import { mockScrapingResult } from './mockData';

describe('ResultsDashboard & Tabs', () => {
  it('renders summary metrics cards accurately', () => {
    const handleNewJob = vi.fn();
    const handleDelete = vi.fn();

    render(
      <ResultsDashboard
        result={mockScrapingResult}
        onNewJob={handleNewJob}
        onDeleteJob={handleDelete}
      />
    );

    // Verify summary metric cards
    expect(screen.getByText('200')).toBeDefined(); // HTTP status
    expect(screen.getAllByText('18').length).toBeGreaterThanOrEqual(1);  // Words count
    expect(screen.getAllByText('3').length).toBeGreaterThanOrEqual(1);   // Headings count
    expect(screen.getAllByText('1.25s').length).toBeGreaterThanOrEqual(1); // Duration
  });

  it('switches between result tabs correctly', () => {
    const handleNewJob = vi.fn();
    const handleDelete = vi.fn();

    render(
      <ResultsDashboard
        result={mockScrapingResult}
        onNewJob={handleNewJob}
        onDeleteJob={handleDelete}
      />
    );

    // Initial Overview tab content
    expect(screen.getByText('Page Identity & Destination')).toBeDefined();

    // Click Text Tab
    const textTabBtn = screen.getByRole('button', { name: /^Text/i });
    fireEvent.click(textTabBtn);
    expect(screen.getByText('First paragraph with meaningful content.')).toBeDefined();

    // Click Headings Tab
    const headingsTabBtn = screen.getByRole('button', { name: /^Headings/i });
    fireEvent.click(headingsTabBtn);
    expect(screen.getByText('Main Page Heading')).toBeDefined();
    expect(screen.getByText('Section Heading Two')).toBeDefined();

    // Click Links Tab
    const linksTabBtn = screen.getByRole('button', { name: /^Links/i });
    fireEvent.click(linksTabBtn);
    expect(screen.getByText('Getting Started Guide')).toBeDefined();
    expect(screen.getByText('External Reference API')).toBeDefined();

    // Click Tables Tab
    const tablesTabBtn = screen.getByRole('button', { name: /^Tables/i });
    fireEvent.click(tablesTabBtn);
    expect(screen.getByText(/Monthly Performance Metrics/i)).toBeDefined();
    expect(screen.getByText('January')).toBeDefined();
  });

  it('filters paragraphs inside TextTab', () => {
    const handleNewJob = vi.fn();
    const handleDelete = vi.fn();

    render(
      <ResultsDashboard
        result={mockScrapingResult}
        onNewJob={handleNewJob}
        onDeleteJob={handleDelete}
      />
    );

    // Navigate to Text Tab
    fireEvent.click(screen.getByRole('button', { name: /^Text/i }));

    const searchInput = screen.getByPlaceholderText(/Filter paragraphs by keyword/i);
    fireEvent.change(searchInput, { target: { value: 'statistical' } });

    expect(screen.getByText('Second paragraph with statistical details.')).toBeDefined();
    expect(screen.queryByText('First paragraph with meaningful content.')).toBeNull();
  });

  it('filters links by internal/external in LinksTab', () => {
    const handleNewJob = vi.fn();
    const handleDelete = vi.fn();

    render(
      <ResultsDashboard
        result={mockScrapingResult}
        onNewJob={handleNewJob}
        onDeleteJob={handleDelete}
      />
    );

    // Navigate to Links Tab
    fireEvent.click(screen.getByRole('button', { name: /^Links/i }));

    // Click Internal filter
    fireEvent.click(screen.getByRole('button', { name: /^Internal/i }));
    expect(screen.getByText('Getting Started Guide')).toBeDefined();
    expect(screen.queryByText('External Reference API')).toBeNull();

    // Click External filter
    fireEvent.click(screen.getByRole('button', { name: /^External/i }));
    expect(screen.getByText('External Reference API')).toBeDefined();
    expect(screen.queryByText('Getting Started Guide')).toBeNull();
  });

  it('opens export format menu and displays download options', () => {
    const handleNewJob = vi.fn();
    const handleDelete = vi.fn();

    render(
      <ResultsDashboard
        result={mockScrapingResult}
        onNewJob={handleNewJob}
        onDeleteJob={handleDelete}
      />
    );

    const exportBtn = screen.getByText('Export Formats');
    fireEvent.click(exportBtn);

    expect(screen.getByText('JSON (.json)')).toBeDefined();
    expect(screen.getByText('Excel Workbook (.xlsx)')).toBeDefined();
    expect(screen.getByText('PDF Report (.pdf)')).toBeDefined();
    expect(screen.getByText('CSV Bundle (.zip)')).toBeDefined();
    expect(screen.getByText('Markdown (.md)')).toBeDefined();
    expect(screen.getByText('Plain Text (.txt)')).toBeDefined();
    expect(screen.getByText('Reader HTML (.html)')).toBeDefined();
  });
});
