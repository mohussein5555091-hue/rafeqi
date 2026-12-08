import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  CalendarDays, Check, ChevronLeft, ChevronRight, Dumbbell, ExternalLink, Footprints, HeartPulse, X, ArrowDown, Shield, Zap, TrendingDown, Bandage, Pencil, Repeat, Undo2,
} from 'lucide-react';
import {
  AppShell, BodyMap, Button, Card, ChipGroup, ExerciseMedia, ExerciseThumb, Icon, LinkButton, ProgressBar, QueryView, ScalePicker, SwapBadge,
  TextInput, Toggle, buttonClass, cn, useToast, type RegionState,
} from '@/components';
import { useI18n } from '@/i18n';
import { api } from '@/data/api';
import { useQuery } from '@/data/useQuery';
import type { BodyRegion, Exercise, ExerciseResult, Injury, MoveOption, SessionExercise, Workout, WorkoutWeek } from '@/types';
import { RecoveryGate } from '@/screens/recovery/SymptomCheck';
import { CardioCard, CooldownSection, InfoLink, SwapSheet, WarmupSection, todayIso, useSwapLabel } from './SessionExtras';

type T = (k: string, v?: Record<string, string | number>) => string;

const fmtRest = (sec: number, t: T) =>
  sec >= 120 && sec % 60 === 0 ? t('units.minutesShort', { n: sec / 60 }) : t('units.secondsShort', { n: sec });

/** What "Done as planned" logs: exactly the session's target. */
export const asPlanned = (e: SessionExercise): ExerciseResult => ({ sets: e.target.sets, reps: e.target.reps, weightKg: e.target.weightKg, struggled: false });

function useFormat() {
  const { t, num } = useI18n();
  /** "3 × 9 @ 22.5 kg" (or "3 × 12" for bodyweight) */
  const result = (r: Pick<ExerciseResult, 'sets' | 'reps' | 'weightKg' | 'perSet'>) =>
    (r.perSet?.length // logged set by set: each set as it was done
      ? r.perSet.map((s) => (s.weightKg ? t('workouts.setLine', { reps: s.reps, kg: num(s.weightKg, 1) }) : t('workouts.setLineBw', { reps: s.reps }))).join(', ')
      : r.weightKg ? t('workouts.target', { sets: r.sets, reps: r.reps, kg: num(r.weightKg, 1) }) : t('workouts.targetBw', { sets: r.sets, reps: r.reps }));
  return {
    result,
    target: (e: SessionExercise) => result(e.target),
    /** Why the target changed since last time: "+1 rep", "+2.5 kg", "Same as last time"… */
    reason: (e: SessionExercise) => t(`workouts.reason.${e.target.reason}`, { kg: num(e.weightStepKg ?? 0, 1) }),
  };
}

function useExerciseMap() {
  const q = useQuery(() => api.getExercises());
  return useMemo(() => new Map((q.data ?? []).map((e) => [e.id, e])), [q.data]);
}

const isDesktop = () => typeof window !== 'undefined' && window.matchMedia?.('(min-width: 1024px)').matches;

/** Week overview of the training program. Tapping a day opens that day's session (side panel on desktop). */
export function WorkoutPlan() {
  const { t, l, num, date } = useI18n();
  const q = useQuery(() => api.getWorkoutWeek());
  const exMap = useExerciseMap();
  const [selected, setSelected] = useState<string>();
  return (
    <AppShell title={t('nav.workouts')} sub={q.data ? t('workouts.programSub', { program: l(q.data.programName), week: q.data.weekNumber, total: q.data.totalWeeks }) : undefined}>
      <QueryView query={q}>
        {(w) => {
          const current = w.sessions.find((s) => s.id === selected) ?? w.sessions.find((s) => s.status === 'today') ?? w.sessions[0];
          const done = w.sessions.filter((s) => s.status === 'done').length;
          return (
            <>
              <div className="flex items-center justify-between lg:justify-end lg:gap-2">
                <Button variant="secondary" size="icon" icon={ChevronLeft} iconFlip aria-label={t('workouts.prevWeek')} />
                <strong className="min-w-32 text-center">{date(w.start)} – {date(w.end)}</strong>
                <Button variant="secondary" size="icon" icon={ChevronRight} iconFlip aria-label={t('workouts.nextWeek')} />
              </div>
              <ol className="m-0 grid list-none grid-cols-1 gap-2.5 p-0 lg:grid-cols-7">
                {(['sat', 'sun', 'mon', 'tue', 'wed', 'thu', 'fri'] as const).map((day) => {
                  const s = w.sessions.find((x) => x.day === day);
                  const cls = cn('flex min-h-[72px] w-full items-center gap-3.5 rounded-card px-4 py-3 text-start no-underline lg:min-h-[88px] lg:flex-col lg:items-start lg:gap-0.5 lg:rounded-lg',
                    !s ? 'hidden bg-neutral-100 text-neutral-700 lg:flex' : s.status === 'done' ? 'bg-sage-100 text-ink hover:text-ink' : s.status === 'today' ? 'bg-accent text-on-accent hover:text-on-accent' : 'bg-surface text-ink hover:bg-neutral-300 hover:text-ink',
                    s && s.id === current.id && s.status !== 'today' && 'lg:ring-2 lg:ring-inset lg:ring-accent-700');
                  const inner = (
                    <>
                      {s && <span className={cn('grid h-tap w-tap place-items-center rounded-full lg:hidden', s.status === 'done' ? 'bg-sage-600 text-bg' : s.status === 'today' ? 'bg-bg text-ink' : 'bg-bg')}><Icon as={s.status === 'done' ? Check : s.kind === 'cardio' ? HeartPulse : s.name.en.includes('Lower') ? Footprints : Dumbbell} /></span>}
                      <span className="flex flex-1 flex-col">
                        <span className="text-xs">{t(`enums.weekdayShort.${day}`)} {s && date(s.date, { day: 'numeric' })}</span>
                        <strong className="text-[15.5px]">{s ? l(s.name) : t('planReady.rest')}</strong>
                        {s && <span className="text-xs">{s.status === 'done' && s.summary ? t('workouts.doneMeta', { min: s.summary.minutes, done: s.summary.setsDone, total: s.summary.setsTotal }) : s.status === 'today' ? t('workouts.todayMeta', { min: s.estMinutes }) : t('units.minutesShort', { n: s.estMinutes })}</span>}
                      </span>
                      {s && <Icon as={ChevronRight} flip size={18} className="lg:hidden" />}
                    </>
                  );
                  return (
                    <li key={day}>
                      {s ? (
                        // A real link on phones (opens the day's page); on desktop it selects the day for the side panel.
                        <Link to={`/workouts/${s.id}`} aria-current={s.id === current.id ? 'true' : undefined} className={cls}
                          onClick={(ev) => { if (isDesktop()) { ev.preventDefault(); setSelected(s.id); } }}>{inner}</Link>
                      ) : <div className={cls}>{inner}</div>}
                    </li>
                  );
                })}
              </ol>
              <div className="flex items-center gap-2.5 text-[13px]"><ProgressBar value={done} max={w.sessions.length} label={t('workouts.weekProgress')} /><span className="whitespace-nowrap font-semibold">{t('workouts.doneOf', { done, total: w.sessions.length })}</span></div>
              {w.cardio.sessionsPerWeek > 0 && (
                <p className="m-0 flex flex-wrap items-center gap-x-2 text-[13px] text-neutral-800" title={l(w.cardio.why)}>
                  <Icon as={HeartPulse} size={16} className="text-warn-600" />{t('cardio.perWeek', { n: w.cardio.sessionsPerWeek })} · <Footprints size={16} aria-hidden />{t('cardio.steps', { n: num(w.cardio.stepsPerDay) })}
                </p>
              )}
              {w.deload.thisWeek ? (
                <p data-testid="deload-now" className="m-0 rounded-lg bg-sage-100 px-4 py-3 text-[13.5px] text-sage-900">
                  {w.deload.byCheckIn ? t('workouts.deloadCheckIn') : t('workouts.deloadNow', { sets: w.deload.setsMinus, rpe: w.deload.rpeMinus })}
                </p>
              ) : w.deload.week && w.deload.week > w.weekNumber ? <p className="m-0 text-[12.5px] text-neutral-700">{t('workouts.deload', { week: w.deload.week })}</p> : null}
              <div className="hidden lg:block"><SessionPanel s={current} exMap={exMap} onChanged={q.reload} /></div>
            </>
          );
        }}
      </QueryView>
    </AppShell>
  );
}

