import { Fragment, useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import type { LucideIcon } from 'lucide-react';
import { Flame, Dumbbell, Utensils, Hourglass, ShoppingBasket, ChevronRight, Lock, Trophy, ChevronsLeftRight, Image, Sparkles, User as UserIcon, Target, Bandage, HeartPulse, KeyRound, CalendarDays, ClipboardCheck, LogOut, Pencil, Plus, MessageSquare, Trash2, Wrench, Crosshair, Salad, Footprints } from 'lucide-react';
import {
  AppShell, Badge, Breathing, Button, Card, Checkbox, CitationChip, Disclaimer, EmptyState, ErrorState, Field, Icon, TextInput, parseNumber, LineChart, LinkButton, QueryView, Segmented, StatusBadge, StepList, rollingAverage, cn, useToast,
} from '@/components';
import { useI18n } from '@/i18n';
import { useTheme } from '@/theme';
import { ApiError, api } from '@/data/api';
import { useQuery } from '@/data/useQuery';
import { useSession } from '@/data/session';
import type { ProgramCard, Progress as ProgressData, WeeklyReview as Review } from '@/types';
import { todayIso } from '@/screens/workouts/SessionExtras';
import { WhyPlanLink } from '@/screens/plan/WhyPlan';
import { goalText } from '@/screens/onboarding/Onboarding';
import { useNavigate } from 'react-router-dom';

const MEASURES = ['waist', 'hips', 'chest', 'arm', 'thigh'] as const;
type MeasureKey = (typeof MEASURES)[number];

const changeIcon: Record<Review['changes'][number]['kind'], LucideIcon> = { calories: Flame, exercise: Dumbbell, injury: Bandage, meals: Utensils };

function ReviewWriting({ onDone }: { onDone: () => void }) {
  const { t } = useI18n();
  const steps = ['read', 'compare', 'adjust', 'write'] as const;
  const [n, setN] = useState(0);
  useEffect(() => {
    if (n >= steps.length) { onDone(); return; }
    const id = setTimeout(() => setN(n + 1), 900);
    return () => clearTimeout(id);
  }, [n, onDone, steps.length]);
  return (
    <div className="mx-auto flex w-full max-w-xl flex-col gap-6 py-4">
      <div className="grid h-52 place-items-center"><Breathing size={180} mark={t('brand.mark')} /></div>
      <div><h2 className="m-0 mb-2 text-3xl">{t('review.writingTitle')}</h2><p className="m-0 text-neutral-800">{t('review.writingBody')}</p></div>
      <StepList steps={steps.map((s, i) => ({ label: t(`review.writingSteps.${s}`), state: i < n ? 'done' : i === n ? 'active' : 'todo' }))} />
    </div>
  );
}

/** Weekly review. `?writing=1` shows the 30–90 s wait state after a check-in. */
export function WeeklyReview() {
  const { id = '' } = useParams();
  const [params, setParams] = useSearchParams();
  const { t, l, num, date } = useI18n();
  const q = useQuery(() => api.getReview(id), [id]);
  const writing = params.get('writing') === '1' || q.data?.state === 'pending';
  const title = q.data ? t('review.title', { week: q.data.weekNumber }) : t('nav.reviews');

  return (
    <AppShell back title={title} sub={q.data ? `${date(q.data.start)} – ${date(q.data.end)}` : undefined} actions={q.data && !writing ? <span className="hidden lg:block"><StatusBadge status={q.data.status} /></span> : undefined}>
      {writing ? <ReviewWriting onDone={() => setParams({})} /> : (
        <QueryView query={q}>
          {(r) => r.state === 'failed' ? (
            <ErrorState icon={Hourglass} title={t('review.slowTitle')} body={t('review.slowBody')} onRetry={q.reload} />
          ) : (
            <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_340px]">
              <div className="flex flex-col gap-4">
                <Card tone="sage" className="p-6 lg:flex-row lg:items-center lg:gap-5">
                  <div className="flex flex-1 flex-col gap-2.5"><span className="lg:hidden"><StatusBadge status={r.status} /></span><p className="m-0 text-base leading-relaxed">{l(r.summary)}</p></div>
                  <div className="grid grid-cols-3 gap-2 text-center lg:flex">
                    <div className="rounded-lg bg-bg px-4 py-3"><span className="block font-heading text-2xl" dir="ltr">{r.stats.weightChangeKg > 0 ? '+' : ''}{num(r.stats.weightChangeKg, 1)}</span><span className="text-xs">{t('review.kgWeek')}</span></div>
                    {r.stats.sessionsPlanned > 0 && <div className={cn('rounded-lg px-4 py-3', r.stats.sessionsDone < r.stats.sessionsPlanned ? 'bg-accent-100' : 'bg-bg')}><span className="block font-heading text-2xl">{r.stats.sessionsDone}/{r.stats.sessionsPlanned}</span><span className="text-xs">{t('review.sessions')}</span></div>}
                    {r.stats.pain !== undefined && <div className="rounded-lg bg-bg px-4 py-3"><span className="block font-heading text-2xl">{r.stats.pain}/10</span><span className="text-xs">{t('review.pain')}</span></div>}
                  </div>
                </Card>
                {r.changes.length > 0 && <h2 className="m-0 mt-1 text-xl">{t('review.changed')}</h2>}
                <div className="grid gap-3 lg:grid-cols-2">
                  {r.changes.map((c, i) => (
                    <Card key={i} className="gap-2">
                      <div className="flex items-center gap-2.5"><span className="grid h-9 w-9 place-items-center rounded-full bg-bg"><Icon as={changeIcon[c.kind]} size={18} /></span><span className="text-xs font-bold uppercase tracking-[.06em] text-accent-700 rtl:normal-case">{t(`review.kind.${c.kind}`)}</span></div>
                      <strong className="text-[15.5px] leading-snug">{l(c.what)}</strong>
                      <span className="text-[13.5px] text-neutral-800">{l(c.why)}</span>
                      <div className="mt-auto"><CitationChip source={l(c.citation)} /></div>
                    </Card>
                  ))}
                </div>
              </div>
              <div className="flex flex-col gap-4">
                {r.focus.length > 0 && (
                  <Card tone="accent"><h2 className="m-0 text-xl">{t('review.focus')}</h2>
                    <ol className="m-0 flex list-none flex-col gap-2.5 p-0">{r.focus.map((f, i) => (
                      <li key={i} className="flex gap-3 text-[14.5px]"><span className="grid h-[26px] w-[26px] shrink-0 place-items-center rounded-full bg-accent text-[13px] font-bold text-on-accent">{i + 1}</span>{l(f)}</li>
                    ))}</ol>
                  </Card>
                )}
                {r.groceryUpdate && (
                  <Link to="/groceries" className="flex min-h-[60px] items-center gap-3 rounded-pill bg-surface py-2 pe-4 ps-2 text-ink no-underline hover:bg-neutral-300 hover:text-ink">
                    <span className="grid h-tap w-tap place-items-center rounded-full bg-sage-600 text-bg"><Icon as={ShoppingBasket} /></span>
                    <span className="flex-1 leading-tight"><strong className="block">{t('review.grocery')}</strong><span className="text-[12.5px] text-neutral-700">{l(r.groceryUpdate.note)}</span></span>
                    <Icon as={ChevronRight} flip />
                  </Link>
                )}
                <LinkButton to="/reviews" variant="secondary">{t('review.past')}</LinkButton>
                <p className="m-0 text-xs text-neutral-700">{t('review.citeNote')}</p>
                <Disclaimer />
              </div>
            </div>
          )}
        </QueryView>
      )}
    </AppShell>
  );
}

