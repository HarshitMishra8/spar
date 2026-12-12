"use client";
import { useEffect, useState } from "react";
import { FALLBACK_EVENT } from "@/lib/api";

/** Small, honest notice when a feature fell back to sample data. */
export default function FallbackNotice() {
  const [feature, setFeature] = useState<string | null>(null);
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    const on = (e: Event) => {
      setFeature((e as CustomEvent<string>).detail);
      clearTimeout(timer);
      timer = setTimeout(() => setFeature(null), 8000);
    };
    window.addEventListener(FALLBACK_EVENT, on);
    return () => {
      window.removeEventListener(FALLBACK_EVENT, on);
      clearTimeout(timer);
    };
  }, []);
  if (!feature) return null;
  return (
    <div className="spar-reveal fixed bottom-4 right-4 z-50 flex items-center gap-2 rounded-lg border border-warn/40 bg-panel px-3 py-2 text-xs text-warn shadow-lg">
      <span className="h-1.5 w-1.5 rounded-full bg-warn" />
      {feature}: backend unreachable, showing sample data
      <button onClick={() => setFeature(null)} className="ml-1 text-muted hover:text-ink" aria-label="Dismiss">
        ✕
      </button>
    </div>
  );
}
