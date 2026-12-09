/**
 * STERLING IQ — Domain-Aware Business Micro-Animations
 * Automatically detects the real-world industry (electronics, furniture, coffee, aviation,
 * logistics, finance, streaming, retail, accounting, pharma, real estate) and renders
 * crisp, classy animated SVG scenes for both Business Uses and Step-by-Step Examples.
 */
window.SterlingDomainAnimations = (() => {
  const DOMAINS = [
    {
      id: "furniture",
      label: "Furniture & Crafting",
      regex: /furniture|chair|table|wood|desk|sofa|cabinet|carpenter|workshop/i,
    },
    {
      id: "electronics",
      label: "Electronics & Hardware",
      regex: /electronic|chip|circuit|semiconductor|screw|panel|bom|mrp|phone|laptop|hardware|sensor|automaker|factory|software|saas|nvidia|apple|motorola|gigafactory/i,
    },
    {
      id: "coffee_food",
      label: "Café & Food Business",
      regex: /coffee|roaster|café|cafe|restaurant|meal|food|barista|starbucks|mcdonald|subway|chipotle|bakery|kitchen|menu/i,
    },
    {
      id: "aviation_travel",
      label: "Aviation & Mobility",
      regex: /airline|flight|plane|delta|uber|driver|route|map|disney|park|ride|travel|hotel/i,
    },
    {
      id: "logistics_warehouse",
      label: "Logistics & Supply Chain",
      regex: /warehouse|inventory|truck|delivery|supply|shipping|freight|fedex|walmart|distributor|package|fleet|eoq|order quantity/i,
    },
    {
      id: "media_streaming",
      label: "Streaming & Digital Media",
      regex: /\b(netflix|spotify|stream\w*|recommend\w*|thumbnail|music|show|movie|ad|ads|advertising|marketing|social|campaign|super bowl|click|subscriber)\b/i,
    },
    {
      id: "pharma_health",
      label: "Pharma & Healthcare",
      regex: /\b(drug|pharma|pfizer|clinical|trial|health\w*|medical|hospital|patient)\b/i,
    },
    {
      id: "realestate",
      label: "Real Estate & Facilities",
      regex: /\b(home|house|zillow|property|real estate|rent|building|facility|plant)\b/i,
    },
    {
      id: "accounting_org",
      label: "Accounting & Operations",
      regex: /\b(account\w*|reciprocal|overhead|allocation|it supports|hr|division|audit|ledger|corporate|staff|queue|server)\b/i,
    },
    {
      id: "finance_banking",
      label: "Finance & Banking",
      regex: /bank|loan|interest|npv|irr|invest|portfolio|stock|bond|option|hedge|treasury|credit|card|visa|fraud|insurance|geico|cash flow|capital|equity|dividend|berkshire|vanguard/i,
    },
    {
      id: "retail_ecommerce",
      label: "Retail & E-Commerce",
      regex: /retail|store|shop|e-commerce|ecommerce|amazon|zara|costco|price|pricing|discount|margin|basket|demand|sale/i,
    },
  ];

  function detectDomain(text) {
    const src = String(text || "");
    for (const d of DOMAINS) {
      if (d.regex.test(src)) return d;
    }
    return { id: "analytics", label: "Business Analytics" };
  }

  const SVGS = {
    electronics: `
      <svg viewBox="0 0 64 64" class="dom-svg dom-electronics" aria-hidden="true">
        <g stroke="#1E3A5F" stroke-width="2" fill="none" stroke-linecap="round">
          <line x1="22" y1="8" x2="22" y2="18" class="dom-trace" />
          <line x1="32" y1="8" x2="32" y2="18" class="dom-trace d2" />
          <line x1="42" y1="8" x2="42" y2="18" class="dom-trace d3" />
          <line x1="22" y1="46" x2="22" y2="56" class="dom-trace d2" />
          <line x1="32" y1="46" x2="32" y2="56" class="dom-trace d3" />
          <line x1="42" y1="46" x2="42" y2="56" class="dom-trace" />
          <line x1="8" y1="24" x2="18" y2="24" class="dom-trace d3" />
          <line x1="8" y1="40" x2="18" y2="40" class="dom-trace" />
          <line x1="46" y1="24" x2="56" y2="24" class="dom-trace" />
          <line x1="46" y1="40" x2="56" y2="40" class="dom-trace d2" />
        </g>
        <rect x="18" y="18" width="28" height="28" rx="6" fill="#1E3A5F" stroke="#B88933" stroke-width="2" />
        <rect x="25" y="25" width="14" height="14" rx="3" fill="none" stroke="#E8C77B" stroke-width="1.6" class="dom-pulse" />
        <circle cx="32" cy="32" r="3" fill="#B88933" class="dom-glow-dot" />
      </svg>`,

    furniture: `
      <svg viewBox="0 0 64 64" class="dom-svg dom-furniture" aria-hidden="true">
        <line x1="10" y1="52" x2="54" y2="52" stroke="#D8D2C6" stroke-width="1.6" stroke-linecap="round" />
        <!-- Animated minimalist chair -->
        <g class="dom-float">
          <path d="M16 18 V36 H34" fill="none" stroke="#1E3A5F" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" />
          <line x1="18" y1="36" x2="16" y2="50" stroke="#1E3A5F" stroke-width="2.2" stroke-linecap="round" />
          <line x1="32" y1="36" x2="34" y2="50" stroke="#1E3A5F" stroke-width="2.2" stroke-linecap="round" />
          <rect x="15" y="18" width="4" height="10" rx="2" fill="#B88933" />
        </g>
        <!-- Animated side table -->
        <g class="dom-float d2">
          <rect x="38" y="30" width="16" height="4" rx="2" fill="#B88933" />
          <line x1="41" y1="34" x2="41" y2="50" stroke="#1E3A5F" stroke-width="2" stroke-linecap="round" />
          <line x1="51" y1="34" x2="51" y2="50" stroke="#1E3A5F" stroke-width="2" stroke-linecap="round" />
        </g>
        <path d="M16 13 H34" stroke="#B88933" stroke-width="1.3" stroke-dasharray="3 2" class="dom-pulse" />
      </svg>`,

    coffee_food: `
      <svg viewBox="0 0 64 64" class="dom-svg dom-coffee" aria-hidden="true">
        <path d="M24 22 Q22 17 25 13" fill="none" stroke="#B88933" stroke-width="1.8" stroke-linecap="round" class="dom-steam" />
        <path d="M31 20 Q29 15 32 11" fill="none" stroke="#B88933" stroke-width="1.8" stroke-linecap="round" class="dom-steam d2" />
        <path d="M38 22 Q36 17 39 13" fill="none" stroke="#B88933" stroke-width="1.8" stroke-linecap="round" class="dom-steam d3" />
        <path d="M17 28 H43 V39 A11 11 0 0 1 32 50 H28 A11 11 0 0 1 17 39 Z" fill="#1E3A5F" />
        <path d="M43 31 H47 A4.5 4.5 0 0 1 47 40 H43" fill="none" stroke="#B88933" stroke-width="2.4" />
        <line x1="14" y1="53" x2="46" y2="53" stroke="#B88933" stroke-width="2" stroke-linecap="round" />
      </svg>`,

    aviation_travel: `
      <svg viewBox="0 0 64 64" class="dom-svg dom-aviation" aria-hidden="true">
        <path d="M10 46 Q32 16 54 24" fill="none" stroke="#B88933" stroke-width="1.6" stroke-dasharray="4 3" />
        <circle cx="10" cy="46" r="3" fill="#1E3A5F" />
        <circle cx="54" cy="24" r="3" fill="#B88933" class="dom-pulse" />
        <g class="dom-fly">
          <path d="M28 29 L41 24 L35 33 L39 38 L33 36 L27 40 L29 33 L24 30 Z" fill="#1E3A5F" />
        </g>
      </svg>`,

    logistics_warehouse: `
      <svg viewBox="0 0 64 64" class="dom-svg dom-logistics" aria-hidden="true">
        <line x1="8" y1="48" x2="56" y2="48" stroke="#D8D2C6" stroke-width="1.8" stroke-linecap="round" />
        <g class="dom-drive">
          <rect x="12" y="24" width="26" height="19" rx="3" fill="#1E3A5F" />
          <path d="M38 30 H47 L52 36 V43 H38 Z" fill="#B88933" />
          <rect x="16" y="28" width="8" height="8" rx="1.5" fill="#FAF9F6" opacity="0.85" />
          <circle cx="21" cy="45" r="4" fill="#18181B" stroke="#FAF9F6" stroke-width="1.5" />
          <circle cx="45" cy="45" r="4" fill="#18181B" stroke="#FAF9F6" stroke-width="1.5" />
        </g>
      </svg>`,

    finance_banking: `
      <svg viewBox="0 0 64 64" class="dom-svg dom-finance" aria-hidden="true">
        <rect x="13" y="38" width="8" height="14" rx="2" fill="#1E3A5F" opacity="0.45" class="dom-bar" />
        <rect x="26" y="30" width="8" height="22" rx="2" fill="#1E3A5F" opacity="0.75" class="dom-bar d2" />
        <rect x="39" y="20" width="8" height="32" rx="2" fill="#B88933" class="dom-bar d3" />
        <path d="M14 31 L29 22 L46 13" fill="none" stroke="#2A7B5F" stroke-width="2.2" stroke-linecap="round" />
        <circle cx="46" cy="13" r="3.5" fill="#2A7B5F" class="dom-pulse" />
      </svg>`,

    media_streaming: `
      <svg viewBox="0 0 64 64" class="dom-svg dom-media" aria-hidden="true">
        <rect x="10" y="16" width="44" height="30" rx="6" fill="#1E3A5F" />
        <polygon points="28,24 28,38 40,31" fill="#B88933" class="dom-pulse" />
        <line x1="22" y1="51" x2="42" y2="51" stroke="#1E3A5F" stroke-width="2.2" stroke-linecap="round" />
        <circle cx="51" cy="14" r="3.5" fill="#B88933" class="dom-float" />
      </svg>`,

    retail_ecommerce: `
      <svg viewBox="0 0 64 64" class="dom-svg dom-retail" aria-hidden="true">
        <path d="M23 23 V19 A9 9 0 0 1 41 19 V23" fill="none" stroke="#B88933" stroke-width="2.4" stroke-linecap="round" />
        <rect x="15" y="23" width="34" height="29" rx="5" fill="#1E3A5F" />
        <g class="dom-swing">
          <rect x="27" y="31" width="10" height="12" rx="2" fill="#B88933" />
          <circle cx="32" cy="34.5" r="1.4" fill="#1E3A5F" />
        </g>
      </svg>`,

    accounting_org: `
      <svg viewBox="0 0 64 64" class="dom-svg dom-accounting" aria-hidden="true">
        <g class="dom-spin" style="transform-origin:24px 36px">
          <circle cx="24" cy="36" r="10" fill="none" stroke="#1E3A5F" stroke-width="3.2" stroke-dasharray="4 3" />
          <circle cx="24" cy="36" r="3.5" fill="#1E3A5F" />
        </g>
        <g class="dom-spin-rev" style="transform-origin:42px 24px">
          <circle cx="42" cy="24" r="8" fill="none" stroke="#B88933" stroke-width="3" stroke-dasharray="4 3" />
          <circle cx="42" cy="24" r="2.8" fill="#B88933" />
        </g>
      </svg>`,

    pharma_health: `
      <svg viewBox="0 0 64 64" class="dom-svg dom-pharma" aria-hidden="true">
        <g class="dom-float">
          <rect x="18" y="22" width="28" height="14" rx="7" transform="rotate(-25 32 29)" fill="#1E3A5F" />
          <path d="M32 29 L44 23 A7 7 0 0 1 49 35 L38 41 Z" fill="#B88933" opacity="0.9" />
        </g>
        <polyline points="10,49 22,49 26,41 31,54 36,45 40,49 54,49" fill="none" stroke="#2A7B5F" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="dom-pulse" />
      </svg>`,

    realestate: `
      <svg viewBox="0 0 64 64" class="dom-svg dom-realestate" aria-hidden="true">
        <polyline points="12,30 32,14 52,30" fill="none" stroke="#B88933" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" />
        <rect x="18" y="30" width="28" height="22" rx="2" fill="#1E3A5F" />
        <rect x="28" y="39" width="8" height="13" rx="1.5" fill="#B88933" />
        <rect x="22" y="34" width="4.5" height="4.5" rx="1" fill="#FAF9F6" class="dom-pulse" />
        <rect x="37.5" y="34" width="4.5" height="4.5" rx="1" fill="#FAF9F6" class="dom-pulse d2" />
      </svg>`,

    analytics: `
      <svg viewBox="0 0 64 64" class="dom-svg dom-analytics" aria-hidden="true">
        <circle cx="32" cy="32" r="18" fill="none" stroke="#E8E4DC" stroke-width="1.6" stroke-dasharray="4 3" />
        <circle cx="32" cy="32" r="6" fill="#1E3A5F" />
        <g class="dom-spin" style="transform-origin:32px 32px">
          <circle cx="50" cy="32" r="4" fill="#B88933" />
          <circle cx="14" cy="32" r="3" fill="#2A7B5F" />
        </g>
      </svg>`,
  };

  function getMiniBadgeHtml(text) {
    const dom = detectDomain(text);
    const svg = SVGS[dom.id] || SVGS.analytics;
    return {
      domain: dom,
      html: `<div class="domain-anim-badge" title="${dom.label}">${svg}</div>`,
    };
  }

  // Split a worked mini-case paragraph into clean, engaging animated steps
  function splitCaseIntoSteps(miniCaseText) {
    const raw = String(miniCaseText || "").trim();
    if (!raw) return [];
    // Split on sentence boundaries while keeping decimals like 0.01 intact
    const sentences = raw
      .split(/(?<=[.!?])\s+(?=[A-Z0-9])/)
      .map((s) => s.trim())
      .filter(Boolean);
    return sentences.length ? sentences : [raw];
  }

  return { detectDomain, getMiniBadgeHtml, splitCaseIntoSteps };
})();
