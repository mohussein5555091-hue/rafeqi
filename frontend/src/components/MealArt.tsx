import type { ReactNode } from 'react';
import { cn } from './Button';
import type { MealFamily } from '@/types';

// The 23 dish families (recipes.yaml `visual`). Drawn on a 200 x 200 plate; the plate, rim, shadow and steam use the app's
// colour tokens so they follow light and dark mode. Animations are the .ma-* classes in index.css.
const ART: Record<MealFamily, ReactNode> = {
  chicken_rice: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="86" ry="84" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="100" r="86" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="100" r="70" fill="none" stroke="var(--color-neutral-300)" strokeWidth="2" />
      <path d="M40 88 C38 62 70 50 92 60 C110 68 110 98 94 112 C76 126 42 114 40 88Z" fill="#f6efdf" />
      <g fill="#fffdf7" stroke="#e4d8bf" strokeWidth=".8"><ellipse cx="58" cy="78" rx="4" ry="1.8" transform="rotate(20 58 78)" /><ellipse cx="70" cy="70" rx="4" ry="1.8" transform="rotate(-30 70 70)" /><ellipse cx="82" cy="78" rx="4" ry="1.8" transform="rotate(50 82 78)" /><ellipse cx="64" cy="92" rx="4" ry="1.8" transform="rotate(-10 64 92)" /><ellipse cx="78" cy="96" rx="4" ry="1.8" transform="rotate(30 78 96)" /><ellipse cx="90" cy="88" rx="4" ry="1.8" transform="rotate(-50 90 88)" /><ellipse cx="52" cy="100" rx="4" ry="1.8" transform="rotate(60 52 100)" /><ellipse cx="72" cy="108" rx="4" ry="1.8" transform="rotate(-20 72 108)" /></g>
      <g transform="rotate(-22 135 82)">
      <rect x="104" y="54" width="62" height="18" rx="9" fill="#d48a45" /><rect x="104" y="54" width="62" height="7" rx="3.5" fill="#e6a560" />
      <rect x="104" y="76" width="62" height="18" rx="9" fill="#cf8240" /><rect x="104" y="76" width="62" height="7" rx="3.5" fill="#e3a05b" />
      <rect x="104" y="98" width="62" height="18" rx="9" fill="#d48a45" /><rect x="104" y="98" width="62" height="7" rx="3.5" fill="#e6a560" />
      <g stroke="#7a4320" strokeWidth="2.4" strokeLinecap="round" opacity=".8"><path d="M118 56 L114 70" /><path d="M134 56 L130 70" /><path d="M150 56 L146 70" /><path d="M120 78 L116 92" /><path d="M136 78 L132 92" /><path d="M152 78 L148 92" /><path d="M118 100 L114 114" /><path d="M134 100 L130 114" /><path d="M150 100 L146 114" /></g>
      </g>
      <path d="M60 128 C72 118 96 120 104 132 C110 146 96 160 78 158 C62 156 52 142 60 128Z" fill="#8cbf5e" />
      <path d="M64 132 C74 126 92 128 98 138" fill="none" stroke="#6c9e43" strokeWidth="2" />
      <g><circle cx="118" cy="142" r="11" fill="#6e9f48" /><circle cx="118" cy="142" r="8.5" fill="#dcebbd" /><g fill="#b7cf86"><circle cx="118" cy="138" r="1" /><circle cx="121.5" cy="143" r="1" /><circle cx="114.5" cy="143" r="1" /></g></g>
      <g><circle cx="138" cy="130" r="10" fill="#6e9f48" /><circle cx="138" cy="130" r="7.5" fill="#dcebbd" /></g>
      <path d="M126 158 L150 146 C156 156 148 166 136 166 C130 166 127 163 126 158Z" fill="#d9453a" />
      <path d="M130 158 L148 150" stroke="#f08a7d" strokeWidth="2" strokeLinecap="round" />
      <g fill="#4f8a35"><circle cx="128" cy="70" r="1.6" /><circle cx="146" cy="96" r="1.4" /><circle cx="122" cy="102" r="1.5" /><circle cx="156" cy="74" r="1.3" /></g>
      </g>
      <g fill="none" stroke="var(--color-neutral-500)" strokeWidth="2.4" strokeLinecap="round"><path className="ma-steam" d="M120 40 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '1.1s' }} d="M136 44 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '2.1s' }} d="M152 40 c-6 -7 6 -12 0 -20" /></g>
    </>
  ),
  molokhia: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="110" rx="80" ry="78" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="104" r="80" fill="var(--color-accent-500)" />
      <circle cx="100" cy="104" r="72" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="104" r="62" fill="#3e6a2c" />
      <path d="M50 96 C64 80 96 76 120 84 C138 90 150 100 152 112 C138 104 112 96 90 98 C72 100 60 104 50 112Z" fill="#4e7f37" className="ma-shimmer" />
      <g fill="#2f5421"><circle cx="76" cy="118" r="2" /><circle cx="118" cy="124" r="2.2" /><circle cx="96" cy="136" r="1.8" /><circle cx="132" cy="102" r="1.6" /><circle cx="66" cy="102" r="1.6" /></g>
      <g fill="#f2e3b6"><ellipse cx="90" cy="96" rx="3" ry="2" /><ellipse cx="104" cy="110" rx="2.6" ry="1.8" /><ellipse cx="116" cy="94" rx="3" ry="2" /><ellipse cx="84" cy="124" rx="2.6" ry="1.8" /><ellipse cx="124" cy="118" rx="2.4" ry="1.6" /></g>
      <g fill="#c08a3a"><circle cx="96" cy="104" r="1.2" /><circle cx="110" cy="100" r="1.1" /><circle cx="100" cy="120" r="1.2" /></g>
      <ellipse cx="78" cy="82" rx="14" ry="5" fill="#ffffff" opacity=".16" className="ma-glint" />
      </g>
      <g fill="none" stroke="var(--color-neutral-500)" strokeWidth="2.4" strokeLinecap="round"><path className="ma-steam" d="M84 30 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '1.2s' }} d="M100 26 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '2.3s' }} d="M116 30 c-6 -7 6 -12 0 -20" /></g>
    </>
  ),
  ful: (
    <>
      <g className="ma-bob">
      <path d="M136 22 L188 40 L156 84Z" fill="#d9a766" /><path d="M140 28 L180 42 L156 74Z" fill="#e8bf83" />
      <ellipse cx="94" cy="112" rx="72" ry="70" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="92" cy="106" r="70" fill="var(--color-neutral-100)" />
      <circle cx="92" cy="106" r="70" fill="none" stroke="var(--color-accent-2-500)" strokeWidth="5" />
      <circle cx="92" cy="106" r="56" fill="#8a5735" />
      <g fill="#a36a42" stroke="#6e4325" strokeWidth="1"><ellipse cx="70" cy="90" rx="7" ry="5" transform="rotate(-20 70 90)" /><ellipse cx="88" cy="80" rx="7" ry="5" transform="rotate(15 88 80)" /><ellipse cx="110" cy="88" rx="7" ry="5" transform="rotate(-35 110 88)" /><ellipse cx="66" cy="112" rx="7" ry="5" transform="rotate(40 66 112)" /><ellipse cx="114" cy="118" rx="7" ry="5" transform="rotate(10 114 118)" /><ellipse cx="84" cy="132" rx="7" ry="5" transform="rotate(-15 84 132)" /><ellipse cx="104" cy="136" rx="7" ry="5" transform="rotate(30 104 136)" /></g>
      <path d="M76 104 C82 94 104 94 110 104 C112 114 100 120 90 118 C80 117 74 112 76 104Z" fill="#d9b23e" className="ma-shimmer" />
      <g fill="#5f9a3c"><rect x="86" y="100" width="4" height="2.4" rx="1" /><rect x="96" y="108" width="4" height="2.4" rx="1" transform="rotate(30 98 109)" /><rect x="70" y="124" width="4" height="2.4" rx="1" /><rect x="118" y="100" width="4" height="2.4" rx="1" transform="rotate(-30 120 101)" /></g>
      <g fill="#7a3f1c"><circle cx="100" cy="98" r="1" /><circle cx="82" cy="110" r="1" /><circle cx="106" cy="124" r="1" /></g>
      <g><ellipse cx="160" cy="146" rx="20" ry="16" fill="#fffdf8" stroke="var(--color-neutral-300)" strokeWidth="1.5" /><circle cx="160" cy="146" r="9" fill="#f2a62b" /><circle cx="157" cy="143" r="3" fill="#ffd27a" /></g>
      <g><ellipse cx="146" cy="176" rx="18" ry="13" fill="#fffdf8" stroke="var(--color-neutral-300)" strokeWidth="1.5" /><circle cx="146" cy="176" r="8" fill="#f2a62b" /></g>
      <circle cx="84" cy="100" r="4" fill="#fff" opacity=".7" className="ma-glint" />
      </g>
    </>
  ),
  egg_pan: (
    <>
      <rect x="150" y="92" width="48" height="14" rx="7" fill="#2e2926" />
      <ellipse cx="94" cy="106" rx="76" ry="74" fill="var(--color-neutral-900)" opacity=".12" />
      <circle cx="92" cy="100" r="76" fill="#3a3330" />
      <circle cx="92" cy="100" r="66" fill="#c63e2c" />
      <g fill="#a93322"><circle cx="64" cy="76" r="9" /><circle cx="122" cy="132" r="10" /><circle cx="58" cy="122" r="7" /><circle cx="128" cy="78" r="7" /></g>
      <g stroke="#5d8f3a" strokeWidth="4" strokeLinecap="round"><path d="M70 140 L80 134" /><path d="M120 60 L132 64" /><path d="M44 98 L52 90" /></g>
      <g stroke="#e7b23a" strokeWidth="4" strokeLinecap="round"><path d="M138 108 L146 116" /><path d="M100 150 L110 148" /></g>
      <g><path d="M66 82 C58 70 76 60 88 66 C100 72 98 90 86 94 C76 98 68 92 66 82Z" fill="#fff8ec" /><circle cx="80" cy="80" r="9.5" fill="#f1a428" /><circle cx="77" cy="77" r="3.2" fill="#ffd57e" /></g>
      <g><path d="M106 96 C100 84 118 76 128 84 C138 92 134 108 122 110 C112 112 106 106 106 96Z" fill="#fff8ec" /><circle cx="119" cy="96" r="9.5" fill="#f1a428" /><circle cx="116" cy="93" r="3.2" fill="#ffd57e" /></g>
      <g><path d="M70 120 C66 108 84 102 92 110 C100 118 96 132 84 132 C76 132 72 128 70 120Z" fill="#fff8ec" /><circle cx="83" cy="119" r="9" fill="#f1a428" /><circle cx="80" cy="116" r="3" fill="#ffd57e" /></g>
      <g fill="#4f8a35"><circle cx="100" cy="72" r="1.8" /><circle cx="104" cy="126" r="1.6" /><circle cx="60" cy="104" r="1.6" /><circle cx="136" cy="92" r="1.6" /></g>
      <g fill="none" stroke="#ff9a7f" strokeWidth="1.6"><circle className="ma-bubble" cx="54" cy="88" r="4" /><circle className="ma-bubble" style={{ animationDelay: '.9s' }} cx="132" cy="120" r="3.5" /><circle className="ma-bubble" style={{ animationDelay: '1.7s' }} cx="98" cy="144" r="3" /><circle className="ma-bubble" style={{ animationDelay: '1.3s' }} cx="104" cy="60" r="3" /></g>
      <g fill="none" stroke="var(--color-neutral-500)" strokeWidth="2.4" strokeLinecap="round"><path className="ma-steam" d="M76 22 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '1.4s' }} d="M100 18 c-6 -7 6 -12 0 -20" /></g>
    </>
  ),
  fish: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="92" ry="64" fill="var(--color-neutral-900)" opacity=".10" />
      <ellipse cx="100" cy="102" rx="92" ry="64" fill="var(--color-neutral-100)" />
      <ellipse cx="100" cy="102" rx="78" ry="52" fill="none" stroke="var(--color-neutral-300)" strokeWidth="2" />
      <path d="M30 102 C46 74 96 66 134 90 L164 70 L158 102 L164 134 L134 114 C96 138 46 130 30 102Z" fill="#c48d57" />
      <path d="M40 100 C56 82 96 78 128 94 C100 90 64 92 40 100Z" fill="#e0ad72" />
      <path d="M40 106 C60 120 100 124 128 110 C100 116 66 116 40 106Z" fill="#a8723f" />
      <g stroke="#6b3d1c" strokeWidth="3" strokeLinecap="round" opacity=".75"><path d="M64 86 L56 118" /><path d="M84 82 L76 122" /><path d="M104 84 L96 122" /><path d="M122 90 L116 116" /></g>
      <circle cx="44" cy="98" r="4.2" fill="#fffdf8" /><circle cx="43" cy="98" r="2" fill="#2b2420" />
      <g transform="translate(76 136)"><circle r="14" fill="#f2c935" /><circle r="11" fill="#fbe58a" /><g stroke="#f2c935" strokeWidth="1.4"><path d="M0 -11 L0 11" /><path d="M-11 0 L11 0" /><path d="M-8 -8 L8 8" /><path d="M8 -8 L-8 8" /></g></g>
      <g transform="translate(106 142)"><circle r="12" fill="#f2c935" /><circle r="9.5" fill="#fbe58a" /><g stroke="#f2c935" strokeWidth="1.3"><path d="M0 -9 L0 9" /><path d="M-9 0 L9 0" /><path d="M-6.5 -6.5 L6.5 6.5" /><path d="M6.5 -6.5 L-6.5 6.5" /></g></g>
      <g fill="#5f9a3c"><path d="M140 50 C150 44 160 50 158 58 C150 60 142 58 140 50Z" /><path d="M150 140 C160 136 168 142 164 150 C156 150 150 148 150 140Z" /></g>
      </g>
      <path className="ma-glint" d="M70 128 l2 -6 l2 6 l6 2 l-6 2 l-2 6 l-2 -6 l-6 -2Z" fill="#fff6c8" />
      <path className="ma-glint" style={{ animationDelay: '1.4s' }} d="M120 66 l2 -6 l2 6 l6 2 l-6 2 l-2 6 l-2 -6 l-6 -2Z" fill="#fff0d0" />
    </>
  ),
  oats: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="80" ry="78" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="102" r="80" fill="var(--color-accent-2-500)" />
      <circle cx="100" cy="102" r="72" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="102" r="62" fill="#e6d0a2" />
      <g fill="#d6bb85"><ellipse cx="66" cy="90" rx="5" ry="3" transform="rotate(20 66 90)" /><ellipse cx="80" cy="128" rx="5" ry="3" transform="rotate(-30 80 128)" /><ellipse cx="128" cy="126" rx="5" ry="3" transform="rotate(40 128 126)" /><ellipse cx="96" cy="140" rx="5" ry="3" /><ellipse cx="62" cy="112" rx="5" ry="3" transform="rotate(-60 62 112)" /><ellipse cx="138" cy="104" rx="5" ry="3" transform="rotate(70 138 104)" /></g>
      <g><path d="M86 60 C78 62 74 74 82 84 C86 88 92 88 96 84 C104 74 98 60 86 60Z" fill="#d6364a" /><path d="M86 66 C82 68 80 74 84 80" fill="none" stroke="#f17d8a" strokeWidth="2" strokeLinecap="round" /><path d="M80 58 L86 62 L92 58" fill="none" stroke="#5f9a3c" strokeWidth="3" strokeLinecap="round" /><g fill="#ffe4a6"><circle cx="90" cy="70" r=".9" /><circle cx="86" cy="76" r=".9" /><circle cx="92" cy="78" r=".9" /></g></g>
      <g><path d="M112 66 C104 68 102 80 110 88 C114 92 120 92 124 88 C130 78 124 66 112 66Z" fill="#d6364a" /><path d="M106 64 L112 68 L118 64" fill="none" stroke="#5f9a3c" strokeWidth="3" strokeLinecap="round" /><g fill="#ffe4a6"><circle cx="116" cy="76" r=".9" /><circle cx="112" cy="82" r=".9" /></g></g>
      <g><circle cx="110" cy="108" r="12" fill="#f8e7a6" stroke="#e8d17e" strokeWidth="1.5" /><g fill="#c9a95a"><circle cx="110" cy="105" r="1" /><circle cx="107" cy="110" r="1" /><circle cx="113" cy="110" r="1" /></g></g>
      <g><circle cx="86" cy="112" r="12" fill="#f8e7a6" stroke="#e8d17e" strokeWidth="1.5" /><g fill="#c9a95a"><circle cx="86" cy="109" r="1" /><circle cx="83" cy="114" r="1" /><circle cx="89" cy="114" r="1" /></g></g>
      <g><circle cx="98" cy="128" r="11" fill="#f8e7a6" stroke="#e8d17e" strokeWidth="1.5" /></g>
      <g fill="#9b5a2c" opacity=".7"><circle cx="70" cy="100" r=".9" /><circle cx="74" cy="96" r=".9" /><circle cx="130" cy="94" r=".9" /><circle cx="126" cy="140" r=".9" /><circle cx="68" cy="124" r=".9" /></g>
      </g>
      <path className="ma-glint" d="M88 64 l1.6 -4 l1.6 4 l4 1.6 l-4 1.6 l-1.6 4 l-1.6 -4 l-4 -1.6Z" fill="#ffffff" />
      <path className="ma-glint" style={{ animationDelay: '1.8s' }} d="M116 70 l1.6 -4 l1.6 4 l4 1.6 l-4 1.6 l-1.6 4 l-1.6 -4 l-4 -1.6Z" fill="#ffffff" />
    </>
  ),
  yogurt: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="78" ry="76" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="102" r="78" fill="var(--color-accent-500)" />
      <circle cx="100" cy="102" r="70" fill="#fffaf1" />
      <circle cx="100" cy="102" r="60" fill="#fbf8f2" />
      <path d="M100 60 C130 60 142 92 126 112 C112 128 84 124 78 104 C74 90 88 80 102 84 C112 88 114 100 104 104" fill="none" stroke="#ece4d4" strokeWidth="5" strokeLinecap="round" />
      <g transform="translate(124 84)"><circle r="17" fill="#7da33a" /><circle r="14" fill="#b9d86a" /><circle r="5" fill="#f2f0cf" /><g fill="#2b2420"><circle cx="0" cy="-9" r="1.1" /><circle cx="8" cy="-4.5" r="1.1" /><circle cx="8" cy="4.5" r="1.1" /><circle cx="0" cy="9" r="1.1" /><circle cx="-8" cy="4.5" r="1.1" /><circle cx="-8" cy="-4.5" r="1.1" /></g></g>
      <g transform="translate(128 120)"><circle r="14" fill="#7da33a" /><circle r="11.5" fill="#b9d86a" /><circle r="4" fill="#f2f0cf" /><g fill="#2b2420"><circle cx="0" cy="-7.5" r="1" /><circle cx="6.5" cy="3.5" r="1" /><circle cx="-6.5" cy="3.5" r="1" /></g></g>
      <g fill="#b3203a"><circle cx="72" cy="94" r="3.6" /><circle cx="80" cy="88" r="3.6" /><circle cx="78" cy="100" r="3.6" /><circle cx="86" cy="96" r="3.6" /><circle cx="70" cy="108" r="3.6" /><circle cx="84" cy="108" r="3.6" /><circle cx="92" cy="118" r="3.6" /><circle cx="80" cy="120" r="3.6" /><circle cx="100" cy="130" r="3.6" /><circle cx="90" cy="132" r="3.6" /></g>
      <g fill="#ff9fb0" opacity=".9"><circle cx="71" cy="93" r="1.1" /><circle cx="79" cy="87" r="1.1" /><circle cx="85" cy="95" r="1.1" /><circle cx="83" cy="107" r="1.1" /><circle cx="91" cy="117" r="1.1" /><circle cx="99" cy="129" r="1.1" /></g>
      </g>
      <path className="ma-glint" d="M78 82 l1.6 -4 l1.6 4 l4 1.6 l-4 1.6 l-1.6 4 l-1.6 -4 l-4 -1.6Z" fill="#ffffff" />
      <path className="ma-glint" style={{ animationDelay: '1.6s' }} d="M96 126 l1.6 -4 l1.6 4 l4 1.6 l-4 1.6 l-1.6 4 l-1.6 -4 l-4 -1.6Z" fill="#ffffff" />
    </>
  ),
  pasta: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="86" ry="84" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="100" r="86" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="100" r="70" fill="none" stroke="var(--color-neutral-300)" strokeWidth="2" />
      <g fill="none" stroke="#e7c47a" strokeWidth="5" strokeLinecap="round"><path d="M44 100 C50 66 96 54 124 70 C150 86 152 122 126 140 C100 158 58 146 50 118" /><path d="M56 100 C60 76 94 66 118 80 C138 92 138 120 118 132 C98 144 68 134 62 114" /><path d="M68 104 C70 86 96 78 112 90 C126 100 124 118 110 124 C94 130 76 122 74 108" /><path d="M60 132 C80 150 118 150 140 124" /><path d="M46 84 C60 58 110 50 140 76" /></g>
      <path d="M74 94 C78 78 104 74 118 84 C130 94 128 114 112 120 C96 126 74 116 74 94Z" fill="#b6452e" />
      <path d="M82 92 C86 84 102 82 110 88" fill="none" stroke="#d76a4f" strokeWidth="3" strokeLinecap="round" />
      <g fill="#7e2c1b"><circle cx="90" cy="100" r="3" /><circle cx="104" cy="96" r="2.6" /><circle cx="98" cy="110" r="3" /><circle cx="112" cy="106" r="2.4" /><circle cx="86" cy="110" r="2.2" /></g>
      <g fill="#c48a5a"><circle cx="96" cy="92" r="2.6" /><circle cx="108" cy="114" r="2.4" /></g>
      <g className="ma-sway"><path d="M118 62 C128 54 142 58 140 70 C130 74 120 72 118 62Z" fill="#4f8a35" /><path d="M120 64 L136 66" stroke="#3a6a26" strokeWidth="1.2" /></g>
      <g fill="#4f8a35"><circle cx="84" cy="88" r="1.5" /><circle cx="114" cy="98" r="1.4" /></g>
      </g>
      <g fill="none" stroke="var(--color-neutral-500)" strokeWidth="2.4" strokeLinecap="round"><path className="ma-steam" d="M84 30 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '1.2s' }} d="M100 26 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '2.3s' }} d="M116 30 c-6 -7 6 -12 0 -20" /></g>
    </>
  ),
  tagine: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="80" ry="78" fill="var(--color-neutral-900)" opacity=".12" />
      <circle cx="100" cy="102" r="80" fill="#a9512b" />
      <circle cx="100" cy="102" r="70" fill="#c46a3a" />
      <circle cx="100" cy="102" r="60" fill="#8f3b22" />
      <path d="M52 96 C66 80 110 74 140 92 C120 86 84 86 52 104Z" fill="#a84a2c" className="ma-shimmer" />
      <g><rect x="66" y="80" width="22" height="18" rx="7" fill="#6b321e" /><rect x="68" y="82" width="14" height="6" rx="3" fill="#8a4a2e" /></g>
      <g><rect x="108" y="116" width="24" height="18" rx="7" fill="#6b321e" /><rect x="110" y="118" width="15" height="6" rx="3" fill="#8a4a2e" /></g>
      <g><rect x="70" y="118" width="20" height="16" rx="6" fill="#6b321e" /></g>
      <g fill="#6f9a3f" stroke="#4f7a2c" strokeWidth="1.2"><circle cx="104" cy="88" r="8" /><circle cx="124" cy="98" r="7" /><circle cx="92" cy="108" r="7.5" /><circle cx="58" cy="110" r="6.5" /><circle cx="100" cy="134" r="7" /></g>
      <g fill="#cfe2a4"><circle cx="104" cy="88" r="3" /><circle cx="124" cy="98" r="2.6" /><circle cx="92" cy="108" r="2.8" /><circle cx="58" cy="110" r="2.4" /><circle cx="100" cy="134" r="2.6" /></g>
      <g fill="#4f8a35"><circle cx="84" cy="94" r="1.6" /><circle cx="118" cy="112" r="1.5" /></g>
      </g>
      <g fill="none" stroke="var(--color-neutral-500)" strokeWidth="2.4" strokeLinecap="round"><path className="ma-steam" d="M84 28 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '1.2s' }} d="M100 24 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '2.3s' }} d="M116 28 c-6 -7 6 -12 0 -20" /></g>
    </>
  ),
  wrap: (
    <>
      <g className="ma-bob">
      <rect x="16" y="38" width="168" height="124" rx="22" fill="var(--color-neutral-900)" opacity=".12" transform="translate(3 6)" />
      <rect x="16" y="38" width="168" height="124" rx="22" fill="#d9ad74" />
      <g stroke="#c49559" strokeWidth="2" strokeLinecap="round"><path d="M30 60 L170 60" /><path d="M30 100 L170 100" /><path d="M30 140 L170 140" /></g>
      <g transform="rotate(-18 82 98)"><rect x="34" y="78" width="86" height="40" rx="20" fill="#f1d7a1" /><g fill="#c99a5c"><circle cx="56" cy="90" r="2.4" /><circle cx="78" cy="106" r="2" /><circle cx="96" cy="88" r="2.2" /></g><circle cx="120" cy="98" r="20" fill="#f6e2b6" /><circle cx="120" cy="98" r="16" fill="#fff8ec" /><path d="M108 92 C112 86 124 84 130 90 C128 98 118 100 108 92Z" fill="#d48a45" /><path d="M106 102 C112 96 122 98 132 104 C124 112 112 110 106 102Z" fill="#8cc063" /><circle cx="122" cy="98" r="3.5" fill="#d9453a" /></g>
      <g transform="rotate(-18 120 126)"><rect x="104" y="112" width="70" height="34" rx="17" fill="#f1d7a1" /><circle cx="104" cy="129" r="17" fill="#f6e2b6" /><circle cx="104" cy="129" r="13.5" fill="#fff8ec" /><path d="M95 124 C99 119 108 118 112 123 C110 129 102 130 95 124Z" fill="#d48a45" /><path d="M94 133 C99 128 108 130 114 134 C108 140 99 139 94 133Z" fill="#8cc063" /></g>
      <circle cx="160" cy="62" r="14" fill="#fffaf1" /><circle cx="160" cy="62" r="10" fill="#f7f3ea" /><g fill="var(--color-accent-2-500)"><circle cx="157" cy="60" r="1" /><circle cx="162" cy="64" r="1" /></g>
      </g>
      <path className="ma-glint" d="M150 54 l1.6 -4 l1.6 4 l4 1.6 l-4 1.6 l-1.6 4 l-1.6 -4 l-4 -1.6Z" fill="#ffffff" />
    </>
  ),
  toast: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="86" ry="84" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="100" r="86" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="100" r="70" fill="none" stroke="var(--color-neutral-300)" strokeWidth="2" />
      <g transform="rotate(-10 76 96)"><path d="M40 70 C40 56 56 52 66 58 C76 52 96 56 96 70 L96 132 L40 132Z" fill="#a8672f" /><path d="M45 72 C45 62 57 60 66 65 C75 60 91 62 91 72 L91 127 L45 127Z" fill="#d9a865" /><g fill="#c48d4c"><circle cx="56" cy="84" r="1.4" /><circle cx="76" cy="100" r="1.4" /><circle cx="64" cy="116" r="1.4" /></g><g transform="translate(60 96)"><ellipse rx="11" ry="9" fill="#fffdf8" /><circle r="5.5" fill="#f2a62b" /></g><g transform="translate(78 112)"><ellipse rx="11" ry="9" fill="#fffdf8" /><circle r="5.5" fill="#f2a62b" /></g></g>
      <g transform="rotate(12 128 108)"><path d="M104 82 C104 68 120 64 130 70 C140 64 160 68 160 82 L160 144 L104 144Z" fill="#a8672f" /><path d="M109 84 C109 74 121 72 130 77 C139 72 155 74 155 84 L155 139 L109 139Z" fill="#d9a865" /><g><circle cx="122" cy="100" r="9" fill="#6e9f48" /><circle cx="122" cy="100" r="7" fill="#dcebbd" /></g><g><circle cx="140" cy="112" r="9" fill="#6e9f48" /><circle cx="140" cy="112" r="7" fill="#dcebbd" /></g><g><circle cx="124" cy="124" r="9" fill="#6e9f48" /><circle cx="124" cy="124" r="7" fill="#dcebbd" /></g></g>
      <path d="M60 152 L80 142 C84 150 78 158 70 158Z" fill="#d9453a" />
      </g>
      <g fill="none" stroke="var(--color-neutral-500)" strokeWidth="2.2" strokeLinecap="round"><path className="ma-steam" d="M70 34 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '1.5s' }} d="M130 34 c-6 -7 6 -12 0 -20" /></g>
    </>
  ),
  salad: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="80" ry="78" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="102" r="80" fill="var(--color-accent-2-500)" />
      <circle cx="100" cy="102" r="72" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="102" r="62" fill="#e9f0d8" />
      <g className="ma-sway"><path d="M48 92 C52 66 82 56 96 70 C88 84 70 98 48 92Z" fill="#7fb352" /></g>
      <path d="M104 60 C126 52 150 70 146 92 C130 90 112 80 104 60Z" fill="#94c466" />
      <path d="M60 128 C58 108 80 102 92 112 C88 126 76 134 60 128Z" fill="#6ea444" />
      <path d="M130 136 C146 130 156 112 148 100 C134 106 126 120 130 136Z" fill="#88bb5c" />
      <g fill="#d9b8a0" stroke="#bf9a80" strokeWidth="1"><rect x="92" y="84" width="16" height="12" rx="4" /><rect x="104" y="98" width="14" height="11" rx="4" /><rect x="86" y="100" width="13" height="10" rx="4" /></g>
      <g transform="translate(120 124)"><ellipse rx="12" ry="9" fill="#fffdf8" /><circle r="5.5" fill="#f2a62b" /></g>
      <g><circle cx="74" cy="78" r="7" fill="#d9453a" /><circle cx="72" cy="76" r="2" fill="#f08a7d" /></g>
      <g><circle cx="134" cy="80" r="6" fill="#d9453a" /></g>
      <g><circle cx="80" cy="118" r="8" fill="#6e9f48" /><circle cx="80" cy="118" r="6" fill="#dcebbd" /></g>
      <g fill="#f4ead2"><circle cx="100" cy="122" r="1.4" /><circle cx="104" cy="126" r="1.4" /><circle cx="96" cy="128" r="1.4" /><circle cx="110" cy="118" r="1.4" /></g>
      </g>
      <path className="ma-glint" d="M70 70 l1.6 -4 l1.6 4 l4 1.6 l-4 1.6 l-1.6 4 l-1.6 -4 l-4 -1.6Z" fill="#ffffff" />
    </>
  ),
  soup: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="110" rx="78" ry="76" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="98" cy="104" r="76" fill="var(--color-accent-500)" />
      <circle cx="98" cy="104" r="68" fill="var(--color-neutral-100)" />
      <circle cx="98" cy="104" r="58" fill="#e08a2e" />
      <path d="M56 100 C70 82 112 80 136 96 C116 92 82 92 56 106Z" fill="#eda24a" className="ma-shimmer" />
      <path d="M82 112 C92 104 108 106 112 116" fill="none" stroke="#f6c27a" strokeWidth="3" strokeLinecap="round" />
      <g fill="#8a4a1c"><circle cx="90" cy="96" r="1.2" /><circle cx="106" cy="100" r="1.2" /><circle cx="96" cy="120" r="1.2" /><circle cx="116" cy="112" r="1.2" /><circle cx="78" cy="108" r="1.2" /></g>
      <g fill="#4f8a35"><rect x="100" y="88" width="4" height="2.4" rx="1" /><rect x="84" y="122" width="4" height="2.4" rx="1" /></g>
      <g transform="translate(160 156)"><path d="M-20 0 A20 20 0 0 1 20 0Z" fill="#f2c935" /><path d="M-16 0 A16 16 0 0 1 16 0Z" fill="#fbe58a" /><g stroke="#f2c935" strokeWidth="1.4"><path d="M0 0 L0 -16" /><path d="M0 0 L-11 -11" /><path d="M0 0 L11 -11" /></g></g>
      </g>
      <g fill="none" stroke="var(--color-neutral-500)" strokeWidth="2.4" strokeLinecap="round"><path className="ma-steam" d="M82 28 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '1.2s' }} d="M98 24 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '2.3s' }} d="M114 28 c-6 -7 6 -12 0 -20" /></g>
    </>
  ),
  stuffed: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="86" ry="84" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="100" r="86" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="100" r="70" fill="#f3d9c6" />
      <g fill="#6a8f3a" stroke="#4f7a2c" strokeWidth="1.2"><rect x="44" y="62" width="40" height="17" rx="8.5" /><rect x="44" y="84" width="40" height="17" rx="8.5" /><rect x="44" y="106" width="40" height="17" rx="8.5" /><rect x="48" y="128" width="36" height="16" rx="8" /></g>
      <g stroke="#8db45c" strokeWidth="1.2"><path d="M50 70 L78 70" /><path d="M50 92 L78 92" /><path d="M50 114 L78 114" /><path d="M54 136 L78 136" /></g>
      <g><circle cx="114" cy="72" r="15" fill="#8db84f" /><circle cx="114" cy="72" r="10" fill="#f6efdf" /><g fill="#d9453a"><circle cx="112" cy="70" r="1.6" /><circle cx="117" cy="74" r="1.4" /></g></g>
      <g><circle cx="140" cy="98" r="15" fill="#8db84f" /><circle cx="140" cy="98" r="10" fill="#f6efdf" /><g fill="#d9453a"><circle cx="138" cy="96" r="1.6" /></g></g>
      <g><circle cx="110" cy="108" r="15" fill="#8db84f" /><circle cx="110" cy="108" r="10" fill="#f6efdf" /><g fill="#4f8a35"><circle cx="112" cy="106" r="1.4" /></g></g>
      <g><circle cx="128" cy="134" r="14" fill="#8db84f" /><circle cx="128" cy="134" r="9.5" fill="#f6efdf" /></g>
      <path d="M150 66 C158 70 160 80 154 84" fill="none" stroke="#f2c935" strokeWidth="5" strokeLinecap="round" />
      </g>
      <g fill="none" stroke="var(--color-neutral-500)" strokeWidth="2.4" strokeLinecap="round"><path className="ma-steam" d="M84 30 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '1.4s' }} d="M116 30 c-6 -7 6 -12 0 -20" /></g>
    </>
  ),
  eggs: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="86" ry="84" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="100" r="86" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="100" r="70" fill="none" stroke="var(--color-neutral-300)" strokeWidth="2" />
      <path d="M40 110 A46 46 0 0 1 124 76 L40 110Z" fill="#f4c64a" />
      <path d="M48 104 A38 38 0 0 1 116 78" fill="none" stroke="#f8d978" strokeWidth="5" strokeLinecap="round" />
      <g fill="#8a6a3a"><circle cx="66" cy="92" r="3.2" /><circle cx="84" cy="84" r="3" /><circle cx="100" cy="84" r="2.6" /></g>
      <g fill="#5f9a3c"><rect x="74" y="96" width="4" height="2.4" rx="1" /><rect x="94" y="94" width="4" height="2.4" rx="1" /></g>
      <g transform="translate(130 116)"><ellipse rx="16" ry="13" fill="#fffdf8" stroke="var(--color-neutral-300)" strokeWidth="1.5" /><circle r="7.5" fill="#f2a62b" /><circle cx="-2.5" cy="-2.5" r="2.4" fill="#ffd27a" /></g>
      <g transform="translate(106 144)"><ellipse rx="16" ry="13" fill="#fffdf8" stroke="var(--color-neutral-300)" strokeWidth="1.5" /><circle r="7.5" fill="#f2a62b" /></g>
      <g><circle cx="62" cy="136" r="10" fill="#6e9f48" /><circle cx="62" cy="136" r="7.5" fill="#dcebbd" /></g>
      <g><circle cx="80" cy="150" r="9" fill="#6e9f48" /><circle cx="80" cy="150" r="6.8" fill="#dcebbd" /></g>
      <path d="M140 74 L160 64 C164 74 156 84 146 82Z" fill="#d9453a" />
      </g>
      <path className="ma-glint" d="M126 110 l1.6 -4 l1.6 4 l4 1.6 l-4 1.6 l-1.6 4 l-1.6 -4 l-4 -1.6Z" fill="#ffffff" />
    </>
  ),
  pancakes: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="86" ry="84" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="100" r="86" fill="var(--color-neutral-100)" />
      <circle cx="104" cy="104" r="60" fill="#b87a3a" />
      <circle cx="100" cy="100" r="60" fill="#d99b55" />
      <circle cx="100" cy="100" r="50" fill="#e4ad68" />
      <path d="M70 86 C84 74 116 74 130 88 C118 96 108 84 96 96 C86 104 78 92 70 86Z" fill="#5a3320" className="ma-shimmer" />
      <g><path d="M78 112 C72 114 70 124 76 130 C80 134 86 134 88 130 C94 122 88 110 78 112Z" fill="#d6364a" /><path d="M74 110 L80 114 L86 110" fill="none" stroke="#5f9a3c" strokeWidth="2.6" strokeLinecap="round" /></g>
      <g><path d="M116 108 C110 110 108 120 114 126 C118 130 124 130 126 126 C132 118 126 106 116 108Z" fill="#d6364a" /><path d="M112 106 L118 110 L124 106" fill="none" stroke="#5f9a3c" strokeWidth="2.6" strokeLinecap="round" /></g>
      <g><path d="M98 124 C92 126 90 134 95 139 C99 142 104 142 106 139 C111 132 106 122 98 124Z" fill="#d6364a" /></g>
      <g fill="#ffe4a6"><circle cx="80" cy="122" r=".9" /><circle cx="118" cy="118" r=".9" /><circle cx="99" cy="132" r=".9" /></g>
      </g>
      <path className="ma-glint" d="M88 82 l1.6 -4 l1.6 4 l4 1.6 l-4 1.6 l-1.6 4 l-1.6 -4 l-4 -1.6Z" fill="#ffffff" />
      <g fill="none" stroke="var(--color-neutral-500)" strokeWidth="2.2" strokeLinecap="round"><path className="ma-steam" d="M100 30 c-6 -7 6 -12 0 -20" /></g>
    </>
  ),
  steak: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="86" ry="84" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="100" r="86" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="100" r="70" fill="none" stroke="var(--color-neutral-300)" strokeWidth="2" />
      <path d="M52 82 C50 62 78 52 100 58 C118 62 124 80 114 94 C104 108 78 110 64 104 C56 100 53 92 52 82Z" fill="#7a3a22" />
      <path d="M58 80 C58 66 80 60 98 64 C112 68 116 80 108 90 C98 100 78 102 68 98 C62 94 58 88 58 80Z" fill="#94492b" />
      <g stroke="#4a2414" strokeWidth="3" strokeLinecap="round" opacity=".8"><path d="M68 70 L84 92" /><path d="M82 64 L100 90" /><path d="M96 64 L108 82" /></g>
      <g fill="#e9b25a" stroke="#c98a36" strokeWidth="1.2"><path d="M118 108 L150 96 C156 104 152 114 140 118 C130 120 122 116 118 108Z" /><path d="M112 128 L146 124 C148 134 140 142 128 142 C120 141 114 136 112 128Z" /><path d="M124 78 L152 70 C158 78 154 88 144 90 C136 92 128 88 124 78Z" /></g>
      <g stroke="#5f9a3c" strokeWidth="4.5" strokeLinecap="round"><path d="M54 124 L84 116" /><path d="M56 134 L88 128" /><path d="M60 144 L90 140" /></g>
      <g fill="#4f8a35"><circle cx="96" cy="146" r="6" /><circle cx="102" cy="140" r="5" /><circle cx="104" cy="150" r="5" /></g>
      </g>
      <g fill="none" stroke="var(--color-neutral-500)" strokeWidth="2.4" strokeLinecap="round"><path className="ma-steam" d="M70 32 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '1.2s' }} d="M88 28 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '2.2s' }} d="M106 32 c-6 -7 6 -12 0 -20" /></g>
    </>
  ),
  shrimp: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="86" ry="84" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="100" r="86" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="100" r="70" fill="none" stroke="var(--color-neutral-300)" strokeWidth="2" />
      <path d="M44 112 C42 92 62 84 78 92 C90 98 90 118 76 128 C62 136 46 128 44 112Z" fill="#f6efdf" />
      <g fill="none" stroke="#ee8a5c" strokeWidth="10" strokeLinecap="round"><path d="M98 66 C120 60 130 80 116 90" /><path d="M124 104 C146 100 152 122 136 130" /><path d="M96 120 C112 116 120 134 106 142" /></g>
      <g fill="none" stroke="#f7b48c" strokeWidth="3" strokeLinecap="round"><path d="M100 64 C116 60 124 72 118 82" /><path d="M126 102 C142 100 146 114 140 122" /><path d="M98 118 C110 116 116 128 110 136" /></g>
      <g stroke="#c95f35" strokeWidth="1.4"><path d="M112 62 L112 70" /><path d="M120 70 L114 74" /><path d="M138 100 L138 108" /><path d="M146 110 L140 113" /></g>
      <g stroke="#5d8f3a" strokeWidth="4" strokeLinecap="round"><path d="M138 70 L150 80" /><path d="M82 140 L92 148" /></g>
      <g stroke="#e7b23a" strokeWidth="4" strokeLinecap="round"><path d="M150 140 L156 130" /></g>
      <g fill="#f2e3b6"><circle cx="128" cy="90" r="1.8" /><circle cx="118" cy="110" r="1.8" /></g>
      <g fill="#4f8a35"><circle cx="104" cy="96" r="1.5" /><circle cx="140" cy="118" r="1.4" /></g>
      </g>
      <path className="ma-glint" d="M118 58 l2 -6 l2 6 l6 2 l-6 2 l-2 6 l-2 -6 l-6 -2Z" fill="#fff0d0" />
      <path className="ma-glint" style={{ animationDelay: '1.5s' }} d="M142 128 l2 -6 l2 6 l6 2 l-6 2 l-2 6 l-2 -6 l-6 -2Z" fill="#fff0d0" />
    </>
  ),
  pizza: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="84" ry="82" fill="var(--color-neutral-900)" opacity=".12" />
      <circle cx="100" cy="100" r="82" fill="#b5834c" />
      <circle cx="100" cy="100" r="74" fill="#cf9a5a" />
      <circle cx="100" cy="100" r="64" fill="#c8402f" />
      <g fill="#fff3d6"><circle cx="76" cy="80" r="11" /><circle cx="120" cy="74" r="10" /><circle cx="132" cy="114" r="11" /><circle cx="90" cy="124" r="12" /><circle cx="104" cy="100" r="9" /></g>
      <g fill="#d48a45"><rect x="62" y="98" width="14" height="9" rx="4" /><rect x="110" y="132" width="14" height="9" rx="4" /><rect x="138" y="86" width="12" height="8" rx="4" /></g>
      <g fill="#5d9a3a"><path d="M84 96 C90 88 100 90 98 98 C92 100 86 100 84 96Z" /><path d="M114 92 C122 86 130 90 126 98 C120 98 116 96 114 92Z" /><path d="M104 140 C110 134 120 138 116 144 C110 146 106 144 104 140Z" /><path d="M64 120 C70 114 78 118 74 124 C70 126 66 124 64 120Z" /></g>
      <g stroke="#8a5a2c" strokeWidth="1.5" opacity=".5"><path d="M100 26 L100 174" /><path d="M26 100 L174 100" /></g>
      </g>
      <g fill="none" stroke="var(--color-neutral-500)" strokeWidth="2.4" strokeLinecap="round"><path className="ma-steam" d="M84 26 c-6 -7 6 -12 0 -20" /><path className="ma-steam" style={{ animationDelay: '1.3s' }} d="M116 26 c-6 -7 6 -12 0 -20" /></g>
    </>
  ),
  fruit_nuts: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="86" ry="84" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="100" r="86" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="100" r="70" fill="none" stroke="var(--color-neutral-300)" strokeWidth="2" />
      <g transform="translate(74 82)"><path d="M0 -30 C20 -32 32 -14 28 6 C24 26 6 32 0 28 C-6 32 -24 26 -28 6 C-32 -14 -20 -32 0 -30Z" fill="#c8323d" /><path d="M0 -24 C14 -24 22 -10 20 4 C18 18 6 24 0 20 C-6 24 -18 18 -20 4 C-22 -10 -14 -24 0 -24Z" fill="#f7ebcf" /><g fill="#5a3320"><ellipse cx="-4" cy="-2" rx="2" ry="3.4" /><ellipse cx="4" cy="-2" rx="2" ry="3.4" /></g><path d="M0 -30 L2 -40" stroke="#6b4a2a" strokeWidth="3" strokeLinecap="round" /><path d="M3 -38 C12 -44 18 -38 14 -34 C9 -32 5 -34 3 -38Z" fill="#5f9a3c" /></g>
      <g transform="translate(132 76)"><circle r="18" fill="#7da33a" /><circle r="15" fill="#b9d86a" /><circle r="5" fill="#f2f0cf" /><g fill="#2b2420"><circle cx="0" cy="-10" r="1.1" /><circle cx="8.6" cy="-5" r="1.1" /><circle cx="8.6" cy="5" r="1.1" /><circle cx="0" cy="10" r="1.1" /><circle cx="-8.6" cy="5" r="1.1" /><circle cx="-8.6" cy="-5" r="1.1" /></g></g>
      <g fill="#b9783e" stroke="#94592a" strokeWidth="1"><path d="M96 124 C104 118 112 124 106 134 C102 138 94 132 96 124Z" /><path d="M112 132 C120 126 128 132 122 142 C118 146 110 140 112 132Z" /><path d="M84 138 C92 132 100 138 94 148 C90 152 82 146 84 138Z" /><path d="M126 116 C134 110 142 116 136 126 C132 130 124 124 126 116Z" /></g>
      <g fill="#a77a4a" stroke="#7c5530" strokeWidth="1"><path d="M140 136 C140 126 154 124 158 132 C162 140 154 148 146 146 C142 144 140 140 140 136Z" /><path d="M62 128 C62 118 76 116 80 124 C84 132 76 140 68 138 C64 136 62 132 62 128Z" /></g>
      <g stroke="#7c5530" strokeWidth="1"><path d="M144 130 C148 134 152 132 154 138" /><path d="M66 122 C70 126 74 124 76 130" /></g>
      </g>
      <path className="ma-glint" d="M60 64 l1.6 -4 l1.6 4 l4 1.6 l-4 1.6 l-1.6 4 l-1.6 -4 l-4 -1.6Z" fill="#ffffff" />
      <path className="ma-glint" style={{ animationDelay: '1.7s' }} d="M138 64 l1.6 -4 l1.6 4 l4 1.6 l-4 1.6 l-1.6 4 l-1.6 -4 l-4 -1.6Z" fill="#ffffff" />
    </>
  ),
  shake: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="66" ry="64" fill="var(--color-neutral-900)" opacity=".12" />
      <circle cx="100" cy="102" r="66" fill="#e8eef0" />
      <circle cx="100" cy="102" r="60" fill="#fdfbf7" />
      <circle cx="100" cy="102" r="54" fill="#e6cfa8" />
      <path d="M60 96 C72 80 112 76 136 94 C118 90 86 90 60 102Z" fill="#f1e2c4" className="ma-shimmer" />
      <g fill="#cdb084"><circle cx="82" cy="110" r="1.4" /><circle cx="112" cy="120" r="1.4" /><circle cx="96" cy="128" r="1.4" /><circle cx="120" cy="104" r="1.4" /></g>
      <circle cx="118" cy="84" r="8" fill="#d9453a" /><circle cx="118" cy="84" r="4.5" fill="#fdfbf7" />
      <g transform="translate(146 58)"><circle r="16" fill="#f8e7a6" stroke="#e8d17e" strokeWidth="1.5" /><g fill="#c9a95a"><circle cx="0" cy="-4" r="1.1" /><circle cx="-3.5" cy="2" r="1.1" /><circle cx="3.5" cy="2" r="1.1" /></g></g>
      <g fill="none" stroke="#ffffff" strokeWidth="1.6"><circle className="ma-bubble" cx="84" cy="96" r="3.5" /><circle className="ma-bubble" style={{ animationDelay: '.8s' }} cx="104" cy="116" r="3" /><circle className="ma-bubble" style={{ animationDelay: '1.6s' }} cx="90" cy="124" r="2.6" /></g>
      </g>
    </>
  ),
  rice_cakes: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="86" ry="84" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="100" r="86" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="100" r="70" fill="none" stroke="var(--color-neutral-300)" strokeWidth="2" />
      <g transform="translate(72 84)"><circle r="32" fill="#e8d3a6" /><circle r="28" fill="#f1e1bd" /><g fill="#d9c08f"><circle cx="-14" cy="-10" r="2.2" /><circle cx="12" cy="-16" r="2.2" /><circle cx="18" cy="10" r="2.2" /><circle cx="-16" cy="14" r="2.2" /></g><path d="M-16 -2 C-12 -14 10 -16 16 -4 C20 8 4 16 -6 12 C-14 10 -18 6 -16 -2Z" fill="#fbf8f2" /><g fill="var(--color-accent-2-500)"><circle cx="-4" cy="0" r="1" /><circle cx="6" cy="-4" r="1" /></g></g>
      <g transform="translate(128 124)"><circle r="32" fill="#e8d3a6" /><circle r="28" fill="#f1e1bd" /><g fill="#d9c08f"><circle cx="-14" cy="-12" r="2.2" /><circle cx="16" cy="12" r="2.2" /></g><path d="M-16 0 C-12 -12 10 -14 16 -2 C18 10 2 16 -6 12 C-14 10 -18 6 -16 0Z" fill="#d9b8a0" /><g fill="#bf9a80"><circle cx="-6" cy="0" r="2" /><circle cx="4" cy="4" r="2" /></g></g>
      <g><circle cx="140" cy="70" r="12" fill="#6e9f48" /><circle cx="140" cy="70" r="9.5" fill="#dcebbd" /></g>
      <g><circle cx="64" cy="140" r="10" fill="#6e9f48" /><circle cx="64" cy="140" r="7.5" fill="#dcebbd" /></g>
      </g>
      <path className="ma-glint" d="M64 76 l1.6 -4 l1.6 4 l4 1.6 l-4 1.6 l-1.6 4 l-1.6 -4 l-4 -1.6Z" fill="#ffffff" />
    </>
  ),
  sambousek: (
    <>
      <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="86" ry="84" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="100" r="86" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="100" r="70" fill="none" stroke="var(--color-neutral-300)" strokeWidth="2" />
      <g><path d="M44 112 L100 56 L104 120Z" fill="#d99a52" /><path d="M52 110 L98 64 L100 114Z" fill="#e8b46e" /><g stroke="#b97a3a" strokeWidth="2" strokeLinecap="round"><path d="M50 108 L54 104" /><path d="M60 98 L64 94" /><path d="M70 88 L74 84" /><path d="M80 78 L84 74" /><path d="M90 68 L94 64" /></g></g>
      <g><path d="M96 132 L156 84 L156 144Z" fill="#d99a52" /><path d="M106 130 L150 94 L150 138Z" fill="#e8b46e" /><g stroke="#b97a3a" strokeWidth="2" strokeLinecap="round"><path d="M104 128 L108 124" /><path d="M116 118 L120 114" /><path d="M128 108 L132 104" /><path d="M140 98 L144 94" /></g></g>
      <g fill="#c98a46"><circle cx="82" cy="96" r="1.6" /><circle cx="136" cy="124" r="1.6" /></g>
      <path d="M60 140 L84 130 C88 140 80 150 70 150Z" fill="#d9453a" />
      <g><circle cx="140" cy="62" r="10" fill="#6e9f48" /><circle cx="140" cy="62" r="7.5" fill="#dcebbd" /></g>
      </g>
      <path className="ma-glint" d="M98 74 l1.6 -4 l1.6 4 l4 1.6 l-4 1.6 l-1.6 4 l-1.6 -4 l-4 -1.6Z" fill="#fff6c8" />
      <g fill="none" stroke="var(--color-neutral-500)" strokeWidth="2.2" strokeLinecap="round"><path className="ma-steam" d="M110 30 c-6 -7 6 -12 0 -20" /></g>
    </>
  ),
};

/** Every dish family, in drawing order (used by the development-only /dev/meal-art page). */
export const MEAL_FAMILIES = Object.keys(ART) as MealFamily[];

/** A flat illustration of the meal's dish family. Decorative (the name sits next to it), so hidden from screen readers.
 *  Animates gently (see .ma-* in index.css) unless the person prefers reduced motion. A meal without a family gets the plain plate. */
export function MealArt({ kind, className }: { kind?: MealFamily; className?: string }) {
  const k = kind && kind in ART ? kind : undefined;
  return (
    <svg viewBox="0 0 200 200" aria-hidden="true" focusable="false" className={cn('block h-full w-full', className)} data-meal-art={k ?? 'plate'}>
      {k ? ART[k] : <Plate />}
    </svg>
  );
}

function Plate() {
  return (
    <g className="ma-bob">
      <ellipse cx="102" cy="108" rx="86" ry="84" fill="var(--color-neutral-900)" opacity=".10" />
      <circle cx="100" cy="100" r="86" fill="var(--color-neutral-100)" />
      <circle cx="100" cy="100" r="70" fill="none" stroke="var(--color-neutral-300)" strokeWidth="2" />
    </g>
  );
}