export function ReviewHistory() {
  const { t, l, date } = useI18n();
  const q = useQuery(() => api.getReviews());
  return (
    <AppShell back title={t('nav.reviews')}>
      <QueryView query={q} isEmpty={(d) => d.length === 0} empty={<EmptyState title={t('review.emptyTitle')} body={t('review.emptyBody')} />}>
        {(list) => (
          <ol className="m-0 flex max-w-3xl list-none flex-col gap-2.5 p-0">
            {list.map((r) => (
              <li key={r.id}>
                <Link to={`/reviews/${r.id}`} className="flex items-start gap-3.5 rounded-lg bg-surface p-4 text-ink no-underline hover:bg-neutral-300 hover:text-ink">
                  <div className="flex w-[52px] shrink-0 flex-col items-center rounded-md bg-bg py-1.5 leading-tight"><span className="text-[10.5px]">{t('review.week')}</span><strong className="font-heading text-[22px] font-normal">{r.weekNumber}</strong></div>
                  <div className="flex flex-1 flex-col gap-1"><div className="flex items-center justify-between gap-2"><span className="text-xs text-neutral-700">{date(r.start)} – {date(r.end)}</span><StatusBadge status={r.status} /></div><span className="text-[13.5px]">{l(r.shortSummary)}</span></div>
                </Link>
              </li>
            ))}
          </ol>
        )}
      </QueryView>
    </AppShell>
  );
}

/** The weekly check-in's state, with the way in and the past reviews. Phones have no Check-in or Reviews tab, so the
 *  Progress tab is where they're reached; the card is the same as Home's. */
function CheckInCard() {
  const { t, date } = useI18n();
  const q = useQuery(() => api.getNextCheckIn());
  if (!q.data) return null;
  const n = q.data;
  return (
    <Card tone={n.due ? 'attn' : undefined} data-testid="progress-checkin" className={cn('lg:flex-row lg:items-center', n.due && 'ring-2 ring-inset ring-attn-300')}>
      <div className="flex flex-1 items-center gap-3">
        <span className={cn('grid h-tap w-tap shrink-0 place-items-center rounded-full', n.due ? 'bg-attn-600 text-bg' : 'bg-bg')}><Icon as={ClipboardCheck} /></span>
        {n.due
          ? <div><strong className="block">{t('dashboard.checkInDue')}</strong><span className="text-[13px]">{t('dashboard.checkInDueSub')}</span></div>
          : <span className="text-sm">{t('dashboard.nextCheckIn', { date: date(n.date, { weekday: 'long', day: 'numeric', month: 'long' }) })}</span>}
      </div>
      <div className="flex gap-2">
        {n.due && <LinkButton to="/check-in/body" className="flex-1">{t('dashboard.startCheckIn')}</LinkButton>}
        <LinkButton to="/reviews" variant="secondary" className={n.due ? undefined : 'flex-1'}>{t('review.past')}</LinkButton>
      </div>
    </Card>
  );
}

type Weights = ProgressData['weights'];
type Measures = ProgressData['measurements'];
const SHOWN = 5; // entries listed before "Show all"

/** One entry row: date, what was logged, and Edit / Delete when it can change. */
function EntryRow({ date: d, children, locked, onEdit, onDelete }: { date: string; children: ReactNode; locked?: string; onEdit?: () => void; onDelete?: () => void }) {
  const { t, date } = useI18n();
  return (
    <li className="flex min-h-tap items-center gap-2 border-b border-divider py-1 text-sm">
      <span className="w-[86px] shrink-0 text-neutral-700">{date(d, { day: 'numeric', month: 'short' })}</span>
      <span className="min-w-0 flex-1">{children}</span>
      {locked ? <span title={t('progress.checkInLocked')}><Badge className="bg-sage-200 text-sage-800">{locked}</Badge></span> : <>
        <Button variant="ghost" size="icon" icon={Pencil} aria-label={`${t('common.edit')} ${date(d, { day: 'numeric', month: 'short' })}`} onClick={onEdit} />
        <Button variant="ghost" size="icon" icon={Trash2} aria-label={`${t('common.delete')} ${date(d, { day: 'numeric', month: 'short' })}`} onClick={onDelete} />
      </>}
    </li>
  );
}

