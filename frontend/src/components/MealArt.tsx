import type { CSSProperties, ReactNode } from 'react';
import { cn } from './Button';
import type { MealFamily } from '@/types';

/** The drawings this file has. Until the 23 family drawings replace them, each family uses the closest one. */
type MealVisual = 'chicken' | 'meat' | 'fish' | 'eggs' | 'beans' | 'dairy' | 'rice_pasta' | 'bread' | 'veg' | 'oats' | 'soup' | 'sweet' | 'plate';
const FAMILY_ART: Record<MealFamily, MealVisual> = {
  chicken_rice: 'chicken', molokhia: 'soup', ful: 'beans', egg_pan: 'eggs', fish: 'fish', oats: 'oats', yogurt: 'dairy', pasta: 'rice_pasta',
  tagine: 'meat', wrap: 'bread', toast: 'bread', salad: 'veg', soup: 'soup', stuffed: 'veg', eggs: 'eggs', pancakes: 'sweet', steak: 'meat',
  shrimp: 'fish', pizza: 'bread', fruit_nuts: 'sweet', shake: 'dairy', rice_cakes: 'bread', sambousek: 'bread',
};

// Only the app's colour tokens, so the art follows light and dark mode.
const C = {
  plate: 'var(--color-neutral-100)', rim: 'var(--color-neutral-400)', shade: 'var(--color-neutral-300)', cream: 'var(--color-neutral-200)', ink: 'var(--color-neutral-700)',
  t1: 'var(--color-accent-400)', t2: 'var(--color-accent-600)', t3: 'var(--color-accent-300)', t4: 'var(--color-accent-100)',
  s1: 'var(--color-accent-2-400)', s2: 'var(--color-accent-2-600)', s3: 'var(--color-accent-2-300)',
};
const f = (c: string): CSSProperties => ({ fill: c });
const s = (c: string, w = 2): CSSProperties => ({ fill: 'none', stroke: c, strokeWidth: w, strokeLinecap: 'round', strokeLinejoin: 'round' });
const delay = (n: number): CSSProperties => ({ animationDelay: `${n}s` });

function Steam({ x = 32, y = 26, d = 0 }: { x?: number; y?: number; d?: number }) {
  return <path className="ma-steam" style={{ ...s(C.rim, 2), ...delay(d) }} d={`M${x} ${y} c-3 -3 3 -6 0 -9`} />;
}
function Spark({ x, y, d = 0, r = 3 }: { x: number; y: number; d?: number; r?: number }) {
  return <path className="ma-spark" style={{ ...f(C.t3), ...delay(d) }} d={`M${x} ${y - r} L${x + r / 3} ${y - r / 3} L${x + r} ${y} L${x + r / 3} ${y + r / 3} L${x} ${y + r} L${x - r / 3} ${y + r / 3} L${x - r} ${y} L${x - r / 3} ${y - r / 3} Z`} />;
}
const Plate = () => <><ellipse cx="32" cy="50" rx="26" ry="8" style={f(C.shade)} /><ellipse cx="32" cy="48" rx="26" ry="8" style={f(C.plate)} /><ellipse cx="32" cy="48" rx="19" ry="5.5" style={f(C.cream)} /></>;
const Bowl = () => <path d="M8 36 H56 C56 49 46 56 32 56 C18 56 8 49 8 36 Z" style={f(C.plate)} />;

