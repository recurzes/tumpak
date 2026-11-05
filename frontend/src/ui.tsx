import { STATUS_LABEL } from "./format";
import type { Status } from "./api";

export function ErrorBanner({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  return (
    <div className="banner error" role="alert">
      <strong>Something went wrong.</strong> {error.message}
      {onRetry && (
        <button type="button" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}

// Each badge carries its meaning in words; the colour only repeats it.
export function ReasonBadges({ sentences }: { sentences: string[] }) {
  if (!sentences.length) return null;
  return (
    <ul className="badges">
      {sentences.map((text, i) => (
        <li key={i} className="badge">
          <span aria-hidden="true">⚠ </span>
          {text}
        </li>
      ))}
    </ul>
  );
}

export const StatusTag = ({ status }: { status: Status }) => (
  <span className={`status status-${status}`}>{STATUS_LABEL[status] ?? status}</span>
);

export const Skeleton = ({ lines = 3 }: { lines?: number }) => (
  <div aria-busy="true" aria-label="Loading">
    {Array.from({ length: lines }, (_, i) => (
      <div key={i} className="skeleton" />
    ))}
  </div>
);
