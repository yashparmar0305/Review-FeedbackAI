import React from "react";

export default function LoadingState({ label = "Loading" }) {
  return (
    <div role="status" aria-live="polite" className="flex min-h-40 flex-col items-center justify-center gap-3 py-10 text-sm text-slate-500">
      <span className="loading-ring text-indigo-600" aria-hidden="true" />
      <span>{label}<span className="loading-dots" /></span>
    </div>
  );
}
