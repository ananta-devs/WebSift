import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import Header from '@/components/Header';

describe('Header & Theme Switching', () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.className = '';
  });

  it('renders WebSift branding and active security badge', () => {
    render(<Header />);
    expect(screen.getByText('WebSift')).toBeDefined();
    expect(screen.getByText('v1.0')).toBeDefined();
    expect(screen.getByText(/SSRF Guard & RFC 9309 Active/i)).toBeDefined();
  });

  it('toggles theme from dark to light and updates DOM and localStorage', () => {
    render(<Header />);
    const themeBtn = screen.getByLabelText('Toggle Theme');

    // Default is dark (no 'light' class)
    expect(document.documentElement.classList.contains('light')).toBe(false);

    // Click to toggle to light
    fireEvent.click(themeBtn);
    expect(document.documentElement.classList.contains('light')).toBe(true);
    expect(localStorage.getItem('websift_theme')).toBe('light');

    // Click again to toggle back to dark
    fireEvent.click(themeBtn);
    expect(document.documentElement.classList.contains('light')).toBe(false);
    expect(localStorage.getItem('websift_theme')).toBe('dark');
  });

  it('initializes in light mode when localStorage has light theme stored', () => {
    localStorage.setItem('websift_theme', 'light');
    render(<Header />);
    expect(document.documentElement.classList.contains('light')).toBe(true);

    const themeBtn = screen.getByLabelText('Toggle Theme');
    fireEvent.click(themeBtn);
    expect(document.documentElement.classList.contains('light')).toBe(false);
    expect(localStorage.getItem('websift_theme')).toBe('dark');
  });

  it('respects initial light class set by inline blocking script before mount', () => {
    document.documentElement.classList.add('light');
    render(<Header />);
    expect(document.documentElement.classList.contains('light')).toBe(true);

    const themeBtn = screen.getByLabelText('Toggle Theme');
    fireEvent.click(themeBtn);
    expect(document.documentElement.classList.contains('light')).toBe(false);
    expect(localStorage.getItem('websift_theme')).toBe('dark');
  });

  it('respects system preference prefers-color-scheme: light when no storage is set', () => {
    window.matchMedia = vi.fn().mockImplementation((query: string) => ({
      matches: query.includes('prefers-color-scheme: light'),
      media: query,
      onchange: null,
      addListener: vi.fn(),
      removeListener: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      dispatchEvent: vi.fn(),
    }));

    render(<Header />);
    expect(document.documentElement.classList.contains('light')).toBe(true);
  });
});
