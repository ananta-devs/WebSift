import type { Metadata } from 'next';
import './globals.css';
import Header from '@/components/Header';

export const metadata: Metadata = {
  title: 'WebSift — Production-Quality Hybrid Web Scraping Platform',
  description: 'Fast, secure URL-based web scraping platform with hybrid static and headless browser engines, real-time progress, and multi-format exports.',
};

const themeInitScript = `(function(){try{var s=localStorage.getItem('websift_theme');var l=s?s==='light':(window.matchMedia&&window.matchMedia('(prefers-color-scheme: light)').matches);var c=document.documentElement.classList;if(l){c.add('light');c.remove('dark');}else{c.add('dark');c.remove('light');}}catch(e){}})();`;

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInitScript }} />
      </head>
      <body className="bg-[#0B1220] text-slate-100 min-h-screen flex flex-col antialiased selection:bg-blue-500/20 selection:text-blue-200">
        <Header />
        <main className="flex-1">{children}</main>
        <footer className="border-t border-[#263449] bg-[#0B1220] py-6 px-4 text-center text-xs text-slate-500 transition-colors">
          <p>© 2026 WebSift. Engineered with strict SSRF defense, RFC 9309 compliance, and zero selector burden.</p>
        </footer>
      </body>
    </html>
  );
}
