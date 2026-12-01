'use client';

import React, { useEffect, useLayoutEffect, useState } from 'react';
import { Globe, Moon, Sun, ShieldCheck } from 'lucide-react';

const useIsomorphicLayoutEffect = typeof window !== 'undefined' ? useLayoutEffect : useEffect;

export default function Header() {
  const [isDark, setIsDark] = useState<boolean>(() => {
    if (typeof window !== 'undefined') {
      const saved = localStorage.getItem('websift_theme');
      if (saved) {
        return saved === 'dark';
      }
      if (document.documentElement.classList.contains('light')) {
        return false;
      }
      if (document.documentElement.classList.contains('dark')) {
        return true;
      }
      if (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches) {
        return false;
      }
    }
    return true;
  });

  useIsomorphicLayoutEffect(() => {
    // Check initial preference
    const saved = localStorage.getItem('websift_theme');
    if (saved) {
      const dark = saved === 'dark';
      setIsDark(dark);
      document.documentElement.classList.toggle('light', !dark);
      document.documentElement.classList.toggle('dark', dark);
    } else {
      const isLight =
        document.documentElement.classList.contains('light') ||
        Boolean(window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches);
      setIsDark(!isLight);
      document.documentElement.classList.toggle('light', isLight);
      document.documentElement.classList.toggle('dark', !isLight);
    }
  }, []);

  const toggleTheme = () => {
    const nextDark = !isDark;
    setIsDark(nextDark);
    localStorage.setItem('websift_theme', nextDark ? 'dark' : 'light');
    document.documentElement.classList.toggle('light', !nextDark);
    document.documentElement.classList.toggle('dark', nextDark);
  };

  return (
    <header className="sticky top-0 z-40 border-b border-[#263449] bg-[#111B2E]/95 backdrop-blur-md px-6 py-3.5 transition-colors shadow-sm">
      <div className="mx-auto flex max-w-7xl items-center justify-between">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500/20 to-teal-500/20 text-blue-400 border border-blue-500/30 shadow-[0_0_12px_rgba(59,130,246,0.15)]">
            <Globe className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold tracking-tight text-white">WebSift</h1>
              <span className="rounded-md bg-blue-500/10 px-2 py-0.5 text-[11px] font-mono font-semibold text-blue-400 border border-blue-500/20">
                v1.0
              </span>
            </div>
            <p className="text-xs text-slate-400 hidden sm:block">Production-Grade Hybrid Web Scraping Platform</p>
          </div>
        </div>

        {/* Right Actions */}
        <div className="flex items-center gap-3 sm:gap-4">
          <div className="hidden sm:flex items-center gap-1.5 rounded-full bg-[#18243A] px-3 py-1 text-xs text-teal-400 border border-teal-500/20 shadow-sm font-medium">
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>SSRF Guard & RFC 9309 Active</span>
          </div>

          <button
            onClick={toggleTheme}
            aria-label="Toggle Theme"
            suppressHydrationWarning
            className="flex h-9 w-9 items-center justify-center rounded-xl border border-[#263449] bg-[#18243A] text-slate-300 hover:bg-[#263449] hover:text-white active:scale-95 transition-all shadow-sm"
          >
            {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>
      </div>
    </header>
  );
}
