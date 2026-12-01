import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import ScraperHero from '@/components/ScraperHero';

describe('ScraperHero Component', () => {
  it('renders branding, input bar, and mode buttons', () => {
    const handleStart = vi.fn();
    render(<ScraperHero onStartScrape={handleStart} isLoading={false} />);

    expect(screen.getByPlaceholderText('https://example.com/article')).toBeDefined();
    expect(screen.getByText('Start Scraping')).toBeDefined();
    expect(screen.getByText(/Automatic \(Recommended\)/i)).toBeDefined();
    expect(screen.getByText(/Static HTML Only/i)).toBeDefined();
    expect(screen.getByText(/JavaScript Rendered/i)).toBeDefined();
  });

  it('rejects empty URL with validation error', () => {
    const handleStart = vi.fn();
    render(<ScraperHero onStartScrape={handleStart} isLoading={false} />);

    const submitBtn = screen.getByText('Start Scraping');
    fireEvent.click(submitBtn);

    expect(screen.getByText('Please enter a target webpage URL.')).toBeDefined();
    expect(handleStart).not.toHaveBeenCalled();
  });

  it('rejects prohibited schemes such as file: or ftp:', () => {
    const handleStart = vi.fn();
    render(<ScraperHero onStartScrape={handleStart} isLoading={false} />);

    const input = screen.getByPlaceholderText('https://example.com/article');
    const submitBtn = screen.getByText('Start Scraping');

    fireEvent.change(input, { target: { value: 'file:///etc/passwd' } });
    fireEvent.click(submitBtn);

    expect(screen.getByText('Must be a valid HTTP or HTTPS URL')).toBeDefined();
    expect(handleStart).not.toHaveBeenCalled();
  });

  it('submits valid URL with selected mode', () => {
    const handleStart = vi.fn();
    render(<ScraperHero onStartScrape={handleStart} isLoading={false} />);

    const input = screen.getByPlaceholderText('https://example.com/article');
    fireEvent.change(input, { target: { value: 'https://example.com/test' } });

    // Select JavaScript Rendered mode
    const jsModeBtn = screen.getByText('JavaScript Rendered');
    fireEvent.click(jsModeBtn);

    const submitBtn = screen.getByText('Start Scraping');
    fireEvent.click(submitBtn);

    expect(handleStart).toHaveBeenCalledWith('https://example.com/test', 'playwright');
  });

  it('clears input when clear button is clicked', () => {
    const handleStart = vi.fn();
    render(<ScraperHero onStartScrape={handleStart} isLoading={false} />);

    const input = screen.getByPlaceholderText('https://example.com/article') as HTMLInputElement;
    fireEvent.change(input, { target: { value: 'https://example.com/test' } });
    expect(input.value).toBe('https://example.com/test');

    const clearBtn = screen.getByTitle('Clear input');
    fireEvent.click(clearBtn);

    expect(input.value).toBe('');
  });
});
