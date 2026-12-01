export function HeroArt() {
  return <svg viewBox="0 0 520 420" className="h-full w-full" role="img" aria-label="Illustrated Bengaluru homes">
    <defs>
      <linearGradient id="sky" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#fde68a" /><stop offset=".55" stopColor="#fed7aa" /><stop offset="1" stopColor="#99f6e4" /></linearGradient>
      <linearGradient id="roof" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#b45309" /><stop offset="1" stopColor="#0f766e" /></linearGradient>
      <linearGradient id="glass" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#bae6fd" /><stop offset="1" stopColor="#e0f2fe" /></linearGradient>
    </defs>
    <rect width="520" height="420" rx="32" fill="url(#sky)" />
    <circle cx="410" cy="86" r="44" fill="#fff7ed" opacity=".9" />
    <circle cx="410" cy="86" r="58" fill="none" stroke="#f59e0b" strokeWidth="3" opacity=".35" />
    <path d="M0 292 Q130 228 260 276 T520 252 V420 H0Z" fill="#134e4a" opacity=".16" />
    <path d="M0 326 Q150 272 300 318 T520 292 V420 H0Z" fill="#115e59" opacity=".22" />
    <g transform="translate(58 178)">
      <rect x="0" y="70" width="150" height="120" rx="14" fill="#fff7ed" />
      <path d="M-16 76 L75 -4 L166 76Z" fill="url(#roof)" />
      <rect x="22" y="104" width="42" height="86" rx="8" fill="url(#glass)" />
      <rect x="88" y="104" width="42" height="86" rx="8" fill="url(#glass)" />
      <rect x="60" y="132" width="30" height="58" rx="6" fill="#78350f" opacity=".82" />
      <circle cx="118" cy="76" r="12" fill="#fbbf24" />
    </g>
    <g transform="translate(292 208) scale(.82)">
      <rect x="0" y="70" width="150" height="120" rx="14" fill="#fef3c7" />
      <path d="M-16 76 L75 -4 L166 76Z" fill="url(#roof)" />
      <rect x="24" y="104" width="40" height="86" rx="8" fill="url(#glass)" />
      <rect x="86" y="104" width="40" height="86" rx="8" fill="url(#glass)" />
      <rect x="58" y="132" width="28" height="58" rx="6" fill="#0f766e" opacity=".85" />
    </g>
    <g fill="#047857" opacity=".85"><circle cx="52" cy="330" r="18" /><rect x="49" y="336" width="7" height="34" rx="3" fill="#78350f" /><circle cx="468" cy="342" r="16" /><rect x="465" y="348" width="7" height="30" rx="3" fill="#78350f" /></g>
    <g fill="#fbbf24"><circle cx="120" cy="72" r="5" /><circle cx="180" cy="46" r="4" /><circle cx="250" cy="88" r="5" /><circle cx="330" cy="52" r="4" /></g>
  </svg>
}

export function SkylineBand() {
  return <svg viewBox="0 0 1200 160" preserveAspectRatio="none" className="h-28 w-full opacity-70" aria-hidden="true">
    <path d="M0 160V96h70v-38h44v38h70V70h54v26h64V88h58v-30h52v30h66V64h60v32h72V84h54v12h64V72h56v24h70V90h62v-28h50v28h66V78h54v18h70V66h58v30h64V86h54v10h70V74h60v22h58V80h64v16h58V70h54v26h70V88h58v-26h52v26h64V76h54v20h70V82h56v14h64V72h54v24h70V86h56v-28h50v28h66V80h54v16h70v64Z" fill="currentColor" opacity=".16" />
  </svg>
}
