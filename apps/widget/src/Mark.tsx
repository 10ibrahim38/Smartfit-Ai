/**
 * SmartFit logo: two camera-frame corners draw an "S" around the measured point.
 * Bare on the dark Try It On button; on its own dark tile in the widget header.
 */
export const Mark = ({ tile }: { tile?: boolean }) => (
  <svg class="mark" viewBox={tile ? "0 0 32 32" : "6 6 20 20"} fill="none" aria-hidden="true">
    {tile && <rect width="32" height="32" rx="8" fill="#151515" />}
    <path d="M22.6 9h-8.1A5.5 5.5 0 0 0 9 14.5v.7M9.4 23h8.1a5.5 5.5 0 0 0 5.5-5.5v-.7" stroke="#fff" stroke-width="3.4" stroke-linecap="round" />
    <circle cx="16" cy="16" r="3" fill="#5fd08f" />
  </svg>
);
