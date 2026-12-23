import React from "react";
import "./progressIndicator.css";

export default function ProgressIndicator({ label = "Loading", detail = "Please wait a moment." }) {
  return (
    <div role="status" aria-live="polite" className="progress-panel">
      <div className="progress-heading">
        <span className="progress-orb" aria-hidden="true" />
        <div><p className="progress-label">{label}</p><p className="progress-detail">{detail}</p></div>
      </div>
      <div className="progress-track" aria-hidden="true"><div className="progress-runner" /></div>
    </div>
  );
}