/** Newest first, the first few unless "Show all". */
function EntryList<T extends { id: string }>({ items, render, label }: { items: T[]; render: (x: T) => ReactNode; label: string }) {
  const { t, num } = useI18n();
  const [all, setAll] = useState(false);
  if (items.length === 0) return null;
  const newest = [...items].reverse();
  return (
    <div className="flex flex-col gap-1">
      <h3 className="m-0 text-[13px] font-bold text-neutral-800">{label}</h3>
      <ul className="m-0 flex list-none flex-col p-0">{(all ? newest : newest.slice(0, SHOWN)).map((x) => <Fragment key={x.id}>{render(x)}</Fragment>)}</ul>
      {items.length > SHOWN && <button type="button" className="min-h-tap self-start text-[13px] font-semibold text-accent-700 hover:underline" onClick={() => setAll(!all)}>
        {all ? t('progress.showLess') : t('progress.showAll', { n: num(items.length) })}</button>}
    </div>
  );
}

/** Add a weight for any day up to today, or fix / delete one. One weight a day: saving a day again replaces it. */
function WeightEditor({ weights, onChange }: { weights: Weights; onChange: () => void }) {
  const { t, num } = useI18n();
  const toast = useToast();
  const [form, setForm] = useState<{ id?: string; date: string; kg: string } | null>(null);
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);
  const open = (f: { id?: string; date: string; kg: string }) => { setForm(f); setError(undefined); };
  const save = async (e: FormEvent) => {
    e.preventDefault();
    if (!form) return;
    const kg = parseNumber(form.kg);
    if (!Number.isFinite(kg) || kg < 30 || kg > 300) return setError(t('progress.weightRange'));
    setBusy(true);
    try {
      const saved = await api.logWeight(kg, form.date);
      if (form.id && form.id !== saved.id) await api.deleteWeight(form.id); // moved to another day
      setForm(null);
      toast({ message: t('progress.saved'), tone: 'success' });
      onChange();
    } catch { setError(t('progress.failed')); } finally { setBusy(false); }
  };
  const remove = async (id: string) => {
    try { await api.deleteWeight(id); toast({ message: t('progress.deleted'), tone: 'success' }); onChange(); }
    catch { toast({ message: t('progress.failed'), tone: 'error' }); }
  };
  return (
    <div className="flex flex-col gap-3" data-testid="weight-editor">
      {form ? (
        <form onSubmit={save} noValidate className="flex flex-col gap-2.5">
          <div className="grid grid-cols-2 gap-2.5">
            <Field label={t('progress.date')} htmlFor="w-date"><TextInput id="w-date" type="date" dir="ltr" max={todayIso()} value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} /></Field>
            <Field label={t('progress.weightKg')} htmlFor="w-kg"><TextInput id="w-kg" inputMode="decimal" dir="ltr" autoFocus value={form.kg} invalid={!!error} onChange={(e) => setForm({ ...form, kg: e.target.value })} /></Field>
          </div>
          {error && <span role="alert" className="text-[13px] text-warn-700">{error}</span>}
          <div className="flex gap-2"><Button type="submit" disabled={busy || !form.date} className="flex-1">{t('common.save')}</Button><Button variant="secondary" onClick={() => setForm(null)}>{t('common.cancel')}</Button></div>
        </form>
      ) : <Button variant="secondary" size="sm" icon={Plus} className="self-start" onClick={() => open({ date: todayIso(), kg: '' })}>{t('progress.addWeight')}</Button>}
      <EntryList items={weights} label={t('progress.entries')} render={(w) => (
        <EntryRow date={w.date} onEdit={() => open({ id: w.id, date: w.date, kg: String(w.kg) })} onDelete={() => remove(w.id)}>
          <span dir="ltr">{num(w.kg, 1)}</span> {t('units.kg')}
        </EntryRow>
      )} />
    </div>
  );
}

/** Add measurements on any day between check-ins, or fix / delete them. A check-in's stay as they were sent. */
function MeasurementEditor({ measurements, onChange }: { measurements: Measures; onChange: () => void }) {
  const { t, num } = useI18n();
  const toast = useToast();
  const empty = Object.fromEntries(MEASURES.map((k) => [k, ''])) as Record<MeasureKey, string>;
  const [form, setForm] = useState<{ id?: string; date: string; cm: Record<MeasureKey, string> } | null>(null);
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);
  const save = async (e: FormEvent) => {
    e.preventDefault();
    if (!form) return;
    const cm = Object.fromEntries(MEASURES.filter((k) => form.cm[k].trim()).map((k) => [k, parseNumber(form.cm[k])]));
    if (Object.keys(cm).length === 0) return setError(t('progress.measureNone'));
    if (Object.values(cm).some((v) => !Number.isFinite(v))) return setError(t('progress.measureRange'));
    setBusy(true);
    try {
      await api.saveMeasurements(form.date, cm);
      const old = measurements.find((m) => m.id === form.id);
      if (old && old.date !== form.date) await api.deleteMeasurements(old.id); // moved to another day
      setForm(null);
      toast({ message: t('progress.saved'), tone: 'success' });
      onChange();
    } catch (err) { setError(t(err instanceof ApiError && err.status === 422 ? 'progress.measureRange' : 'progress.failed')); } finally { setBusy(false); }
  };
  const remove = async (id: string) => {
    try { await api.deleteMeasurements(id); toast({ message: t('progress.deleted'), tone: 'success' }); onChange(); }
    catch { toast({ message: t('progress.failed'), tone: 'error' }); }
  };
  return (
    <div className="flex flex-col gap-3" data-testid="measurement-editor">
      {form ? (
        <form onSubmit={save} noValidate className="flex flex-col gap-2.5">
          <Field label={t('progress.date')} htmlFor="m-date"><TextInput id="m-date" type="date" dir="ltr" max={todayIso()} value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} /></Field>
          <div className="grid grid-cols-2 gap-2.5">
            {MEASURES.map((k) => (
              <Field key={k} label={`${t(`checkIn.body.m.${k}`)} (${t('units.cm')})`} htmlFor={`m-${k}`}>
                <TextInput id={`m-${k}`} inputMode="decimal" dir="ltr" value={form.cm[k]} onChange={(e) => setForm({ ...form, cm: { ...form.cm, [k]: e.target.value } })} />
              </Field>
            ))}
          </div>
          {error && <span role="alert" className="text-[13px] text-warn-700">{error}</span>}
          <div className="flex gap-2"><Button type="submit" disabled={busy || !form.date} className="flex-1">{t('common.save')}</Button><Button variant="secondary" onClick={() => setForm(null)}>{t('common.cancel')}</Button></div>
        </form>
      ) : <Button variant="secondary" size="sm" icon={Plus} className="self-start" onClick={() => { setForm({ date: todayIso(), cm: empty }); setError(undefined); }}>{t('progress.addMeasurements')}</Button>}
      <EntryList items={measurements} label={t('progress.entries')} render={(m) => (
        <EntryRow date={m.date} locked={m.source === 'checkin' ? t('progress.fromCheckIn') : undefined}
          onEdit={() => { setForm({ id: m.id, date: m.date, cm: { ...empty, ...Object.fromEntries(MEASURES.filter((k) => m[k] !== undefined).map((k) => [k, String(m[k])])) } }); setError(undefined); }}
          onDelete={() => remove(m.id)}>
          {MEASURES.filter((k) => m[k] !== undefined).map((k) => `${t(`checkIn.body.m.${k}`)} ${num(m[k]!, 1)}`).join(' · ')}
        </EntryRow>
      )} />
    </div>
  );
}

