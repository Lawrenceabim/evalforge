import { useEffect, useState } from "react";

const QUIET_MS = 2500;

/**
 * Show this while waiting for the server's first answer. It stays invisible for a moment, so
 * people only see it when the server really is asleep.
 */
export default function WakingNotice() {
  const [seconds, setSeconds] = useState(0);
  const [start] = useState(() => Date.now());

  useEffect(() => {
    const timer = setInterval(() => setSeconds((Date.now() - start) / 1000), 500);
    return () => clearInterval(timer);
  }, [start]);

  if (seconds * 1000 < QUIET_MS) return null;
  return (
    <div role="status" className="panel animate-rise w-full max-w-sm space-y-3 p-5 text-left">
      <p className="text-sm font-medium text-fg">Waking up the demo server</p>
      <p className="font-sans text-xs text-dim">
        It sleeps when nobody is using it, and waking up can take up to a minute. This page
        continues by itself.
      </p>
      <div className="h-1 overflow-hidden rounded-full bg-pending" aria-hidden>
        <div
          className="h-full bg-accent transition-all duration-500"
          style={{ width: `${Math.min(95, (seconds / 60) * 100)}%` }}
        />
      </div>
    </div>
  );
}
