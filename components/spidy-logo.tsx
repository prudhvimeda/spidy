export function SpidyLogo({ className = "h-16 w-16" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 160 160"
      className={className}
      fill="none"
      aria-hidden="true"
    >
      <circle cx="80" cy="80" r="58" stroke="rgba(255,48,74,0.9)" strokeWidth="6" />
      <path
        d="M80 42L92 58L112 72L95 77L106 118L86 92L80 130L74 92L54 118L65 77L48 72L68 58L80 42Z"
        fill="#ff2647"
      />
      <path
        d="M56 54L44 26M69 52L63 18M104 54L116 26M91 52L97 18M48 86L18 80M51 95L28 112M112 86L142 80M109 95L132 112"
        stroke="#ff2647"
        strokeWidth="5"
        strokeLinecap="round"
      />
      <path
        d="M66 62C70 54 74 50 80 50C86 50 90 54 94 62"
        stroke="#050816"
        strokeWidth="4"
        strokeLinecap="round"
      />
    </svg>
  );
}