/** Weight (entries + 7-day average), measurements, strength per lift, records, photo compare. */
export function Progress() {
  const { t, l, num, date } = useI18n();
  const q = useQuery(() => api.getProgress());
  const [lift, setLift] = useState(0);
  const [view, setView] = useState<'front' | 'side' | 'back'>('front');
  return (
    <AppShell title={t('nav.progress')} sub={q.data ? t('progress.since', { date: date(q.data.since, { day: 'numeric', month: 'long' }) }) : undefined}>
      <CheckInCard />
      <QueryView query={q}>
        {(p) => {
          const w = p.weights.map((x) => x.kg);
          const pick = (arr: { date: string }[], n = 4) => arr.filter((_, i) => i % Math.ceil(arr.length / n) === 0 || i === arr.length - 1).map((x) => date(x.date));
          // Each measurement compares the first week it was taken with the latest one.
          const firstOf = (k: MeasureKey) => p.measurements.find((m) => m[k] !== undefined)?.[k];
          const lastOf = (k: MeasureKey) => [...p.measurements].reverse().find((m) => m[k] !== undefined)?.[k];
          const waist = p.measurements.filter((m) => m.waist !== undefined);
          const L = p.lifts[Math.min(lift, p.lifts.length - 1)];
          const noData = <p className="m-0 text-sm text-neutral-800">{t('progress.noData')}</p>;
          const photos = p.photos.filter((x) => x.view === view);
          return (
            <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
              <Card>
                <div className="flex items-baseline justify-between"><h2 className="m-0 text-xl">{t('progress.weight')}</h2>{w.length > 0 && <span className="text-[13px] font-bold text-sage-800">{num(w[0], 1)} → {num(w.at(-1)!, 1)} {t('units.kg')}</span>}</div>
                {w.length < 2 ? noData : <LineChart ariaLabel={t('progress.weight')} labels={pick(p.weights)} height={180} axisWidth={34}
                  series={[{ values: w, tone: 'muted', dots: true, line: false, label: t('progress.weighIns') }, { values: rollingAverage(w), tone: 'ok', area: true, label: t('progress.avg7') }]} />}
                <WeightEditor weights={p.weights} onChange={q.reload} />
              </Card>
              <Card>
                <h2 className="m-0 text-xl">{t('progress.measurements')}</h2>
                {waist.length >= 2 && <LineChart ariaLabel={t('progress.measurements')} labels={pick(waist)} height={110} axisWidth={30} series={[{ values: waist.map((m) => m.waist!), tone: 'ok', dots: true, label: t('progress.waistCm') }]} />}
                {p.measurements.length === 0 ? noData : (
                  <table className="w-full text-sm">
                    <tbody>{MEASURES.filter((k) => firstOf(k) !== undefined).map((k) => {
                      const a = firstOf(k)!, b = lastOf(k)!, d = b - a;
                      return <tr key={k} className="h-tap border-b border-divider"><td>{t(`checkIn.body.m.${k}`)}</td><td className="text-neutral-700">{num(a, 1)} → {num(b, 1)}</td><td className={cn('text-end font-bold', d < 0 ? 'text-sage-800' : 'text-neutral-700')} dir="ltr">{d > 0 ? '+' : ''}{num(d, 1)}</td></tr>;
                    })}</tbody>
                  </table>
                )}
                <MeasurementEditor measurements={p.measurements} onChange={q.reload} />
              </Card>
              <Card>
                <h2 className="m-0 text-xl">{t('progress.strength')}</h2>
                {L ? <>
                  <Segmented className="min-h-tap" label={t('progress.strength')} value={lift} onChange={setLift} options={p.lifts.map((x, i) => ({ id: i, label: l(x.name) }))} />
                  {L.points.length < 2 ? noData : <LineChart ariaLabel={l(L.name)} labels={pick(L.points, 3)} height={130} axisWidth={34} series={[{ values: L.points.map((x) => x.kg), tone: 'accent', dots: true, label: t('progress.topSet', { unit: l(L.unit) }) }]} />}
                </> : <p className="m-0 text-sm text-neutral-800">{t('progress.noLifts')}</p>}
              </Card>
              <div className="grid gap-4 lg:grid-cols-2">
                <section className="flex flex-col gap-2"><h2 className="m-0 text-xl">{t('progress.records')}</h2>
                  {p.records.length === 0 && <p className="m-0 text-sm text-neutral-800">{t('progress.noLifts')}</p>}
                  {p.records.map((r) => (
                    <div key={r.exerciseId} className="flex min-h-[60px] items-center gap-3 rounded-pill bg-surface py-2 pe-4 ps-2">
                      <span className="grid h-tap w-tap shrink-0 place-items-center rounded-full bg-accent-200 text-accent-800"><Icon as={Trophy} size={19} /></span>
                      <div className="flex-1 leading-tight"><strong className="block text-[14.5px]">{l(r.name)}</strong><span className="text-xs text-neutral-700">{date(r.date)}</span></div>
                      <strong className="whitespace-nowrap">{l(r.value)}</strong>
                    </div>
                  ))}
                </section>
                <Card>
                  <div className="flex items-center justify-between"><h2 className="m-0 text-xl">{t('progress.photos')}</h2><span className="flex items-center gap-1 text-xs text-neutral-700"><Icon as={Lock} size={13} />{t('progress.private')}</span></div>
                  {photos.length >= 2 ? (
                    <div dir="ltr" className="relative grid h-64 grid-cols-2 overflow-hidden rounded-lg">
                      {[photos[0], photos.at(-1)!].map((ph, i) => (
                        <div key={i} className={cn('washed flex flex-col items-center justify-center gap-1.5 text-[12.5px]', i ? 'bg-sage-300' : 'bg-neutral-300')}>
                          {ph.url ? <img src={ph.url} alt="" className="h-full w-full object-cover" /> : <><Icon as={Image} size={22} />{date(ph.date)}</>}
                        </div>
                      ))}
                      <span className="absolute inset-y-0 left-1/2 w-[3px] -translate-x-1/2 bg-bg" />
                      <span className="absolute left-1/2 top-1/2 grid h-tap w-tap -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full bg-bg shadow-md" aria-label={t('progress.drag')}><Icon as={ChevronsLeftRight} /></span>
                    </div>
                  ) : photos.length === 1 && photos[0].url ? (
                    <figure className="m-0 flex flex-col gap-1.5" data-testid="single-photo">
                      <img src={photos[0].url} alt="" className="h-64 w-full rounded-lg bg-neutral-100 object-contain" />
                      <figcaption className="text-[12.5px] text-neutral-700">{date(photos[0].date)} · {t('progress.onePhoto')}</figcaption>
                    </figure>
                  ) : <p className="m-0 text-sm text-neutral-800">{t('progress.noPhotos')}</p>}
                  <Segmented className="min-h-tap" label={t('progress.photos')} value={view} onChange={setView} options={(['front', 'side', 'back'] as const).map((v) => ({ id: v, label: t(`checkIn.body.view.${v}`) }))} />
                </Card>
              </div>
            </div>
          );
        }}
      </QueryView>
    </AppShell>
  );
}

