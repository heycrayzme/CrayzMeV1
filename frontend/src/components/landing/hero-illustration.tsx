export function HeroIllustration() {
  return (
    <div
      className="relative overflow-hidden rounded-3xl border border-[var(--crayz-border)] bg-[var(--crayz-forest)] p-6 text-[var(--crayz-cream)] shadow-sm sm:p-8"
      aria-label="Original abstract editorial illustration of Bengaluru trails, canopy, and CRAYZME passport stamps"
      role="img"
    >
      <svg
        viewBox="0 0 420 340"
        className="h-auto w-full"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
      >
        <rect width="420" height="340" rx="20" fill="#102A23" />
        <circle cx="330" cy="78" r="46" fill="#DFFF72" fillOpacity="0.92" />
        <path
          d="M0 245C68 205 128 190 198 218C268 246 332 204 420 170V340H0V245Z"
          fill="#183D33"
        />
        <path
          d="M0 278C92 232 184 252 258 274C328 295 375 268 420 248V340H0V278Z"
          fill="#A8BFA3"
          fillOpacity="0.28"
        />
        <path
          d="M54 268C95 210 155 180 218 184C276 188 308 148 346 112"
          stroke="#DFFF72"
          strokeWidth="3.5"
          strokeLinecap="round"
          strokeDasharray="6 9"
        />
        <circle cx="54" cy="268" r="8" fill="#F8F7F2" stroke="#DFFF72" strokeWidth="3" />
        <circle cx="218" cy="184" r="8" fill="#F8F7F2" stroke="#DFFF72" strokeWidth="3" />
        <circle cx="346" cy="112" r="9" fill="#DFFF72" />

        <g transform="translate(26 24)">
          <rect
            width="168"
            height="72"
            rx="14"
            fill="#F8F7F2"
            fillOpacity="0.1"
            stroke="#A8BFA3"
            strokeOpacity="0.45"
          />
          <text x="16" y="29" fill="#DFFF72" fontSize="11" fontWeight="700" letterSpacing="1.4">
            BENGALURU · 12.97°N
          </text>
          <text x="16" y="51" fill="#F8F7F2" fontSize="13" fontWeight="600">
            DIY + Hosted Trails
          </text>
        </g>

        <g transform="translate(214 236)">
          <rect
            width="180"
            height="78"
            rx="14"
            fill="#F8F7F2"
            fillOpacity="0.96"
          />
          <text x="16" y="28" fill="#102A23" fontSize="10" fontWeight="700" letterSpacing="1.2">
            ILLUSTRATIVE STAMP
          </text>
          <text x="16" y="48" fill="#102A23" fontSize="14" fontWeight="800">
            Dawn Canopy Walk
          </text>
          <text x="16" y="65" fill="#4B5563" fontSize="11" fontWeight="500">
            Verified Field Entry
          </text>
        </g>
      </svg>
    </div>
  );
}
