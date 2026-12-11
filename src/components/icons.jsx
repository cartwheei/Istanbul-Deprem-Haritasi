// Authored icons, one 2px stroke family, sized by the surrounding text.
const base = {
  width: "1em",
  height: "1em",
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2.2,
  strokeLinecap: "round",
  strokeLinejoin: "round",
  "aria-hidden": true,
  focusable: false,
};

export const ExternalIcon = () => (
  <svg {...base} className="icon icon-sm">
    <path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6" />
  </svg>
);
export const InfoIcon = () => (
  <svg {...base} className="icon">
    <circle cx="12" cy="12" r="9" />
    <path d="M12 11v6M12 7.5v.5" />
  </svg>
);
export const CloseIcon = () => (
  <svg {...base} className="icon">
    <path d="M6 6l12 12M18 6 6 18" />
  </svg>
);
export const ResetIcon = () => (
  <svg {...base} className="icon">
    <path d="M4 12a8 8 0 1 0 2.3-5.7M4 4v4h4" />
  </svg>
);
export const ChevronIcon = () => (
  <svg {...base} className="icon icon-sm">
    <path d="m6 9 6 6 6-6" />
  </svg>
);
export const LocateIcon = () => (
  <svg {...base} className="icon">
    <circle cx="12" cy="12" r="7" />
    <circle cx="12" cy="12" r="2.2" fill="currentColor" />
    <path d="M12 2v3M12 19v3M2 12h3M19 12h3" />
  </svg>
);
