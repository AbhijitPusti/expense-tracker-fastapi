import { useEffect, useState } from "react";

const SLOW_AFTER_MS = 5000;

/**
 * Explains a long wait. The free server sleeps when nobody uses it, and takes
 * about a minute to wake up. Show this only while a request is running.
 */
export function SlowNotice() {
  const [isSlow, setIsSlow] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setIsSlow(true), SLOW_AFTER_MS);
    return () => clearTimeout(timer); // the reply came, so there is nothing to say
  }, []);

  if (!isSlow) return null;
  return (
    <p role="status" className="muted wide">
      This is taking longer than usual. The server may be waking up, which can take
      about a minute.
    </p>
  );
}