const art: Record<MealVisual, () => ReactNode> = {
  chicken: () => (<>
    <Plate />
    <g className="ma-bob">
      <path d="M33 34 L47 44" style={s(C.cream, 5)} /><circle cx="47" cy="46" r="3.2" style={f(C.cream)} /><circle cx="50" cy="43" r="3.2" style={f(C.cream)} />
      <ellipse cx="26" cy="27" rx="16" ry="12" transform="rotate(35 26 27)" style={f(C.t1)} />
      <path d="M16 22 C19 15 28 13 34 17" style={s(C.t3, 2.5)} /><path d="M24 33 C28 35 33 34 36 31" style={s(C.t2, 2)} />
    </g>
    <Spark x={50} y={16} d={0.6} />
  </>),
  meat: () => (<>
    <Plate />
    <g className="ma-bob">
      <path d="M12 34 C10 22 22 14 34 16 C48 18 56 26 52 36 C48 44 32 46 22 44 C16 43 13 40 12 34 Z" style={f(C.t2)} />
      <path d="M17 33 C16 25 24 20 33 21 C43 22 49 27 47 34 C44 39 32 40 25 39 C20 38 18 36 17 33 Z" style={f(C.t1)} />
      <circle cx="37" cy="29" r="4.5" style={f(C.cream)} /><circle cx="37" cy="29" r="2" style={f(C.shade)} />
      <path d="M21 30 L29 27 M22 35 L30 32" style={s(C.t2, 1.8)} />
    </g>
    <Steam x={22} y={14} /><Steam x={42} y={12} d={1} />
  </>),
  fish: () => (<>
    <g className="ma-bob">
      <path d="M8 32 C16 18 36 16 46 28 L58 18 L56 32 L58 46 L46 36 C36 48 16 46 8 32 Z" style={f(C.s1)} />
      <path d="M20 22 C26 18 34 19 38 24 C32 22 26 22 20 22 Z" style={f(C.s2)} />
      <path d="M22 34 C30 40 38 38 43 33 C36 36 28 37 22 34 Z" style={f(C.s3)} />
      <path d="M32 24 C34 30 34 34 32 40" style={s(C.s2, 1.6)} /><path d="M38 25 C40 30 40 34 38 39" style={s(C.s2, 1.6)} />
      <circle cx="17" cy="29" r="2.6" style={f(C.plate)} /><circle cx="16.4" cy="29" r="1.2" style={f(C.ink)} />
    </g>
    <circle className="ma-steam" cx="8" cy="22" r="2.2" style={s(C.rim, 1.5)} /><circle className="ma-steam" style={{ ...s(C.rim, 1.5), ...delay(1.2) }} cx="12" cy="14" r="1.6" />
    <path d="M8 54 C16 50 24 58 32 54 C40 50 48 58 56 54" style={s(C.s3, 2)} />
  </>),
  eggs: () => (<>
    <Plate />
    <g className="ma-bob">
      <path d="M12 30 C10 20 22 12 32 14 C44 12 56 20 52 31 C54 40 42 46 32 43 C22 47 12 40 12 30 Z" style={{ ...f(C.plate), stroke: C.shade, strokeWidth: 1.5 }} />
      <circle cx="32" cy="29" r="9" style={f(C.t1)} /><path d="M27 25 C28 22 31 21 34 22" style={s(C.t3, 2)} />
    </g>
    <Spark x={52} y={14} d={0.4} />
  </>),
  beans: () => (<>
    <Bowl />
    <path d="M10 36 C12 22 52 22 54 36 Z" style={f(C.t2)} />
    {[[20, 31], [27, 28], [34, 30], [41, 28], [47, 32], [24, 34], [31, 34], [38, 34], [44, 35]].map(([x, y], i) => <ellipse key={i} cx={x} cy={y} rx="3.4" ry="2.3" transform={`rotate(${i * 40} ${x} ${y})`} style={f(i % 3 ? C.t1 : C.t3)} />)}
    <path d="M30 24 C34 20 40 20 44 22 C40 24 36 27 30 24 Z" style={f(C.s1)} />
    <Steam x={24} y={20} /><Steam x={36} y={18} d={1} />
  </>),
  dairy: () => (<>
    <Plate />
    <g className="ma-bob">
      <path d="M8 40 L22 18 L56 28 L56 40 Z" style={f(C.t3)} /><path d="M8 40 L56 40 L56 46 L8 46 Z" style={f(C.t1)} /><path d="M22 18 L56 28 L56 34 L8 40 Z" style={f(C.t4)} opacity="0.55" />
      <circle cx="26" cy="36" r="3" style={f(C.t1)} /><circle cx="40" cy="35" r="2.2" style={f(C.t1)} /><circle cx="48" cy="32" r="1.8" style={f(C.t1)} /><circle cx="18" cy="43" r="1.8" style={f(C.t3)} />
    </g>
    <Spark x={14} y={16} d={0.8} /><Spark x={52} y={14} d={0} r={2.4} />
  </>),
  rice_pasta: () => (<>
    <Bowl />
    <path d="M12 36 C14 18 50 18 52 36 Z" style={f(C.t3)} />
    <path d="M16 34 C18 24 46 24 48 34" style={s(C.t4, 2)} /><path d="M22 30 C26 26 38 26 42 30" style={s(C.t4, 2)} />
    {[[24, 27, 20], [32, 24, 0], [40, 27, -20], [28, 30, 50], [37, 31, -40]].map(([x, y, r], i) => <ellipse key={i} cx={x} cy={y} rx="2.2" ry="1" transform={`rotate(${r} ${x} ${y})`} style={f(C.cream)} />)}
    <circle cx="41" cy="23" r="2.2" style={f(C.t1)} /><circle cx="25" cy="23" r="2" style={f(C.s1)} />
    <Steam x={25} y={17} /><Steam x={39} y={15} d={1.1} />
  </>),
  bread: () => (<>
    <Plate />
    <g className="ma-bob">
      <path d="M8 34 C6 20 20 14 32 14 C44 14 58 20 56 34 C56 42 52 44 48 44 H16 C12 44 8 42 8 34 Z" style={f(C.t1)} />
      <path d="M12 32 C12 22 22 18 32 18" style={s(C.t3, 2.5)} />
      <path d="M22 20 L28 34 M32 18 L38 34 M42 20 L47 34" style={s(C.t2, 2.5)} />
      <path d="M10 40 H54" style={s(C.t2, 1.5)} />
    </g>
    <Spark x={52} y={12} d={0.3} />
  </>),
  veg: () => (<>
    <Plate />
    <g className="ma-bob">
      <path d="M20 22 C10 18 8 28 14 32 C18 34 24 30 28 26 C26 24 22 22 20 22 Z" style={f(C.s1)} /><path d="M44 20 C54 16 58 26 52 31 C48 34 42 30 38 26 C40 23 42 21 44 20 Z" style={f(C.s2)} />
      <circle cx="32" cy="34" r="14" style={f(C.t2)} /><path d="M21 30 C22 24 28 21 34 21" style={s(C.t1, 3)} />
      <path d="M32 20 C28 16 24 18 22 21 C26 21 28 24 32 24 C32 22 32 21 32 20 Z" style={f(C.s2)} /><path d="M32 20 C36 15 41 17 42 21 C38 21 36 24 32 24" style={f(C.s1)} />
    </g>
    <Spark x={52} y={42} d={0.9} r={2.6} />
  </>),
  oats: () => (<>
    <Bowl />
    <path d="M10 36 C14 24 50 24 54 36 Z" style={f(C.t3)} />
    <circle cx="22" cy="32" r="3.6" style={f(C.t4)} /><circle cx="31" cy="30" r="3.6" style={f(C.t4)} /><circle cx="40" cy="32" r="3.6" style={f(C.t4)} />
    <circle cx="22" cy="32" r="1.4" style={f(C.t1)} /><circle cx="31" cy="30" r="1.4" style={f(C.t1)} /><circle cx="40" cy="32" r="1.4" style={f(C.t1)} />
    <ellipse cx="46" cy="29" rx="3" ry="1.5" transform="rotate(-20 46 29)" style={f(C.s1)} /><ellipse cx="27" cy="35" rx="2.6" ry="1.2" transform="rotate(15 27 35)" style={f(C.s2)} />
    <Steam x={26} y={21} /><Steam x={38} y={19} d={1} />
  </>),
  soup: () => (<>
    <Bowl />
    <ellipse cx="32" cy="36" rx="22" ry="5" style={f(C.t1)} /><ellipse cx="32" cy="35.5" rx="18" ry="3.4" style={f(C.t3)} />
    <circle cx="25" cy="35" r="1.6" style={f(C.s1)} /><circle cx="34" cy="36" r="1.4" style={f(C.t2)} /><circle cx="40" cy="34.5" r="1.5" style={f(C.s2)} />
    <path d="M44 32 L56 14" style={s(C.ink, 2.4)} /><ellipse cx="42" cy="34" rx="4" ry="2.4" transform="rotate(-50 42 34)" style={f(C.cream)} />
    <Steam x={22} y={26} /><Steam x={32} y={24} d={0.9} /><Steam x={42} y={26} d={1.8} />
  </>),
  sweet: () => (<>
    <ellipse cx="32" cy="54" rx="20" ry="3.5" style={f(C.shade)} />
    <g className="ma-bob">
      <path d="M16 34 H48 L44 52 H20 Z" style={f(C.t2)} /><path d="M24 34 L26 52 M32 34 V52 M40 34 L38 52" style={s(C.t1, 2)} />
      <path d="M14 34 C12 24 22 22 24 18 C26 12 38 12 40 18 C44 22 52 24 50 34 Z" style={f(C.t4)} /><path d="M20 30 C26 26 38 26 44 30" style={s(C.t3, 2.4)} />
      <circle cx="32" cy="12" r="3.4" style={f(C.t2)} /><path d="M32 9 C33 6 36 5 38 6" style={s(C.s2, 1.6)} />
    </g>
    <Spark x={52} y={14} d={0.5} /><Spark x={12} y={20} d={1.4} r={2.4} />
  </>),
  plate: () => (<>
    <ellipse cx="32" cy="42" rx="26" ry="9" style={f(C.shade)} /><ellipse cx="32" cy="40" rx="26" ry="9" style={f(C.plate)} /><ellipse cx="32" cy="40" rx="18" ry="5.5" style={f(C.cream)} />
    <path d="M6 14 V26 M10 14 V26 M14 14 V26 M6 26 C6 30 14 30 14 26 M10 30 V54" style={s(C.ink, 2)} /><path d="M54 14 C48 18 48 28 52 32 V54" style={s(C.ink, 2.4)} />
    <path d="M24 38 C28 34 36 34 40 38" style={s(C.t1, 2.4)} />
    <Steam x={28} y={28} /><Steam x={38} y={26} d={1} />
  </>),
};

/** A small flat illustration of the meal's kind. Decorative (the name sits next to it), so hidden from screen readers.
 *  Animates gently (see .ma-* in index.css) unless the person prefers reduced motion. */
export function MealArt({ kind, className }: { kind?: MealFamily; className?: string }) {
  const k = (kind && FAMILY_ART[kind]) || 'plate';
  return (
    <svg viewBox="0 0 64 64" aria-hidden="true" focusable="false" className={cn('block h-full w-full', className)} data-meal-art={kind ?? 'plate'}>
      {art[k]()}
    </svg>
  );
}