function ExerciseRow({ e, i, ex, result, onSwap }: { e: SessionExercise; i: number; ex?: Exercise; result?: ExerciseResult | null; onSwap?: () => void }) {
  const { t, l, num } = useI18n();
  const fmt = useFormat();
  const swapLabel = useSwapLabel();
  return (
    <li data-testid="exercise-row" className="flex flex-col gap-2 rounded-lg bg-surface px-4 pb-3.5 pt-4">
      <div className="flex items-start gap-3">
        <Link to={`/exercises/${e.exerciseId}`} className="flex min-w-0 flex-1 items-start gap-3 text-ink no-underline hover:text-ink">
          <ExerciseThumb ex={ex} n={i + 1} />
          <div className="min-w-0 flex-1">
            <strong className="block text-[15.5px] leading-snug">{l(ex?.name)}</strong>
            <div className="mt-1 flex flex-wrap gap-x-3 gap-y-0.5 text-[12.5px] text-neutral-800">
              <span><strong>{e.target.sets}</strong> × <strong>{e.reps === 'max' && (e.target.reason === 'start' || e.target.reason === 'findWeight') ? t('workouts.maxReps') : e.target.reps}</strong>{e.target.weightKg ? <> @ <strong>{num(e.target.weightKg, 1)}</strong> {t('units.kg')}</> : null}</span>
              <span>{t('workouts.range', { reps: e.reps === 'max' ? t('workouts.maxReps') : e.reps })}</span>
              <span>{t('workouts.rest', { t: fmtRest(e.restSec, t) })}</span>{e.rpe > 0 && <span>{t('workouts.rpe', { n: e.rpe })}</span>}
            </div>
            {result === undefined && <span className="mt-1.5 inline-block rounded-pill bg-accent-100 px-2.5 py-0.5 text-xs font-semibold text-accent-800">{fmt.reason(e)}</span>}
          </div>
        </Link>
        <InfoLink id={e.exerciseId} name={l(ex?.name)} />
      </div>
      {(e.swap || onSwap) && (
        <div className="flex flex-wrap items-center justify-between gap-2 ps-[68px]">
          {e.swap ? <SwapBadge label={swapLabel(e.swap)} /> : <span />}
          {onSwap && <Button variant="ghost" size="sm" icon={Repeat} aria-label={`${t('swap.button')}: ${l(ex?.name)}`} onClick={onSwap}>{t('swap.button')}</Button>}
        </div>
      )}
      {result !== undefined && (
        <div data-testid="logged-result" className={cn('ms-[68px] flex items-center gap-2 rounded-pill px-3 py-1.5 text-[12.5px]', result ? 'bg-sage-100 text-sage-900' : 'bg-neutral-100 text-neutral-800')}>
          {result ? <><Icon as={Check} size={15} className="text-sage-700" /><span>{t('logger.result', { result: fmt.result(result) })}{result.struggled && <> · {t('logger.struggledShort')}</>}</span></> : t('workouts.skipped')}
        </div>
      )}
    </li>
  );
}

/** Warm-up, the exercise list (each with Swap), cool-down and any cardio; once it's done, what was logged.
 *  Shared by the desktop panel and the day page. A rest day with cardio shows the cardio session. */
