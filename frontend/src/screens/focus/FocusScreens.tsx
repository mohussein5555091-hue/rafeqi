import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Crosshair } from 'lucide-react';
import { AppShell, Button, Card, Icon, Kicker, LinkButton, QueryView, cn, useToast } from '@/components';
import { useI18n } from '@/i18n';
import { api, ApiError } from '@/data/api';
import { useQuery } from '@/data/useQuery';
import type { FocusMuscle, FocusState } from '@/types';

/** Home: the active focus (small), or the end-of-block suggestion once it has run 6+ weeks. Nothing when there's no focus. */
export function FocusCard() {
  const q = useQuery(() => api.getFocus().catch(() => null));
  const [override, setOverride] = useState<FocusState | null>();
  const f = override ?? q.data;
  if (!f || !f.muscle || f.status === 'off') return null;
  return <FocusBody f={f} onChange={setOverride} />;
}

function FocusBody({ f, onChange }: { f: FocusState; onChange: (f: FocusState) => void }) {
  const { t, num } = useI18n();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const muscle = t(`focus.muscles.${f.muscle}`);
  const set = async (m: FocusMuscle | null) => {
    setBusy(true);
    try {
      onChange(await api.setFocus(m));
      toast({ message: m ? t('focus.saved', { muscle: t(`focus.muscles.${m}`) }) : t('focus.cleared'), tone: 'success' });
    } catch { toast({ message: t('focus.failed'), tone: 'error' }); }
    finally { setBusy(false); }
  };
  const done = f.status === 'suggestEnd' || f.status === 'ended';
  return (
    <Card tone={done ? 'attn' : 'surface'} data-testid="focus-card" className="lg:flex-row lg:items-center">
      <div className="flex flex-1 items-center gap-3">
        <span className="grid h-tap w-tap shrink-0 place-items-center rounded-full bg-accent-100 text-accent-800"><Icon as={Crosshair} /></span>
        <div className="leading-snug">
          <Kicker>{t('focus.title')}</Kicker>
          {f.status === 'suggestEnd' && <><strong className="block">{t('focus.card.suggestTitle', { n: num(f.weeksDone), muscle })}</strong><span className="text-[13px]">{t('focus.card.suggestBody')}</span></>}
          {f.status === 'ended' && <><strong className="block">{t('focus.card.endedTitle', { muscle })}</strong><span className="text-[13px]">{t('focus.card.endedBody')}</span></>}
          {(f.status === 'active' || f.status === 'paused' || f.status === 'refused') && (
            <><strong className="block">{t('focus.card.title', { muscle })}</strong>
              <span className="text-[13px]">{f.status === 'active' ? t('focus.card.week', { n: num(f.weeksDone + 1), max: num(f.blockWeeks.max) }) : f.status === 'paused' ? t('focus.card.paused') : t('focus.card.refused')}</span></>
          )}
        </div>
      </div>
      {done ? (
        <div className="flex flex-wrap gap-2">
          {f.status === 'suggestEnd' && <Button disabled={busy} onClick={() => set(f.muscle)}>{t('focus.card.keep', { muscle })}</Button>}
          <LinkButton to="/profile/focus" variant="secondary">{t('focus.card.change')}</LinkButton>
          <Button variant="secondary" disabled={busy} onClick={() => set(null)}>{t('focus.card.normal')}</Button>
        </div>
      ) : <Link to="/profile/focus" className="text-[13px] font-semibold">{t('focus.card.view')}</Link>}
    </Card>
  );
}

/** Profile → Muscle focus: pick one muscle (a muscle that can't be chosen says why), or stop the focus. */
export function ProfileFocus() {
  const { t, l, num } = useI18n();
  const nav = useNavigate();
  const toast = useToast();
  const q = useQuery(() => api.getFocus());
  const [pick, setPick] = useState<FocusMuscle>();
  const [busy, setBusy] = useState(false);
  const save = async (m: FocusMuscle | null) => {
    setBusy(true);
    try {
      await api.setFocus(m);
      toast({ message: m ? t('focus.saved', { muscle: t(`focus.muscles.${m}`) }) : t('focus.cleared'), tone: 'success' });
      nav('/profile');
    } catch (e) {
      const detail = e instanceof ApiError ? (e.detail as { message?: { en: string; ar: string } } | undefined) : undefined;
      toast({ message: detail?.message ? l(detail.message) : t('focus.failed'), tone: 'error' });
    } finally { setBusy(false); }
  };
  return (
    <AppShell back hideTabs title={t('focus.title')}>
      <QueryView query={q}>
        {(f) => {
          const chosen = pick ?? undefined;
          return (
            <div className="flex max-w-md flex-col gap-4">
              <p className="m-0 text-[14.5px] text-neutral-800">{t('focus.intro')}</p>
              <span className="text-[13px] text-neutral-700">{t('focus.who')}</span>
              {f.muscle && <Card tone="accent" className="gap-1" data-testid="focus-current"><strong>{t('focus.current', { muscle: t(`focus.muscles.${f.muscle}`), n: num(f.weeksDone + 1), max: num(f.blockWeeks.max) })}</strong>{f.why && <span className="text-[13px]">{l(f.why)}</span>}</Card>}
              <h2 className="m-0 px-1.5 text-xs font-bold uppercase tracking-[.08em] rtl:normal-case">{t('focus.pick')}</h2>
              <ul className="m-0 flex list-none flex-col overflow-hidden rounded-lg bg-surface p-0" data-testid="focus-list">
                {f.options.map((o) => (
                  <li key={o.id} className="border-b border-divider">
                    <button type="button" aria-pressed={chosen === o.id} disabled={!!o.refused} onClick={() => setPick(o.id)}
                      className={cn('flex min-h-14 w-full flex-col items-start justify-center gap-0.5 px-4 py-2 text-start', chosen === o.id && 'bg-accent-100 font-bold text-accent-800', o.refused ? 'opacity-70' : 'hover:bg-neutral-300')}>
                      <span className="text-[14.5px]">{t(`focus.muscles.${o.id}`)}</span>
                      {o.why && <span className="text-[12.5px] font-normal text-neutral-700">{l(o.why)}</span>}
                    </button>
                  </li>
                ))}
              </ul>
              <Button size="lg" disabled={busy || !chosen} onClick={() => chosen && save(chosen)}>{chosen ? t('focus.start', { muscle: t(`focus.muscles.${chosen}`) }) : t('focus.pick')}</Button>
              {f.muscle && <Button variant="secondary" size="lg" disabled={busy} onClick={() => save(null)}>{t('focus.stop')}</Button>}
            </div>
          );
        }}
      </QueryView>
    </AppShell>
  );
}
