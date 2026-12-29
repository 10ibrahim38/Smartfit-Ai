import type { CSSProperties } from "react";

/** SmartFit logo: two camera-frame corners draw an "S" around the measured point. Same mark as app/icon.svg and the widget's Mark. */
export function Logo({ style }: { style?: CSSProperties }) {
  return (
    <div className="logo" style={style}>
      <svg viewBox="0 0 32 32" width="28" height="28" fill="none" aria-hidden="true">
        <rect width="32" height="32" rx="8" fill="#151515" />
        <path d="M22.6 9h-8.1A5.5 5.5 0 0 0 9 14.5v.7M9.4 23h8.1a5.5 5.5 0 0 0 5.5-5.5v-.7" stroke="#fff" strokeWidth="3.4" strokeLinecap="round" />
        <circle cx="16" cy="16" r="3" fill="#5fd08f" />
      </svg>
      SmartFit
    </div>
  );
}