/** Edit answers & regenerate, language, theme, password, delete data, log out. */
export function Profile() {
  const { t, l, num, lang, setLang } = useI18n();
  const { theme, setTheme } = useTheme();
  const { logout } = useSession();
  const nav = useNavigate();
  // Nutrition only has no training place, so no equipment to list.
  const q = useQuery(async () => {
    const u = await api.getUser();
    return Promise.all([u, api.getInjuries(), u.planMode === 'nutrition' ? null : api.getEquipment(), u.planMode === 'nutrition' ? null : api.getProgramChoice().catch(() => null), u.planMode === 'nutrition' ? null : api.getFocus().catch(() => null)] as const);
  });
  const [confirmDelete, setConfirmDelete] = useState(false);
  return (
    <AppShell back hideTabs title={t('nav.profile')}>
      <QueryView query={q}>
        {([u, injuries, equipment, program, focus]) => { const nutrition = u.planMode === 'nutrition'; return (
          <div className="grid max-w-5xl gap-5 lg:grid-cols-2">
            <div className="flex flex-col gap-4">
              <Card className="flex-row items-center gap-3.5">
                <span className="grid h-[60px] w-[60px] place-items-center rounded-full bg-sage-200 font-heading text-2xl text-sage-800">{l(u.firstName).charAt(0)}</span>
                <div className="leading-snug"><strong className="block text-[17px]">{l(u.firstName)} {l(u.lastName)}</strong><span className="text-[13px] text-neutral-700" dir="ltr">{u.email}</span></div>
              </Card>
              <section className="flex flex-col gap-1.5">
                <h2 className="m-0 px-1.5 text-xs font-bold uppercase tracking-[.08em] rtl:normal-case">{t('profile.plan')}</h2>
                <ul className="m-0 flex list-none flex-col overflow-hidden rounded-lg bg-surface p-0">
                  <li><Link to="/profile/plan-mode" data-testid="plan-mode-link" className="flex min-h-14 items-center gap-3 border-b border-divider px-4 text-ink no-underline hover:bg-neutral-300 hover:text-ink">
                    <Icon as={Salad} size={19} /><span className="flex-1 text-[14.5px]">{t('profile.mode')}</span><span className="text-[12.5px] text-neutral-700">{t(`enums.planMode.${u.planMode}`)}</span><Icon as={ChevronRight} size={18} flip />
                  </Link></li>
                  {([
                    ['about', UserIcon, t('profile.aboutValue', { age: u.age, h: u.heightCm }), 'onboarding.about.title'], ['goal', Target, goalText(t, u), 'onboarding.goal.title'],
                    nutrition ? ['training', Footprints, t(`enums.dailyActivity.${u.dailyActivity ?? 'onFeet'}`), 'onboarding.training.titleNutrition']
                      : ['training', Dumbbell, `${t('common.daysPerWeek', { n: u.daysPerWeek })} · ${t(`enums.location.${u.location}`)}`, 'onboarding.training.title'],
                    ...(nutrition ? [] : [['injuries', Bandage, t('profile.injuriesValue', { n: injuries.filter((i) => i.status !== 'resolved').length }), 'onboarding.injuries.title'] as [string, LucideIcon, string, string]]),
                    ['health', HeartPulse, t(u.conservative ? 'profile.healthCareful' : 'onboarding.review.healthClear'), 'onboarding.health.title'], ['food', Utensils, t('profile.foodValue', { n: u.food.mealsPerDay }), 'onboarding.food.title'],
                    ['calories', Flame, u.calories.calorieChoice === null ? t('onboarding.review.caloriesRecommended') : t('units.kcalN', { n: num(u.calories.calorieChoice) }), 'onboarding.calories.title'],
                  ] as [string, LucideIcon, string, string][]).map(([step, ic, v, title]) => (
                    <li key={step}><Link to={`/onboarding/${step}`} className="flex min-h-14 items-center gap-3 border-b border-divider px-4 text-ink no-underline hover:bg-neutral-300 hover:text-ink">
                      <Icon as={ic} size={19} /><span className="flex-1 text-[14.5px]">{t(title)}</span><span className="text-[12.5px] text-neutral-700">{v}</span><Icon as={ChevronRight} size={18} flip />
                    </Link></li>
                  ))}
                  {program?.current && (
                    <li><Link to="/profile/program" className="flex min-h-14 items-center gap-3 border-b border-divider px-4 text-ink no-underline hover:bg-neutral-300 hover:text-ink">
                      <Icon as={CalendarDays} size={19} /><span className="flex-1 text-[14.5px]">{t('profile.program')}</span>
                      <span className="text-[12.5px] text-neutral-700">{l((program.pending ?? program.current).name)}</span><Icon as={ChevronRight} size={18} flip />
                    </Link></li>
                  )}
                  {equipment && <li><Link to="/profile/equipment" className="flex min-h-14 items-center gap-3 border-b border-divider px-4 text-ink no-underline hover:bg-neutral-300 hover:text-ink">
                    <Icon as={Wrench} size={19} /><span className="flex-1 text-[14.5px]">{t('profile.equipment')}</span>
                    <span className="text-[12.5px] text-neutral-700">{equipment.items.some((i) => !i.available) ? t('profile.equipmentMissing', { n: equipment.items.filter((i) => !i.available).length }) : t('profile.equipmentAll')}</span><Icon as={ChevronRight} size={18} flip />
                  </Link></li>}
                  {focus && <li><Link to="/profile/focus" className="flex min-h-14 items-center gap-3 border-b border-divider px-4 text-ink no-underline hover:bg-neutral-300 hover:text-ink">
                    <Icon as={Crosshair} size={19} /><span className="flex-1 text-[14.5px]">{t('focus.title')}</span>
                    <span className="text-[12.5px] text-neutral-700">{focus.muscle ? t('focus.value', { muscle: t(`focus.muscles.${focus.muscle}`), n: focus.weeksDone + 1 }) : t('focus.off')}</span><Icon as={ChevronRight} size={18} flip />
                  </Link></li>}
                </ul>
                <WhyPlanLink className="mt-1.5" />
                <Button size="lg" icon={Sparkles} className="mt-1.5" onClick={() => nav('/onboarding/generating')}>{t('profile.regenerate')}</Button>
                <span className="px-1.5 text-xs text-neutral-700">{t('profile.regenerateNote')}</span>
              </section>
            </div>
            <div className="flex flex-col gap-4">
              <section className="flex flex-col gap-2.5">
                <h2 className="m-0 px-1.5 text-xs font-bold uppercase tracking-[.08em] rtl:normal-case">{t('profile.preferences')}</h2>
                {([
                  [t('profile.language'), <Segmented key="l" className="min-h-tap" label={t('profile.language')} value={lang} onChange={setLang} options={[{ id: 'en', label: 'English' }, { id: 'ar', label: 'العربية' }]} />],
                  [t('profile.theme'), <Segmented key="t" className="min-h-tap" label={t('profile.theme')} value={theme} onChange={setTheme} options={(['light', 'dark', 'system'] as const).map((x) => ({ id: x, label: t(`profile.themes.${x}`) }))} />],
                ] as const).map(([label, control]) => (
                  <div key={label} className="flex items-center justify-between gap-2.5 rounded-pill bg-surface py-2 pe-2 ps-4"><span className="text-[14.5px]">{label}</span>{control}</div>
                ))}
              </section>
              <section className="flex flex-col gap-1.5">
                <h2 className="m-0 px-1.5 text-xs font-bold uppercase tracking-[.08em] rtl:normal-case">{t('profile.account')}</h2>
                <ul className="m-0 flex list-none flex-col overflow-hidden rounded-lg bg-surface p-0">
                  <li><Link to="/profile/password" className="flex min-h-14 items-center gap-3 border-b border-divider px-4 text-ink no-underline hover:bg-neutral-300 hover:text-ink"><Icon as={KeyRound} size={19} /><span className="flex-1">{t('profile.changePassword')}</span><Icon as={ChevronRight} size={18} flip /></Link></li>
                  <li><Link to="/profile/feedback" className="flex min-h-14 items-center gap-3 border-b border-divider px-4 text-ink no-underline hover:bg-neutral-300 hover:text-ink"><Icon as={MessageSquare} size={19} /><span className="flex-1">{t('profile.feedback')}</span><Icon as={ChevronRight} size={18} flip /></Link></li>
                  <li><button type="button" onClick={async () => { await logout(); nav('/login', { replace: true }); }} className="flex min-h-14 w-full items-center gap-3 px-4 text-start hover:bg-neutral-300"><Icon as={LogOut} size={19} flip /><span>{t('profile.logout')}</span></button></li>
                </ul>
                <Button variant="danger" size="lg" icon={Trash2} className="mt-1.5" onClick={() => setConfirmDelete(true)}>{t('profile.delete')}</Button>
                <span className="px-1.5 text-xs text-neutral-700">{t('profile.deleteNote')}</span>
              </section>
              <Disclaimer />
            </div>
            {confirmDelete && (
              <div className="fixed inset-0 z-50 grid place-items-center bg-neutral-900/50 p-4" role="dialog" aria-modal="true" aria-labelledby="del-title">
                <div className="flex w-full max-w-md flex-col gap-3 rounded-card bg-surface p-6 shadow-lg">
                  <h2 id="del-title" className="m-0 text-xl">{t('profile.deleteConfirmTitle')}</h2>
                  <p className="m-0 text-sm text-neutral-800">{t('profile.deleteConfirmBody')}</p>
                  <div className="mt-2 flex justify-end gap-2">
                    <Button variant="secondary" onClick={() => setConfirmDelete(false)}>{t('common.cancel')}</Button>
                    <Button variant="danger" onClick={async () => { await api.deleteMyData(); await logout(); nav('/login', { replace: true }); }}>{t('profile.deleteConfirm')}</Button>
                  </div>
                </div>
              </div>
            )}
          </div>
        ); }}
      </QueryView>
    </AppShell>
  );
}

