import Link from 'next/link';

export default function NotFound() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] px-4 text-center">
      <div className="rounded-xl border border-[#263449] bg-[#111B2E] p-8 max-w-md w-full shadow-xl">
        <span className="text-4xl font-extrabold text-blue-400 font-mono">404</span>
        <h2 className="text-xl font-bold text-white mt-2">Page Not Found</h2>
        <p className="text-xs text-slate-400 mt-2">
          The requested page could not be located on WebSift.
        </p>
        <div className="mt-6">
          <Link
            href="/"
            className="inline-flex items-center justify-center rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 transition shadow-sm"
          >
            Return to Dashboard
          </Link>
        </div>
      </div>
    </div>
  );
}
