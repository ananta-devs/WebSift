import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, act } from '@testing-library/react';
import LiveProgress from '@/components/LiveProgress';

// Mock EventSource
class MockEventSource {
  static instances: MockEventSource[] = [];
  url: string;
  onmessage: ((event: any) => void) | null = null;
  listeners: Record<string, ((event: any) => void)[]> = {};

  constructor(url: string) {
    this.url = url;
    MockEventSource.instances.push(this);
  }

  addEventListener(type: string, listener: (event: any) => void) {
    if (!this.listeners[type]) this.listeners[type] = [];
    this.listeners[type].push(listener);
  }

  removeEventListener(type: string, listener: (event: any) => void) {
    if (this.listeners[type]) {
      this.listeners[type] = this.listeners[type].filter((l) => l !== listener);
    }
  }

  emit(type: string, data: any) {
    const event = { data: JSON.stringify(data) };
    if (this.listeners[type]) {
      for (const listener of this.listeners[type]) {
        listener(event);
      }
    }
    if (type === 'message' && this.onmessage) {
      this.onmessage(event);
    }
  }

  close() {}
}

describe('LiveProgress Component & SSE Stream', () => {
  beforeEach(() => {
    MockEventSource.instances = [];
    vi.stubGlobal('EventSource', MockEventSource);
  });

  it('renders initial progress pipeline and elapsed timer', () => {
    const onCompleted = vi.fn();
    const onReset = vi.fn();

    render(
      <LiveProgress
        jobId="test-job-123"
        onCompleted={onCompleted}
        onReset={onReset}
      />
    );

    expect(screen.getByText('Validating URL & Destination')).toBeDefined();
    expect(screen.getByText('Checking Robots.txt (RFC 9309)')).toBeDefined();
    expect(screen.getByText('Fetching Webpage Content')).toBeDefined();
    expect(screen.getByText('Initiating scraping pipeline...')).toBeDefined();
  });

  it('updates stage and logs when progress SSE event is received', () => {
    const onCompleted = vi.fn();
    const onReset = vi.fn();

    render(
      <LiveProgress
        jobId="test-job-123"
        onCompleted={onCompleted}
        onReset={onReset}
      />
    );

    const sse = MockEventSource.instances[0];
    expect(sse).toBeDefined();

    act(() => {
      sse.emit('progress', {
        job_id: 'test-job-123',
        stage: 'FETCHING_PAGE',
        message: 'Dispatched HTTP GET request to destination...',
        is_terminal: false,
      });
    });

    expect(screen.getByText('Dispatched HTTP GET request to destination...')).toBeDefined();
  });

  it('triggers onCompleted when terminal completion event arrives', () => {
    const onCompleted = vi.fn();
    const onReset = vi.fn();

    render(
      <LiveProgress
        jobId="test-job-123"
        onCompleted={onCompleted}
        onReset={onReset}
      />
    );

    const sse = MockEventSource.instances[0];

    act(() => {
      sse.emit('completed', {
        job_id: 'test-job-123',
        status: 'completed',
        message: 'Scraping completed successfully.',
        is_terminal: true,
      });
    });

    expect(onCompleted).toHaveBeenCalled();
  });

  it('displays failure state and message when failed SSE event arrives', () => {
    const onCompleted = vi.fn();
    const onReset = vi.fn();

    render(
      <LiveProgress
        jobId="test-job-123"
        onCompleted={onCompleted}
        onReset={onReset}
      />
    );

    const sse = MockEventSource.instances[0];

    act(() => {
      sse.emit('failed', {
        job_id: 'test-job-123',
        status: 'failed',
        error_code: 'ROBOTS_DISALLOWED',
        error_message: 'Crawling prohibited by site robots.txt policy.',
        is_terminal: true,
      });
    });

    expect(screen.getByText(/Crawling prohibited by site robots.txt policy/i)).toBeDefined();
    expect(onCompleted).not.toHaveBeenCalled();
  });
});