function SessionBody({ s, exMap, injuries, twoCols, onChanged }: { s: Workout; exMap: Map<string, Exercise>; injuries?: Injury[]; twoCols?: boolean; onChanged?: (newId?: string) => void }) {
  const { t } = useI18n();
  const [swapping, setSwapping] = useState<SessionExercise>();
  if (s.kind === 'cardio' && s.cardio) return <CardioCard w={s} c={s.cardio} exMap={exMap} />;
  if (!s.exercises.length) return <p className="m-0 text-neutral-800">{t('workouts.detailsSoon')}</p>;
  const log = s.status === 'done' ? s.log : undefined;
  const canSwap = s.status === 'today' || s.status === 'planned';
  return (
    <>
      {log && (
        <Card tone="sage" className="gap-2 p-4">
          <strong className="text-base">{t('workouts.whatYouDid')}</strong>
          <div className="flex flex-wrap gap-2 text-[12.5px]">
            <span className="rounded-pill bg-bg px-3 py-1 font-bold">{t('workouts.effortLogged', { n: log.effort })}</span>
            {s.summary && <span className="rounded-pill bg-bg px-3 py-1">{t('workouts.doneMeta', { min: s.summary.minutes, done: s.summary.setsDone, total: s.summary.setsTotal })}</span>}
            {s.summary && Object.entries(s.summary.painByInjury).map(([id, n]) => {
              const inj = injuries?.find((i) => i.id === id);
              return inj ? <span key={id} className="rounded-pill bg-bg px-3 py-1">{t('workouts.painAfter', { area: t(`body.${inj.region}`), n })}</span> : null;
            })}
          </div>
        </Card>
      )}
      {!log && <WarmupSection w={s} exMap={exMap} />}
      <ol className={cn('m-0 grid list-none gap-2.5 p-0', twoCols ? 'grid-cols-2' : 'lg:grid-cols-2')}>
        {s.exercises.map((e, i) => <ExerciseRow key={e.exerciseId} e={e} i={i} ex={exMap.get(e.exerciseId)} result={log ? log.results[e.exerciseId] ?? null : undefined}
          onSwap={canSwap ? () => setSwapping(e) : undefined} />)}
      </ol>
      {!canSwap && <p data-testid="past-locked" className="m-0 text-[13px] text-neutral-800">{t('workouts.pastLocked')}</p>}
      {s.exercises.some((e) => e.rpe > 0) && <p className="m-0 text-[12.5px] text-neutral-700">{t('workouts.rpeHelp')}</p>}
      <CooldownSection w={s} exMap={exMap} />
      {s.cardio && <CardioCard w={s} c={s.cardio} exMap={exMap} />}
      {swapping && <SwapSheet w={s} e={swapping} exMap={exMap} injuries={injuries ?? []} onClose={() => setSwapping(undefined)}
        onSwapped={(id) => { setSwapping(undefined); onChanged?.(id); }} />}
    </>
  );
}

function SessionPanel({ s, exMap, onChanged }: { s: Workout; exMap: Map<string, Exercise>; onChanged: () => void }) {
  const { t, l } = useI18n();
  return (
    <Card className="p-6">
      <div className="flex items-start justify-between gap-3">
        <h2 className="m-0 text-3xl">{l(s.name)}</h2>
        <div className="flex gap-2">
          <LinkButton to={`/workouts/${s.id}`} variant="secondary">{t('common.details')}</LinkButton>
          {s.status === 'today' && s.exercises.length > 0 && <LinkButton to={`/workouts/${s.id}/log`}>{t('workouts.start')}</LinkButton>}
        </div>
      </div>
      <SessionBody s={s} exMap={exMap} twoCols onChanged={onChanged} />
    </Card>
  );
}

/** One day's session: every exercise with sets × reps, weight, rest and target effort; what was logged once it's done.
 *  Previous / next arrows walk through the week's workouts. Only today's session can be started. */
export function Session() {
  const { id = '' } = useParams();
  const { t, l, date } = useI18n();
  const q = useQuery(() => Promise.all([api.getWorkout(id), api.getWorkoutWeek(), api.getInjuries()]), [id]);
  const exMap = useExerciseMap();
  const nav = useNavigate();
  // While the next day loads, show the loading state, not the previous day (whose arrows would point back here).
  const view = q.loading && q.data && q.data[0].id !== id ? { ...q, data: undefined } : q;
  const s = view.data?.[0];
  return (
    <AppShell back title={s ? l(s.name) : t('nav.workouts')} sub={s ? `${t(`enums.weekday.${s.day}`)} ${date(s.date)} · ${t('workouts.about', { min: s.estMinutes })}` : undefined}>
      <QueryView query={view}>
        {([s, week, injuries]) => (
          <RecoveryGate key={s.id} id={s.id} needCheck={s.status === 'today'}>
            <DayNav s={s} week={week} />
            {s.movedFrom && <p data-testid="moved-from" className="m-0 text-[13px] font-semibold text-neutral-800">{t('workouts.movedFrom', { day: t(`enums.weekday.${s.movedFrom}`) })}</p>}
            {s.kind === 'strength' && (
              <div className="flex flex-wrap gap-2">
                <span className="rounded-pill bg-neutral-100 px-3 py-1 text-xs">{t('workouts.nExercises', { n: s.exercises.length })}</span>
                <span className="rounded-pill bg-neutral-100 px-3 py-1 text-xs">{t('workouts.nSets', { n: s.exercises.reduce((a, e) => a + e.sets, 0) })}</span>
                <span className="rounded-pill bg-neutral-100 px-3 py-1 text-xs">{t('workouts.warmup', { n: s.warmupMinutes })}</span>
                {s.lighter && <span className="rounded-pill bg-sage-100 px-3 py-1 text-xs font-semibold text-sage-900">{t('workouts.lighter')}</span>}
              </div>
            )}
            <SessionBody s={s} exMap={exMap} injuries={injuries} onChanged={(newId) => (newId && newId !== s.id ? nav(`/workouts/${newId}`, { replace: true }) : q.reload())} />
            {s.status === 'today' && s.exercises.length > 0 && <LinkButton to={`/workouts/${s.id}/log`} size="lg" block className="lg:w-auto lg:self-start">{t('workouts.start')}</LinkButton>}
            {s.status === 'planned' && s.kind === 'strength' && <p className="m-0 text-[13px] text-neutral-800">{t('workouts.startOnDay', { day: t(`enums.weekday.${s.day}`) })}</p>}
            {s.status === 'planned' && s.kind === 'strength' && <MoveControls s={s} onMoved={q.reload} />}
            {s.status === 'missed' && <p className="m-0 text-[13px] text-neutral-800">{t('workouts.missed')}</p>}
          </RecoveryGate>
        )}
      </QueryView>
    </AppShell>
  );
}

/** "Do this workout today" and "Move to another day" for a session still to come this week. Days that don't work
 *  (another workout, or too close to a session for the same muscles) are shown with why. */