/** "Your program": the book programs as cards. A switch starts next week, and the training days follow the program. */
export function ProfileProgram() {
  const { t, l, date, num } = useI18n();
  const toast = useToast();
  const q = useQuery(() => api.getProgramChoice());
  const [asking, setAsking] = useState<{ card: ProgramCard | null } | null>(null);
  const [saving, setSaving] = useState(false);
  const when = (iso: string) => date(iso, { weekday: 'long', day: 'numeric', month: 'short' });
  const switchTo = async (programId: string | null) => {
    setSaving(true);
    try {
      const after = await api.chooseProgram(programId);
      q.setData(after);
      setAsking(null);
      toast({ message: t('profile.programSaved', { date: when(after.pending?.from ?? after.nextWeek) }), tone: 'success' });
    } catch { toast({ message: t('profile.programFailed'), tone: 'error' }); }
    finally { setSaving(false); }
  };
  return (
    <AppShell back hideTabs title={t('profile.program')}>
      <QueryView query={q}>
        {(s) => {
          // What the person will follow: the latest choice, whether or not it has started yet.
          const followed = s.pending ? s.pending.programId : s.choice;
          const cardClass = (on: boolean) => cn('flex w-full flex-col items-start gap-1.5 rounded-card border-[1.5px] bg-surface p-4 text-start',
            on ? 'border-accent-700' : 'border-transparent hover:bg-neutral-200');
          const tags = (id: string | null) => (
            <>
              {s.choice === id && <Badge className="bg-sage-200 text-sage-800">{t('profile.programNow')}</Badge>}
              {s.pending && s.pending.programId === id && <Badge className="bg-accent-100 text-accent-800">{t('profile.programNext')}</Badge>}
            </>
          );
          return (
            <div className="flex max-w-xl flex-col gap-4">
              <p className="m-0 text-[14.5px] text-neutral-800">{t('profile.programIntro')}</p>
              {!s.current && <p className="m-0 text-[14.5px] text-neutral-800">{t('profile.programNoProgram')}</p>}
              {s.pending && (
                <Card tone="accent" data-testid="program-pending">
                  <strong>{s.pending.programId
                    ? t('profile.programPending', { date: when(s.pending.from), name: l(s.pending.name), n: num(s.pending.daysPerWeek) })
                    : t('profile.programPendingAuto', { date: when(s.pending.from), name: l(s.pending.name) })}</strong>
                  <span className="text-[13px]">{s.pending.dayNames.map((n) => l(n)).join(' · ')}</span>
                </Card>
              )}
              <ul className="m-0 flex list-none flex-col gap-3 p-0" data-testid="program-cards">
                <li>
                  <button type="button" className={cardClass(followed === null)} aria-current={s.choice === null ? 'true' : undefined} data-testid="program-card-auto"
                    disabled={followed === null} onClick={() => setAsking({ card: null })}>
                    <span className="flex flex-wrap items-center gap-2"><strong className="text-[16px]">{t('profile.programAuto')}</strong>{tags(null)}</span>
                    <span className="text-[13.5px] text-neutral-800">{t('profile.programAutoNote', { name: l(s.automatic.name) })}</span>
                  </button>
                </li>
                {s.programs.map((p) => (
                  <li key={p.id}>
                    <button type="button" className={cardClass(followed === p.id)} aria-current={s.choice === p.id ? 'true' : undefined} data-testid={`program-card-${p.id}`}
                      disabled={followed === p.id} onClick={() => setAsking({ card: p })}>
                      <span className="flex flex-wrap items-center gap-2"><strong className="text-[16px]">{l(p.name)}</strong>{tags(p.id)}</span>
                      <span className="text-[13px] text-neutral-700">{t('profile.programDaysLine', {
                        n: p.days.length > 1 ? `${num(p.days[0])}–${num(p.days[p.days.length - 1])}` : num(p.days[0]), min: num(p.sessionMinutes) })}</span>
                      {p.style && <span className="text-[13.5px] text-neutral-800">{l(p.style)}</span>}
                    </button>
                  </li>
                ))}
              </ul>
              {asking && (
                <div className="fixed inset-0 z-50 grid place-items-center bg-neutral-900/50 p-4" role="dialog" aria-modal="true" aria-labelledby="prog-title">
                  <div className="flex w-full max-w-md flex-col gap-3 rounded-card bg-surface p-6 shadow-lg">
                    <h2 id="prog-title" className="m-0 text-xl">{asking.card ? t('profile.programConfirmTitle', { name: l(asking.card.name) }) : t('profile.programBackTitle')}</h2>
                    <p className="m-0 text-sm text-neutral-800">{t('profile.programConfirmBody', { name: l(asking.card ? asking.card.name : s.automatic.name), date: when(s.nextWeek) })}</p>
                    {asking.card && asking.card.daysPerWeek !== s.daysPerWeek && (
                      <p className="m-0 text-sm font-bold" data-testid="program-days-note">{t('profile.programDaysNote', { n: num(asking.card.daysPerWeek), m: num(s.daysPerWeek) })}</p>
                    )}
                    {asking.card?.advice && (
                      <div className="flex flex-col gap-1 rounded-lg bg-attn-100 p-3 text-attn-800" data-testid="program-advice">
                        <strong className="text-[13px]">{t('profile.programAdviceTitle')}</strong><span className="text-[13.5px]">{l(asking.card.advice)}</span>
                      </div>
                    )}
                    <div className="mt-2 flex justify-end gap-2">
                      <Button variant="secondary" onClick={() => setAsking(null)}>{t('common.cancel')}</Button>
                      <Button disabled={saving} onClick={() => switchTo(asking.card ? asking.card.id : null)}>{asking.card ? t('profile.programSwitch') : t('profile.programBack')}</Button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          );
        }}
      </QueryView>
    </AppShell>
  );
}

/** What the training place has: untick what's missing, and the plan is rebuilt around it. */
export function ProfileEquipment() {
  const { t, l } = useI18n();
  const nav = useNavigate();
  const toast = useToast();
  const q = useQuery(() => api.getEquipment());
  const [missing, setMissing] = useState<string[]>();
  const [saving, setSaving] = useState(false);
  return (
    <AppShell back hideTabs title={t('profile.equipment')}>
      <QueryView query={q}>
        {(eq) => {
          const gone = missing ?? eq.items.filter((i) => !i.available).map((i) => i.id);
          return (
            <div className="flex max-w-md flex-col gap-4">
              <p className="m-0 text-[14.5px] text-neutral-800">{t('profile.equipmentIntro')}</p>
              <span className="text-[13px] text-neutral-700">{t('profile.equipmentWhere', { place: t(`enums.location.${eq.location}`) })}</span>
              <ul className="m-0 flex list-none flex-col overflow-hidden rounded-lg bg-surface p-0" data-testid="equipment-list">
                {eq.items.map((i) => (
                  <li key={i.id} className="flex min-h-14 items-center gap-2 border-b border-divider pe-4 ps-1">
                    <Checkbox checked={!gone.includes(i.id)} label={l(i.name)} onChange={(have) => setMissing(have ? gone.filter((x) => x !== i.id) : [...gone, i.id])} />
                    <span className="flex-1 text-[14.5px]">{l(i.name)}</span>
                  </li>
                ))}
              </ul>
              <Button size="lg" disabled={saving || missing === undefined} onClick={async () => {
                setSaving(true);
                try { await api.saveEquipment(gone); toast({ message: t('profile.equipmentSaved'), tone: 'success' }); nav('/profile'); }
                catch { toast({ message: t('common.saveFailed'), tone: 'error' }); }
                finally { setSaving(false); }
              }}>{t('common.save')}</Button>
            </div>
          );
        }}
      </QueryView>
    </AppShell>
  );
}

const FEEDBACK_MAX = 1000;

/** "Send feedback": a few lines to the people running the app (saved in the database; never sent to the AI). */
export function SendFeedback() {
  const { t, num } = useI18n();
  const nav = useNavigate();
  const toast = useToast();
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  return (
    <AppShell back hideTabs title={t('profile.feedback')}>
      <form className="flex max-w-md flex-col gap-4" onSubmit={async (e) => {
        e.preventDefault();
        if (!text.trim()) return;
        setBusy(true);
        try { await api.sendFeedback(text.trim(), document.referrer ? new URL(document.referrer).pathname : '/profile'); toast({ message: t('profile.feedbackSent'), tone: 'success' }); nav('/profile'); }
        catch { toast({ message: t('common.saveFailed'), tone: 'error' }); }
        finally { setBusy(false); }
      }}>
        <p className="m-0 text-[14.5px] text-neutral-800">{t('profile.feedbackIntro')}</p>
        <label htmlFor="fb" className="flex flex-col gap-1.5 text-[13px]">{t('profile.feedbackLabel')}
          <textarea id="fb" maxLength={FEEDBACK_MAX} value={text} onChange={(e) => setText(e.target.value.slice(0, FEEDBACK_MAX))}
            className="min-h-[168px] resize-none rounded-lg border border-divider bg-surface px-4 py-4 text-[15.5px] focus-visible:border-accent-700" />
        </label>
        <span className="text-end text-xs text-neutral-700" aria-live="polite">{t('checkIn.note.count', { n: num(text.length), max: num(FEEDBACK_MAX) })}</span>
        <Button type="submit" size="lg" disabled={busy || !text.trim()}>{t('profile.feedbackSend')}</Button>
      </form>
    </AppShell>
  );
}

export function ChangePassword() {
  const { t } = useI18n();
  const nav = useNavigate();
  const [cur, setCur] = useState(''); const [next, setNext] = useState('');
  const [err, setErr] = useState<string>();
  return (
    <AppShell back hideTabs title={t('profile.changePassword')}>
      <form className="flex max-w-md flex-col gap-4" onSubmit={async (e) => {
        e.preventDefault();
        if (next.length < 8 || !/\d/.test(next)) return setErr(t('auth.errors.passwordRules'));
        try { await api.changePassword(cur, next); nav('/profile'); }
        catch (e) { setErr(t(e instanceof ApiError && e.message === 'wrong_current_password' ? 'profile.wrongPassword' : 'common.saveFailed')); }
      }}>
        <label className="flex flex-col gap-1.5 text-[13px]">{t('profile.currentPassword')}<input type="password" className="h-[52px] rounded-pill border border-divider bg-surface px-4 text-base" value={cur} onChange={(e) => setCur(e.target.value)} /></label>
        <label className="flex flex-col gap-1.5 text-[13px]">{t('profile.newPassword')}<input type="password" className="h-[52px] rounded-pill border border-divider bg-surface px-4 text-base" value={next} onChange={(e) => setNext(e.target.value)} aria-invalid={!!err} /></label>
        {err && <span role="alert" className="text-[13px] text-warn-700">{err}</span>}
        <Button type="submit" size="lg">{t('common.save')}</Button>
      </form>
    </AppShell>
  );
}