function MoveControls({ s, onMoved }: { s: Workout; onMoved: () => void }) {
  const { t, l, date } = useI18n();
  const toast = useToast();
  const q = useQuery(() => api.getMoveOptions(s.id), [s.id, s.date]);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const why = (o: MoveOption) => (o.why ? t(`workouts.moveWhy.${o.why}`, { day: t(`enums.weekday.${o.other?.day ?? o.day}`), name: o.other ? l(o.other.name) : '' }) : '');
  const move = async (o: MoveOption) => {
    setBusy(true);
    try {
      await api.moveWorkout(s.id, o.date);
      toast({ message: t('workouts.movedTo', { day: t(`enums.weekday.${o.day}`) }), tone: 'success' });
      setOpen(false);
      onMoved();
    } catch {
      toast({ message: t('common.saveFailed'), tone: 'error' });
    } finally {
      setBusy(false);
    }
  };
  const options = q.data ?? [];
  const today = options.find((o) => o.date === todayIso());
  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap gap-2">
        {today && <Button size="lg" icon={Dumbbell} disabled={busy || !today.ok} onClick={() => move(today)}>{t('workouts.doToday')}</Button>}
        <Button variant="secondary" size="lg" icon={CalendarDays} disabled={busy || !options.length} onClick={() => setOpen(true)}>{t('workouts.moveDay')}</Button>
        {s.movedFrom && <Button variant="ghost" size="lg" disabled={busy} onClick={() => api.moveWorkout(s.id, plannedDate(s)).then(onMoved, () => toast({ message: t('common.saveFailed'), tone: 'error' }))}>{t('workouts.moveBack', { day: t(`enums.weekday.${s.movedFrom}`) })}</Button>}
      </div>
      {today && !today.ok && <p data-testid="today-why" className="m-0 text-[13px] text-neutral-800">{why(today)}</p>}
      {open && (
        <div className="fixed inset-0 z-50 flex items-end justify-center bg-neutral-900/50 lg:items-center" role="dialog" aria-modal="true" aria-label={t('workouts.moveTitle', { name: l(s.name) })} onClick={() => setOpen(false)}>
          <div className="flex max-h-[90vh] w-full max-w-lg flex-col gap-3 overflow-auto rounded-t-[36px] bg-bg px-4 pb-7 pt-3 shadow-lg lg:rounded-card" onClick={(ev) => ev.stopPropagation()}>
            <span className="h-1.5 w-11 self-center rounded-pill bg-neutral-400 lg:hidden" />
            <div className="flex items-center justify-between gap-3"><h2 className="m-0 text-2xl">{t('workouts.moveTitle', { name: l(s.name) })}</h2><Button variant="secondary" size="icon" icon={X} aria-label={t('common.close')} onClick={() => setOpen(false)} /></div>
            <span className="text-[13.5px] text-neutral-800">{t('workouts.moveIntro')}</span>
            <ul className="m-0 flex list-none flex-col gap-2 p-0">
              {options.map((o) => (
                <li key={o.date}>
                  <button type="button" disabled={!o.ok || busy} onClick={() => move(o)} data-testid="move-option"
                    className={cn('flex min-h-[60px] w-full flex-col justify-center rounded-lg px-4 py-2.5 text-start', o.ok ? 'bg-surface hover:bg-neutral-300' : 'cursor-not-allowed bg-neutral-100 text-neutral-700')}>
                    <strong className="text-[15px]">{t(`enums.weekday.${o.day}`)} {date(o.date, { day: 'numeric' })}</strong>
                    {!o.ok && <span className="text-[12.5px]">{why(o)}</span>}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}

/** The program's own day for a moved session (the week starts on Saturday). */
function plannedDate(s: Workout): string {
  const order = ['sat', 'sun', 'mon', 'tue', 'wed', 'thu', 'fri'];
  const start = Date.parse(`${s.date}T00:00:00Z`) - order.indexOf(s.day) * 86_400_000;
  return new Date(start + order.indexOf(s.movedFrom ?? s.day) * 86_400_000).toISOString().slice(0, 10);
}

function DayNav({ s, week }: { s: Workout; week: WorkoutWeek }) {
  const { t } = useI18n();
  const i = week.sessions.findIndex((x) => x.id === s.id);
  const prev = week.sessions[i - 1];
  const next = week.sessions[i + 1];
  const arrow = (to: Workout | undefined, icon: typeof ChevronLeft, label: string) => (to
    ? <LinkButton to={`/workouts/${to.id}`} replace variant="secondary" size="icon" icon={icon} iconFlip aria-label={label} />
    : <Button variant="secondary" size="icon" icon={icon} iconFlip aria-label={label} disabled />);
  return (
    <nav aria-label={t('nav.workouts')} className="flex items-center justify-between gap-3 lg:justify-start">
      {arrow(prev, ChevronLeft, t('workouts.prevDay'))}
      <span className="text-center text-[13px] text-neutral-800 lg:min-w-48">{t('workouts.dayOf', { n: i + 1, total: week.sessions.length })}</span>
      {arrow(next, ChevronRight, t('workouts.nextDay'))}
    </nav>
  );
}

/** How-to page: demo media, video link, one-line description, steps, cues, mistakes, muscles, alternatives. */
export function ExerciseDetail() {
  const { id = '' } = useParams();
  const { t, l } = useI18n();
  const q = useQuery(() => Promise.all([api.getExercise(id), api.getPlan(), api.getSwaps()]), [id]);
  const toast = useToast();
  const [undoing, setUndoing] = useState(false);
  return (
    <AppShell back hideTabs title={q.data ? l(q.data[0].name) : ''} sub={q.data && q.data[0].type !== 'strength' ? t(`exercise.type.${q.data[0].type}`) : undefined}>
      <QueryView query={q}>
        {([ex, plan, swaps]) => {
          const swap = plan.injurySwaps.find((s) => s.toExerciseId === ex.id);
          const mine = swaps.find((s) => s.toExerciseId === ex.id);
          const marks = Object.fromEntries([...ex.muscles.primary.map((r) => [r, 'muscle']), ...ex.muscles.secondary.map((r) => [r, 'muscle2'])]) as Partial<Record<BodyRegion, RegionState>>;
          return (
            <div className="grid gap-5 lg:grid-cols-[1fr_1fr]">
              <div className="flex flex-col gap-4">
                <ExerciseMedia ex={ex} className="max-h-[60vh] lg:max-h-[440px]" />
                <p className="m-0 text-[15px] text-neutral-800">{l(ex.description)}</p>
                {ex.videoUrl && (
                  <a href={ex.videoUrl} target="_blank" rel="noopener noreferrer" className={cn(buttonClass('secondary', 'md'), 'self-start')}>
                    <Icon as={ExternalLink} size={18} />{t('exercise.watchVideo')}<span className="sr-only"> {t('common.newTab')}</span>
                  </a>
                )}
                {swap && <SwapBadge label={t('workouts.swappedFor', { area: t(`body.${swap.region}`) })} />}
                {mine && (
                  <Card tone="accent" className="gap-2" data-testid="my-swap">
                    <span className="text-[13.5px]">{t('exercise.swappedIn', { name: l(mine.fromName), why: l(mine.why) })}</span>
                    <Button variant="secondary" icon={Undo2} className="self-start" disabled={undoing} onClick={async () => {
                      setUndoing(true);
                      try {
                        await api.undoSwap(mine.id);
                        toast({ message: t('exercise.swapUndone', { name: l(mine.fromName) }), tone: 'success' });
                        q.reload();
                      } catch {
                        toast({ message: t('common.saveFailed'), tone: 'error' });
                      } finally {
                        setUndoing(false);
                      }
                    }}>{t('exercise.undoSwap', { name: l(mine.fromName) })}</Button>
                  </Card>
                )}
                <section><h2 className="m-0 mb-2 text-xl">{t('exercise.howTo')}</h2>
                  <ol className="m-0 flex flex-col gap-1.5 ps-5 text-[14.5px]">{ex.instructions.map((s, i) => <li key={i}>{l(s)}</li>)}</ol></section>
                {ex.mediaSource && (
                  <p className="m-0 text-xs text-neutral-700">
                    {t('exercise.credit')} <a href={ex.mediaSource.url} target="_blank" rel="noopener noreferrer">{ex.mediaSource.name}</a> · {ex.mediaSource.license}
                    {ex.mediaSource.note && <> · {l(ex.mediaSource.note)}</>}
                  </p>
                )}
              </div>
              <div className="flex flex-col gap-4">
                <Card tone="sage"><h3 className="m-0 text-base text-sage-800">{t('exercise.cues')}</h3>
                  {ex.cues.map((c, i) => <span key={i} className="flex gap-2.5 text-sm"><Icon as={Check} size={17} className="mt-0.5 text-sage-600" />{l(c)}</span>)}</Card>
                <Card tone="accent"><h3 className="m-0 text-base text-accent-800">{t('exercise.mistakes')}</h3>
                  {ex.mistakes.map((c, i) => <span key={i} className="flex gap-2.5 text-sm"><Icon as={X} size={17} className="mt-0.5 text-accent-600" />{l(c)}</span>)}</Card>
                <Card className="flex-row items-center gap-4">
                  <BodyMap view="front" marks={marks} width={110} showLabels={false} />
                  <div className="flex flex-col gap-2 text-[13.5px]"><h3 className="m-0 text-base">{t('exercise.muscles')}</h3><span>{l(ex.muscleNames)}</span></div>
                </Card>
                <section className="flex flex-col gap-2"><h2 className="m-0 text-xl">{t('exercise.alternatives')}</h2>
                  {ex.alternatives.map((a, i) => {
                    const equipmentKind = a.kind === 'equipment' || a.kind === 'noEquipment';
                    const inner = (
                      <>
                        {a.imageUrl
                          ? <ExerciseThumb ex={a} size={48} />
                          : <span className={cn('grid h-tap w-tap place-items-center rounded-full', a.kind === 'easier' ? 'bg-sage-200 text-sage-800' : equipmentKind ? 'bg-neutral-200 text-neutral-800' : 'bg-warn-100 text-warn-800')}><Icon as={a.kind === 'easier' ? ArrowDown : equipmentKind ? Dumbbell : Shield} size={18} /></span>}
                        <div className="flex-1 leading-tight"><strong className="block text-[14.5px]">{l(a.name)}</strong><span className="text-xs text-neutral-700">{a.kind === 'equipment' && a.equipment ? t('exercise.kind.equipmentWith', { equipment: l(a.equipment) }) : t(`exercise.kind.${a.kind}`)}</span></div>
                      </>
                    );
                    const cls = 'flex min-h-[60px] items-center gap-3 rounded-pill bg-surface py-2 pe-3 ps-2';
                    return a.exerciseId
                      ? <Link key={i} to={`/exercises/${a.exerciseId}`} data-testid="alternative" className={cn(cls, 'text-ink no-underline hover:bg-neutral-200 hover:text-ink')}>{inner}<Icon as={ChevronRight} size={18} flip className="text-neutral-600" /></Link>
                      : <div key={i} data-testid="alternative" className={cls}>{inner}</div>;
                  })}
                </section>
              </div>
            </div>
          );
        }}
      </QueryView>
    </AppShell>
  );
}

/**
 * The whole session on one page. Each exercise is logged in one tap ("Done as planned"), or one row when something
 * was different. "Finish workout" logs everything untouched as planned, then asks one effort question and the pain check.
 */
export function WorkoutLogger() {
  const { id = '' } = useParams();
  const nav = useNavigate();
  const { t, l, num } = useI18n();
  const q = useQuery(() => Promise.all([api.getWorkout(id), api.getExercises(), api.getInjuries()]), [id]);
  const toast = useToast();
  const [saving, setSaving] = useState(false);
  const key = `rafeqi.logger.${id}.`;
  const [results, setResults] = useSessionState<Record<string, ExerciseResult>>(`${key}results`, {});
  const [finished, setFinished] = useSessionState(`${key}finished`, false);
  const [effort, setEffort] = useSessionState<number | null>(`${key}effort`, null);
  const [editing, setEditing] = useState<string | null>(null);
  const [swapping, setSwapping] = useState<SessionExercise>();
  const [pain, setPain] = useState<Record<string, number>>({});
  const [flags, setFlags] = useState<string[]>(['none']);
  // Exercise results go to the server one after another, and "Save & finish" waits for the last one. Sent at the same
  // time, two saves could each start today's log on the server, or a finish could arrive first and log the exercise as
  // planned (the late save is then refused because the session is finished).
  const queue = useRef<Promise<unknown>>(Promise.resolve());
  const send = (save: () => Promise<unknown>) => { queue.current = queue.current.then(save, save); };
  useEffect(() => { if (finished) window.scrollTo?.(0, 0); }, [finished]);

  return (
    <AppShell back hideTabs title={q.data ? l(q.data[0].name) : ''}>
      <RecoveryGate id={id} needCheck={!finished}>
      <QueryView query={q}>
        {([w, exs, injuries]) => {
          const active = injuries.filter((i) => i.status !== 'resolved');
          const main = active[0];
          const exMap = new Map(exs.map((e) => [e.id, e]));
          const log = (exerciseId: string, r: ExerciseResult | null) => {
            const next = { ...results };
            if (r) next[exerciseId] = r; else delete next[exerciseId];
            setResults(next);
            send(() => api.logExercise(w.id, exerciseId, r).catch(() => toast({ message: t('common.saveFailed'), tone: 'error' })));
          };

          if (finished) {
            const redFlag = flags.some((f) => f !== 'none');
            const prevPain = main?.painLog.at(-2)?.pain;
            const done = Object.values(results).filter((r) => r.sets > 0);
            const beat = w.exercises.filter((e) => {
              const r = results[e.exerciseId]; const last = e.lastTime;
              return r && last && r.sets > 0 && (r.weightKg > last.weightKg || (r.weightKg === last.weightKg && r.reps > last.reps));
            }).length;
            return (
              <div className="mx-auto flex w-full max-w-xl flex-col gap-4">
                <h2 className="m-0 text-2xl">{t('logger.doneTitle')}</h2>
                <div className="grid grid-cols-3 gap-2 text-center">
                  {[[num(done.reduce((a, r) => a + r.sets, 0)), t('logger.setsLogged')], [`${done.length}/${w.exercises.length}`, t('logger.exercises')], [num(beat), t('logger.beatLastTime')]].map(([v, k]) => (
                    <div key={k} className="rounded-lg bg-sage-100 px-1.5 py-3.5"><span className="block font-heading text-2xl">{v}</span><span className="text-xs">{k}</span></div>
                  ))}
                </div>
                <Card>
                  <strong className="flex items-center gap-2.5"><Icon as={Dumbbell} className="text-accent-700" />{t('logger.effortQ')}</strong>
                  <ScalePicker label={t('logger.effortLabel')} values={[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]} value={effort ?? undefined} onChange={setEffort} />
                  <div className="flex justify-between text-[11.5px] text-neutral-700"><span>{t('logger.effort1')}</span><span>{t('logger.effort10')}</span></div>
                </Card>
                {active.map((inj) => (
                  <Card key={inj.id}>
                    <strong className="flex items-center gap-2.5"><Icon as={Bandage} className="text-warn-600" />{t('logger.painQ', { area: t(`body.${inj.region}`) })}</strong>
                    <ScalePicker label={t('logger.painLabel')} values={[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]} value={pain[inj.id]} dangerFrom={6} onChange={(v) => setPain({ ...pain, [inj.id]: v })} />
                    <div className="flex justify-between text-[11.5px] text-neutral-700"><span>{t('logger.pain0')}</span><span>{t('logger.pain10')}</span></div>
                    <span className="text-[13px]">{t('logger.anyOfThese')}</span>
                    <ChipGroup label={t('logger.anyOfThese')} options={(['sharpPain', 'swelling', 'numbness', 'none'] as const).map((f) => ({ id: f, label: t(`redFlags.${f}`) }))}
                      value={flags} onChange={(v) => setFlags(v.at(-1) === 'none' || v.length === 0 ? ['none'] : v.filter((x) => x !== 'none'))} />
                  </Card>
                ))}
                {main && !redFlag && pain[main.id] !== undefined && prevPain !== undefined && pain[main.id] < prevPain && (
                  <div className="flex items-start gap-3 rounded-lg bg-sage-100 px-4 py-4 text-sm text-sage-900"><Icon as={TrendingDown} />{t('logger.painDown', { prev: prevPain })}</div>
                )}
                {effort === null && <p className="m-0 text-[13px] text-neutral-800">{t('logger.pickEffort')}</p>}
                <Button size="lg" disabled={effort === null || saving} onClick={async () => {
                  if (effort === null) return;
                  setSaving(true);
                  await queue.current.catch(() => undefined);
                  const saved = await api.finishWorkout(w.id, { effort, results: Object.fromEntries(Object.entries(results).filter(([, r]) => r.sets > 0)) }, pain, flags.filter((f) => f !== 'none'))
                    .catch(() => { toast({ message: t('common.saveFailed'), tone: 'error' }); return null; });
                  setSaving(false);
                  if (!saved) return;
                  const { paused } = saved;
                  clearSessionState(key);
                  // A paused area rebuilds the plan, so the warning comes first; it also shows for pain of 6 or more.
                  const warnFor = paused[0] ?? (main && (redFlag || Object.values(pain).some((p) => p >= 6)) ? main.id : undefined);
                  nav(warnFor ? `/injuries/${warnFor}/warning` : `/workouts/${w.id}`, { replace: true });
                }}>{t('logger.saveFinish')}</Button>
              </div>
            );
          }

          if (!w.exercises.length) return <p>{t('workouts.detailsSoon')}</p>;
          const loggedCount = w.exercises.filter((e) => results[e.exerciseId]).length;
          return (
            <div className="mx-auto flex w-full max-w-xl flex-col gap-3.5">
              <div className="flex items-center gap-2.5 text-[13px]">
                <ProgressBar value={loggedCount} max={w.exercises.length} label={t('logger.progress', { done: loggedCount, total: w.exercises.length })} />
                <span className="whitespace-nowrap font-semibold">{t('logger.progress', { done: loggedCount, total: w.exercises.length })}</span>
              </div>
              <WarmupSection w={w} exMap={exMap} />
              <ol className="m-0 flex list-none flex-col gap-3 p-0">
                {w.exercises.map((e) => (
                  <LogCard key={e.exerciseId} e={e} ex={exMap.get(e.exerciseId)} result={results[e.exerciseId]} editing={editing === e.exerciseId}
                    onEdit={() => setEditing(e.exerciseId)} onCancel={() => setEditing(null)}
                    onLog={(r) => { log(e.exerciseId, r); setEditing(null); }}
                    onSwap={results[e.exerciseId] || w.status !== 'today' ? undefined : () => setSwapping(e)} />
                ))}
              </ol>
              <CooldownSection w={w} exMap={exMap} />
              {w.cardio && <CardioCard w={w} c={w.cardio} exMap={exMap} />}
              {swapping && <SwapSheet w={w} e={swapping} exMap={exMap} injuries={injuries} onClose={() => setSwapping(undefined)} onSwapped={(newId) => {
                setSwapping(undefined);
                if (newId && newId !== w.id) { moveSessionState(`rafeqi.logger.${w.id}.`, `rafeqi.logger.${newId}.`); nav(`/workouts/${newId}/log`, { replace: true }); }
                else q.reload();
              }} />}
              <p className="m-0 text-[12.5px] text-neutral-700">{t('logger.finishHint')}</p>
              <div className="flex gap-2.5">
                <Button variant="danger" size="lg" icon={Zap} onClick={() => setFinished(true)}>{t('logger.pain')}</Button>
                <Button size="lg" icon={Check} className="flex-1" onClick={() => {
                  const all = { ...results };
                  for (const e of w.exercises) {
                    if (!all[e.exerciseId]) { all[e.exerciseId] = asPlanned(e); const planned = all[e.exerciseId]; send(() => api.logExercise(w.id, e.exerciseId, planned).catch(() => undefined)); }
                  }
                  setResults(all); setEditing(null); setFinished(true);
                }}>{t('logger.finish')}</Button>
              </div>
            </div>
          );
        }}
      </QueryView>
      </RecoveryGate>
    </AppShell>
  );
}

function LogCard({ e, ex, result, editing, onEdit, onCancel, onLog, onSwap }: {
  e: SessionExercise; ex?: Exercise; result?: ExerciseResult; editing: boolean;
  onEdit: () => void; onCancel: () => void; onLog: (r: ExerciseResult | null) => void; onSwap?: () => void;
}) {
  const { t, l } = useI18n();
  const fmt = useFormat();
  const swapLabel = useSwapLabel();
  const name = l(ex?.name);
  return (
    <li data-testid="log-card" className={cn('flex flex-col gap-3 rounded-card p-4', result && !editing ? 'bg-sage-100' : 'bg-surface')}>
      <div className="flex items-center gap-3">
        <Link to={`/exercises/${e.exerciseId}`} className="flex min-w-0 flex-1 items-center gap-3 text-ink no-underline hover:text-ink">
          <ExerciseThumb ex={ex} size={56} />
          <span className="flex min-w-0 flex-col gap-0.5 leading-tight">
            <strong className="text-[15.5px]">{name}</strong>
            <span className="text-[13px] text-neutral-800">{t('logger.targetLine', { target: fmt.target(e) })} <span className="text-neutral-700">· {fmt.reason(e)}</span></span>
            {e.lastTime && <span className="text-xs text-neutral-700">{t('logger.lastTime', { result: fmt.result(e.lastTime) })}{e.lastTime.struggled && <> · {t('logger.struggledShort')}</>}</span>}
          </span>
        </Link>
        <InfoLink id={e.exerciseId} name={name} />
      </div>
      {(e.swap || onSwap) && (
        <div className="flex flex-wrap items-center justify-between gap-2">
          {e.swap ? <SwapBadge label={swapLabel(e.swap)} /> : <span />}
          {onSwap && <Button variant="ghost" size="sm" icon={Repeat} aria-label={`${t('swap.button')}: ${name}`} onClick={onSwap}>{t('swap.button')}</Button>}
        </div>
      )}
      {editing ? (
        <ResultEditor initial={result ?? asPlanned(e)} name={name} onSave={onLog} onCancel={onCancel} />
      ) : result ? (
        <div className="flex items-center gap-2">
          <span className="flex min-w-0 flex-1 items-center gap-2 text-[14px] font-semibold text-sage-900">
            <Icon as={Check} size={18} className="text-sage-700" />
            <span>{result.sets > 0 ? t('logger.result', { result: fmt.result(result) }) : t('workouts.skipped')}{result.struggled && <span className="font-normal"> · {t('logger.struggledShort')}</span>}</span>
          </span>
          <Button variant="ghost" size="icon" icon={Pencil} aria-label={t('logger.editResult', { name })} onClick={onEdit} />
          <Button variant="ghost" size="icon" icon={Undo2} aria-label={`${t('logger.undo')}: ${name}`} onClick={() => onLog(null)} />
        </div>
      ) : (
        <div className="flex gap-2">
          <Button size="lg" icon={Check} className="flex-1" aria-label={`${t('logger.doneAsPlanned')}: ${name}`} onClick={() => onLog(asPlanned(e))}>{t('logger.doneAsPlanned')}</Button>
          <Button variant="secondary" size="lg" icon={Pencil} aria-label={t('logger.editResult', { name })} onClick={onEdit}>{t('common.edit')}</Button>
        </div>
      )}
    </li>
  );
}

/** One row: sets done, reps (one number), weight, and "struggled on the last set". Or "Log each set": one row per set
 *  (prefilled from the row), each with its own reps and weight. */
function ResultEditor({ initial, name, onSave, onCancel }: { initial: ExerciseResult; name: string; onSave: (r: ExerciseResult) => void; onCancel: () => void }) {
  const { t } = useI18n();
  const [v, setV] = useState({ sets: String(initial.sets), reps: String(initial.reps), weightKg: String(initial.weightKg) });
  const [struggled, setStruggled] = useState(initial.struggled);
  const [each, setEach] = useState(!!initial.perSet?.length);
  const [rows, setRows] = useState(() => (initial.perSet?.length ? initial.perSet : Array.from({ length: initial.sets }, () => ({ reps: initial.reps, weightKg: initial.weightKg })))
    .map((s) => ({ reps: String(s.reps), weightKg: String(s.weightKg) })));
  const parse = (s: string) => Number(s.trim().replace(',', '.').replace(/[٠-٩]/g, (d) => String('٠١٢٣٤٥٦٧٨٩'.indexOf(d))));
  const badReps = (s: string) => !(Number.isInteger(parse(s)) && parse(s) >= 0 && parse(s) <= 100);
  const badKg = (s: string) => !(s.trim() !== '' && parse(s) >= 0 && parse(s) <= 500);
  const sets = parse(v.sets), reps = parse(v.reps), weightKg = parse(v.weightKg);
  const bad = {
    sets: !(Number.isInteger(sets) && sets >= 0 && sets <= 20),
    reps: badReps(v.reps),
    weightKg: badKg(v.weightKg),
  };
  const rowsBad = rows.some((r) => badReps(r.reps) || badKg(r.weightKg));
  const invalid = each ? rowsBad : Object.values(bad).some(Boolean);
  const startEach = (on: boolean) => {
    if (on && !bad.sets) { // prefill one row per set from the single row
      setRows(Array.from({ length: sets }, (_, i) => rows[i] ?? { reps: v.reps, weightKg: v.weightKg }));
    }
    setEach(on);
  };
  const save = () => {
    if (!each) {
      onSave({ sets, reps: sets ? reps : 0, weightKg: sets ? Math.round(weightKg * 4) / 4 : 0, struggled: sets > 0 && struggled });
      return;
    }
    const perSet = rows.map((r) => ({ reps: parse(r.reps), weightKg: Math.round(parse(r.weightKg) * 4) / 4 }));
    const top = Math.max(0, ...perSet.map((s) => s.weightKg));
    const atTop = perSet.filter((s) => s.weightKg === top).map((s) => s.reps);
    onSave({ sets: perSet.length, reps: atTop.length ? Math.min(...atTop) : 0, weightKg: top, struggled: perSet.length > 0 && struggled, perSet });
  };
  const fields = [['sets', t('logger.sets'), 'numeric'], ['reps', t('logger.reps'), 'numeric'], ['weightKg', t('logger.weightKg'), 'decimal']] as const;
  const input = (value: string, invalidField: boolean, label: string, mode: 'numeric' | 'decimal', onChange: (s: string) => void) => (
    <TextInput aria-label={label} inputMode={mode} enterKeyHint="done" value={value} invalid={invalidField} className="px-3 text-center text-lg font-semibold tabular"
      onFocus={(ev) => ev.target.select()} onChange={(ev) => onChange(ev.target.value)} />
  );
  return (
    <form className="flex flex-col gap-3" aria-label={t('logger.editResult', { name })} onSubmit={(ev) => { ev.preventDefault(); if (!invalid) save(); }}>
      {each ? (
        <ol className="m-0 flex list-none flex-col gap-2 p-0" data-testid="set-rows">
          {rows.map((r, i) => (
            <li key={i} className="grid grid-cols-[4.5rem_1fr_1fr] items-end gap-2">
              <span className="pb-3 text-[13px] font-semibold text-neutral-800">{t('logger.setN', { n: i + 1 })}</span>
              <label className="flex min-w-0 flex-col gap-1 text-xs text-neutral-800">{t('logger.reps')}
                {input(r.reps, badReps(r.reps), `${t('logger.setN', { n: i + 1 })}: ${t('logger.reps')}`, 'numeric', (s) => setRows(rows.map((x, j) => (j === i ? { ...x, reps: s } : x))))}
              </label>
              <label className="flex min-w-0 flex-col gap-1 text-xs text-neutral-800">{t('logger.weightKg')}
                {input(r.weightKg, badKg(r.weightKg), `${t('logger.setN', { n: i + 1 })}: ${t('logger.weightKg')}`, 'decimal', (s) => setRows(rows.map((x, j) => (j === i ? { ...x, weightKg: s } : x))))}
              </label>
            </li>
          ))}
          <li className="flex flex-wrap gap-2">
            <Button variant="secondary" size="sm" disabled={rows.length >= 20} onClick={() => setRows([...rows, rows.at(-1) ?? { reps: v.reps, weightKg: v.weightKg }])}>{t('logger.addSet')}</Button>
            <Button variant="ghost" size="sm" disabled={!rows.length} onClick={() => setRows(rows.slice(0, -1))}>{t('logger.removeSet')}</Button>
          </li>
        </ol>
      ) : (
        <div className="grid grid-cols-3 gap-2">
          {fields.map(([k, label, mode]) => (
            <label key={k} className="flex min-w-0 flex-col gap-1 text-xs text-neutral-800">{label}
              {input(v[k], bad[k], label, mode, (s) => setV({ ...v, [k]: s }))}
            </label>
          ))}
        </div>
      )}
      <Toggle checked={each} onChange={startEach} label={<span className="text-[13px]">{t('logger.logEachSet')}</span>} />
      <Toggle checked={struggled} onChange={setStruggled} label={<span className="text-[13px]">{t('logger.struggled')}</span>} />
      <div className="flex gap-2">
        <Button type="submit" className="flex-1" disabled={invalid}>{t('logger.saveResult')}</Button>
        <Button variant="secondary" onClick={onCancel}>{t('common.cancel')}</Button>
      </div>
    </form>
  );
}

/** useState that survives leaving the page (e.g. opening an exercise's how-to mid-workout). */
function useSessionState<T>(key: string, initial: T) {
  const [value, setValue] = useState<T>(() => {
    try { const raw = sessionStorage.getItem(key); return raw ? (JSON.parse(raw) as T) : initial; } catch { return initial; }
  });
  useEffect(() => { try { sessionStorage.setItem(key, JSON.stringify(value)); } catch { /* not persisted */ } }, [key, value]);
  return [value, setValue] as const;
}

/** Keeps what was logged when a "from now on" swap gives the session a new id. */
function moveSessionState(from: string, to: string) {
  try {
    Object.keys(sessionStorage).filter((k) => k.startsWith(from)).forEach((k) => {
      sessionStorage.setItem(to + k.slice(from.length), sessionStorage.getItem(k) ?? '');
      sessionStorage.removeItem(k);
    });
  } catch { /* nothing to keep */ }
}

function clearSessionState(prefix: string) {
  try { Object.keys(sessionStorage).filter((k) => k.startsWith(prefix)).forEach((k) => sessionStorage.removeItem(k)); } catch { /* ignore */ }
}
