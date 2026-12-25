import { useState } from 'react';
import { Navigate, useNavigate, useParams } from 'react-router-dom';
import type { LucideIcon } from 'lucide-react';
import {
  Flame, BicepsFlexed, RefreshCw, Dumbbell, Building2, House, PersonStanding, CircleCheck, HeartHandshake, Ruler, X, Sparkles,
  User as UserIcon, Target, Bandage, HeartPulse, Utensils, Lock, MoonStar, Armchair, Footprints, HardHat, Scale, Salad,
} from 'lucide-react';
import {
  BodyMap, Button, Card, ChipGroup, Field, FlowShell, Icon, NumberStepper, QueryView, ScalePicker, Segmented, TextInput, cn, inRange, useToast, type RegionState,
} from '@/components';
import { useI18n } from '@/i18n';
import { api, ApiError } from '@/data/api';
import { useQuery } from '@/data/useQuery';
import { useSession } from '@/data/session';
import type { BodyRegion, Experience, InjuryInput, PlanMode, QuestionnaireAnswers } from '@/types';
import { CaloriesStep } from '@/screens/onboarding/CaloriesStep';
import { todayIso } from '@/screens/workouts/SessionExtras';
import { ALLERGIES, DAILY_ACTIVITY, EXPERIENCE, FOODS, GOALS_BY_MODE, HEALTH_KEYS, PLAN_MODES, INJURY_TYPES, LOCATIONS, MIN_BMI_TO_LOSE, MOVEMENTS, PACES, PREGNANCY_STAGES, REGION_LIST, RESTRICTIONS, sideOf } from '@/constants';

export const ONBOARDING_STEPS = ['about', 'goal', 'training', 'injuries', 'health', 'food', 'calories', 'review'] as const;
type StepId = (typeof ONBOARDING_STEPS)[number];
/** Nutrition only skips the injuries step (and its training step is just the daily-activity question). */
export const stepsFor = (mode: PlanMode): readonly StepId[] => (mode === 'nutrition' ? ONBOARDING_STEPS.filter((s) => s !== 'injuries') : ONBOARDING_STEPS);
/** Switching from nutrition only to a full plan in Profile asks only these, then builds the new plan. */
const SWITCH_STEPS: readonly StepId[] = ['goal', 'training', 'injuries'];

type StepProps = { a: QuestionnaireAnswers; set: (patch: Partial<QuestionnaireAnswers>) => void; switching?: boolean };

/** /onboarding: picks up at the step the person reached last time. */
export function OnboardingStart() {
  const q = useQuery(() => api.getOnboarding());
  return q.data ? <Navigate to={`/onboarding/${q.data.step}`} replace /> : <QueryView query={q}>{() => null}</QueryView>;
}

/** Onboarding questionnaire: 8 steps. Each step is saved when you tap Next, so you can stop and come back. */
export function Onboarding() {
  const q = useQuery(() => api.getOnboarding());
  return q.data ? <OnboardingFlow initial={q.data.answers} /> : <div className="p-5"><QueryView query={q}>{() => null}</QueryView></div>;
}

/** Profile → "What you want from Rafeqi" → full plan: the goal, training and injuries questions, then the new plan. */
export function SwitchToFull() {
  const q = useQuery(() => api.getOnboarding());
  if (!q.data) return <div className="p-5"><QueryView query={q}>{() => null}</QueryView></div>;
  const a = q.data.answers;
  return <OnboardingFlow initial={{ ...a, planMode: 'full', goal: GOALS_BY_MODE.full.includes(a.goal) ? a.goal : 'loseFat' }} switching />;
}

function OnboardingFlow({ initial, switching = false }: { initial: QuestionnaireAnswers; switching?: boolean }) {
  const { step = switching ? 'goal' : 'about' } = useParams<{ step: StepId }>();
  const nav = useNavigate();
  const { t } = useI18n();
  const toast = useToast();
  const { refresh, user } = useSession();
  const [a, setA] = useState<QuestionnaireAnswers>(initial);
  const [saving, setSaving] = useState(false);
  const steps = switching ? SWITCH_STEPS : stepsFor(a.planMode);
  const base = switching ? '/profile/plan-mode/full' : '/onboarding';
  const idx = steps.indexOf(step as StepId);
  // Nutrition only has no injuries step: an old resume point there goes on to the health step.
  if (idx < 0) return <Navigate to={`${base}/${step === 'injuries' && !switching ? 'health' : steps[0]}`} replace />;
  const set = (patch: Partial<QuestionnaireAnswers>) => setA((prev) => ({ ...prev, ...patch }));
  const go = (i: number) => nav(`${base}/${steps[i]}`);
  const isLast = idx === steps.length - 1;
  const nutritionTraining = step === 'training' && a.planMode === 'nutrition';
  const Step = { about: AboutStep, goal: GoalStep, training: TrainingStep, injuries: InjuriesStep, health: HealthStep, food: FoodStep, calories: CaloriesPage, review: ReviewStep }[step as StepId];
  const next = async () => {
    setSaving(true);
    try {
      if (switching && isLast) { // nothing is saved until here: the answers and the new plan go together
        await api.switchPlanMode(a); await refresh();
        toast({ message: t('profile.modeSaved'), tone: 'success' });
        nav('/plan-ready', { replace: true });
      } else if (switching) go(idx + 1);
      else if (isLast) { await api.completeOnboarding(); await refresh(); nav('/onboarding/generating'); }
      else {
        await api.saveOnboardingStep(step as Exclude<StepId, 'review'>, a);
        // Health answers changed from Profile: the backend has just rebuilt the plan (kidney disease, pregnancy…).
        if (step === 'health' && user?.onboardingComplete && JSON.stringify(a.health) !== JSON.stringify(initial.health)) {
          toast({ message: t('onboarding.health.planUpdated'), tone: 'success' });
        }
        // Other calories chosen from Profile: the backend has just built the new plan, so there is nothing left to review.
        if (step === 'calories' && user?.hasPlan && JSON.stringify(a.calories) !== JSON.stringify(initial.calories)) {
          await refresh();
          toast({ message: t('onboarding.calories.saved'), tone: 'success' });
          nav('/');
          return;
        }
        // Editing from Profile with a lower back "after surgery" and no recovery yet: go straight to the surgery setup
        // (it lives on the injury's own page, which was too hard to find). First-time onboarding has no plan yet, so
        // the Home card's set-up link takes over there.
        if (step === 'injuries' && user?.onboardingComplete && needsSurgerySetup(a)) {
          const [recovery, injuries] = await Promise.all([api.getRecovery(), api.getInjuries()]);
          const back = injuries.find((i) => i.region === 'lowerBack' && i.status !== 'resolved');
          if (!recovery && back) { nav(`/injuries/${back.id}/recovery`); return; }
        }
        go(idx + 1);
      }
    } catch (e) {
      // 409 recovery_exists: the injuries step left out an injury that has a recovery plan (removed only from its own page)
      const recovery = e instanceof ApiError && e.status === 409 && e.detail === 'recovery_exists';
      const calories = step === 'calories' && e instanceof ApiError ? CALORIE_ERRORS[String(e.detail)] : undefined;
      toast({ message: t(calories ? `onboarding.calories.error.${calories}` : recovery ? 'onboarding.recoveryExists' : isUnderweightError(e) ? 'onboarding.goal.underweight' : 'onboarding.saveFailed'), tone: 'error' });
    } finally {
      setSaving(false);
    }
  };

  return (
    <FlowShell
      title={t(nutritionTraining ? 'onboarding.training.titleNutrition' : `onboarding.${step}.title`)}
      intro={t(nutritionTraining ? 'onboarding.training.introNutrition' : `onboarding.${step}.intro`)}
      step={idx + 1} total={steps.length}
      onBack={idx > 0 ? () => go(idx - 1) : switching ? () => nav('/profile/plan-mode') : undefined}
      onNext={next}
      nextLabel={switching && isLast ? t('profile.modeBuild') : isLast ? t('onboarding.review.build') : undefined}
      nextDisabled={saving || (step === 'about' && !aboutValid(a)) || (step === 'goal' && a.goal === 'loseFat' && underweight(a))
        || (step === 'food' && !amountsValid(a)) || (step === 'health' && !surgeryDateValid(a)) || (step === 'training' && (!a.dailyActivity || (a.planMode === 'full' && !a.experience)))}
      footerNote={isLast && !switching ? t('onboarding.review.buildNote') : undefined}
    >
      <Step a={a} set={set} switching={switching} />
    </FlowShell>
  );
}

/** The same ranges the backend checks (backend/app/schemas/onboarding.py AboutIn). */
export const ABOUT_RANGES = { age: [18, 90], heightCm: [130, 220], weightKg: [35, 250], waistCm: [50, 180] } as const;

const aboutValid = (a: QuestionnaireAnswers) =>
  inRange(a.age, ...ABOUT_RANGES.age) && inRange(a.heightCm, ...ABOUT_RANGES.heightCm) && inRange(a.weightKg, ...ABOUT_RANGES.weightKg)
  && (a.waistCm === undefined || inRange(a.waistCm, ...ABOUT_RANGES.waistCm));

/** What the backend answers when it can't save the chosen calories (api/onboarding.py save_calories). */
const CALORIE_ERRORS: Record<string, string> = {
  needs_doctor_ok: 'doctor', calories_locked: 'changed', calories_too_low: 'changed', onboarding_incomplete: 'incomplete', no_meals_fit: 'meals',
};

/** The amounts question: every box may be empty (no limit). The same ranges as the backend (schemas/onboarding.py MonthlyAmounts). */
const AMOUNTS = [
  { key: 'chickenKg', max: 30, step: 0.5, eg: 5 }, { key: 'meatKg', max: 30, step: 0.5, eg: 1 },
  { key: 'fishKg', max: 30, step: 0.5, eg: 1 }, { key: 'eggsPerDay', max: 12, step: 1, eg: 4 },
  { key: 'yogurtCupsPerWeek', max: 30, step: 1, eg: 3 }, { key: 'wheyScoopsPerWeek', max: 30, step: 1, eg: 7 },
] as const;
const amountsValid = (a: QuestionnaireAnswers) => AMOUNTS.every(({ key, max, step }) => {
  const v = a.food.monthlyAmounts[key];
  return v === null || (inRange(v, 0, max) && (step < 1 || Number.isInteger(v)));
});

/** A BMI under 18.5: "lose fat" can't be chosen (the backend refuses it too). */
export const underweight = (a: QuestionnaireAnswers) =>
  a.weightKg !== undefined && a.heightCm !== undefined && a.weightKg / (a.heightCm / 100) ** 2 < MIN_BMI_TO_LOSE;
/** The backend's refusal, e.g. when newer logged weights are under the limit. */
export const isUnderweightError = (e: unknown) => e instanceof ApiError && e.detail === 'underweight_no_deficit';

/** Every number starts empty with an "e.g." placeholder: type it, or use − and +. */
function AboutStep({ a, set }: StepProps) {
  const { t } = useI18n();
  const R = ABOUT_RANGES;
  return (
    <>
      <Field label={t('onboarding.about.sex')}>
        <Segmented label={t('onboarding.about.sex')} value={a.sex} onChange={(sex) => set({ sex })} options={[{ id: 'male', label: t('enums.sex.male') }, { id: 'female', label: t('enums.sex.female') }]} />
      </Field>
      <Field label={t('onboarding.about.age')} hint={t('onboarding.about.adultsOnly')}>
        <NumberStepper label={t('onboarding.about.age')} value={a.age} min={R.age[0]} max={R.age[1]} placeholder={30} onChange={(age) => set({ age })} unit={t('units.years')}
          rangeError={(v) => (v < 18 ? t('onboarding.about.under18') : undefined)} />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label={t('onboarding.about.height')}><NumberStepper label={t('onboarding.about.height')} value={a.heightCm} min={R.heightCm[0]} max={R.heightCm[1]} placeholder={170} onChange={(heightCm) => set({ heightCm })} unit={t('units.cm')} /></Field>
        <Field label={t('onboarding.about.weight')}><NumberStepper label={t('onboarding.about.weight')} value={a.weightKg} step={0.5} digits={1} min={R.weightKg[0]} max={R.weightKg[1]} placeholder={80} onChange={(weightKg) => set({ weightKg })} unit={t('units.kg')} /></Field>
      </div>
      <Field label={<>{t('onboarding.about.waist')} <span className="text-neutral-700">· {t('common.optional')}</span></>} hint={<span className="flex gap-1.5"><Icon as={Ruler} size={14} />{t('onboarding.about.waistHint')}</span>}>
        <NumberStepper label={t('onboarding.about.waist')} value={a.waistCm} min={R.waistCm[0]} max={R.waistCm[1]} placeholder={90} onChange={(waistCm) => set({ waistCm })} unit={t('units.cm')} />
      </Field>
    </>
  );
}

function OptionCard({ selected, onClick, icon, title, sub, disabled }: { selected: boolean; onClick: () => void; icon: LucideIcon; title: string; sub?: string; disabled?: boolean }) {
  return (
    <button type="button" role="radio" aria-checked={selected} onClick={onClick} disabled={disabled}
      className={cn('flex min-h-[68px] items-center gap-3.5 rounded-lg border-2 px-4 py-2.5 text-start', selected ? 'border-accent-700 bg-accent-100' : 'border-transparent bg-surface', !selected && !disabled && 'hover:bg-neutral-300', disabled && 'cursor-not-allowed opacity-60')}>
      <span className={cn('grid h-tap w-tap shrink-0 place-items-center rounded-full', selected ? 'bg-accent text-on-accent' : 'bg-bg')}><Icon as={icon} /></span>
      <span className="flex-1"><strong className="block text-base">{title}</strong>{sub && <span className="text-[13px] text-neutral-800">{sub}</span>}</span>
      {selected && <Icon as={CircleCheck} className="text-accent-700" />}
    </button>
  );
}

/** A full plan or nutrition only. */
export function PlanModeChoice({ value, onChange }: { value: PlanMode; onChange: (mode: PlanMode) => void }) {
  const { t } = useI18n();
  const icons: Record<PlanMode, LucideIcon> = { full: Dumbbell, nutrition: Salad };
  return (
    <div role="radiogroup" aria-label={t('onboarding.goal.mode')} className="flex flex-col gap-2.5" data-testid="plan-mode">
      {PLAN_MODES.map((m) => <OptionCard key={m} selected={value === m} onClick={() => onChange(m)} icon={icons[m]} title={t(`enums.planMode.${m}`)} sub={t(`onboarding.goal.modeSub.${m}`)} />)}
    </div>
  );
}

/** The plan mode is the first question, at sign-up only: afterwards it changes in Profile ("What you want from Rafeqi"). */
export function GoalStep({ a, set, switching }: StepProps) {
  const { t } = useI18n();
  const { user } = useSession();
  const icons: Record<string, LucideIcon> = { loseFat: Flame, buildMuscle: BicepsFlexed, recomp: RefreshCw, strength: Dumbbell, maintain: Scale };
  const modeShown = !switching && !user?.onboardingComplete;
  const noLoss = underweight(a);
  const setMode = (planMode: PlanMode) => set({ planMode, ...(GOALS_BY_MODE[planMode].includes(a.goal) ? {} : { goal: 'loseFat' as const }) });
  return (
    <>
      {modeShown && (
        <>
          <h2 className="m-0 text-base">{t('onboarding.goal.mode')}</h2>
          <PlanModeChoice value={a.planMode} onChange={setMode} />
          <h2 className="m-0 mt-2 text-base">{t('onboarding.goal.goalFor')}</h2>
        </>
      )}
      <div role="radiogroup" aria-label={t('onboarding.goal.title')} className="flex flex-col gap-2.5">
        {GOALS_BY_MODE[a.planMode].map((g) => {
          const off = noLoss && g === 'loseFat';
          return <OptionCard key={g} selected={a.goal === g && !off} disabled={off} onClick={() => set({ goal: g })} icon={icons[g]} title={t(`enums.goal.${g}`)} sub={t(`onboarding.goal.sub.${g}`)} />;
        })}
      </div>
      {noLoss && <p role="note" data-testid="underweight-note" className="m-0 rounded-lg bg-accent-100 px-4 py-3 text-[13.5px] text-accent-900">{t('onboarding.goal.underweight')}</p>}
      {a.goal === 'loseFat' && !noLoss && <PaceChoice a={a} set={set} />}
    </>
  );
}

/** Only fat loss has a pace: the other goals' calories don't depend on it (nutrition.yaml goal). */
function PaceChoice({ a, set }: StepProps) {
  const { t } = useI18n();
  return (
    <>
      <h2 className="m-0 mt-2 text-base">{t('onboarding.goal.pace')}</h2>
      <div role="radiogroup" aria-label={t('onboarding.goal.pace')} className="grid grid-cols-3 gap-2">
        {PACES.map((p) => (
          <button key={p} type="button" role="radio" aria-checked={a.pace === p} onClick={() => set({ pace: p })}
            className={cn('flex min-h-16 flex-col items-center justify-center rounded-md px-1 text-sm font-semibold', a.pace === p ? 'bg-accent font-bold text-on-accent' : 'bg-surface hover:bg-neutral-300')}>
            {t(`enums.pace.${p}`)}<span className="text-[11.5px] font-normal">{t(`onboarding.goal.paceRate.${p}`)}</span>
          </button>
        ))}
      </div>
      <p className="m-0 text-[12.5px] text-neutral-700">{t('onboarding.goal.paceHint')}</p>
    </>
  );
}

const dayIcons: Record<string, LucideIcon> = { sitting: Armchair, onFeet: Footprints, active: HardHat };

/** "Your day outside training" (nutrition only: "Your usual day", the whole training step). */
export function DailyActivityField({ a, set }: StepProps) {
  const { t } = useI18n();
  const label = t(a.planMode === 'nutrition' ? 'onboarding.training.dailyNutrition' : 'onboarding.training.daily');
  return (
    <Field label={label} hint={a.dailyActivity ? undefined : t('onboarding.training.dailyPick')}>
      <div role="radiogroup" aria-label={label} className="flex flex-col gap-2.5">
        {DAILY_ACTIVITY.map((d) => <OptionCard key={d} selected={a.dailyActivity === d} onClick={() => set({ dailyActivity: d })} icon={dayIcons[d]}
          title={t(`enums.dailyActivity.${d}`)} sub={t(`onboarding.training.dailySub.${d}`)} />)}
      </div>
    </Field>
  );
}

function TrainingStep({ a, set }: StepProps) {
  const { t } = useI18n();
  const locIcons: Record<string, LucideIcon> = { gym: Building2, homeDumbbells: House, bodyweight: PersonStanding };
  if (a.planMode === 'nutrition') return <DailyActivityField a={a} set={set} />;
  return (
    <>
      <Field label={t('onboarding.training.experience')} hint={a.experience ? t(`onboarding.training.expHint.${a.experience}`) : t('onboarding.training.expPick')}>
        <Segmented label={t('onboarding.training.experience')} value={a.experience as Experience} onChange={(experience) => set({ experience })} options={EXPERIENCE.map((e) => ({ id: e, label: t(`enums.experience.${e}`) }))} />
      </Field>
      <Field label={t('onboarding.training.days')}>
        <ScalePicker label={t('onboarding.training.days')} values={[2, 3, 4, 5, 6]} value={a.daysPerWeek} onChange={(v) => set({ daysPerWeek: v as QuestionnaireAnswers['daysPerWeek'] })} />
      </Field>
      <Field label={t('onboarding.training.length')}>
        <Segmented label={t('onboarding.training.length')} value={a.sessionMinutes} onChange={(sessionMinutes) => set({ sessionMinutes })}
          options={([45, 60, 75, 90] as const).map((m) => ({ id: m, label: t('units.minutesShort', { n: m }) }))} />
      </Field>
      <Field label={t('onboarding.training.location')}>
        <div role="radiogroup" aria-label={t('onboarding.training.location')} className="flex flex-col gap-2">
          {LOCATIONS.map((l) => (
            <button key={l} type="button" role="radio" aria-checked={a.location === l} onClick={() => set({ location: l })}
              className={cn('flex min-h-14 items-center gap-3 rounded-pill border-2 px-4 font-semibold', a.location === l ? 'border-accent-700 bg-accent-100 font-bold' : 'border-transparent bg-surface hover:bg-neutral-300')}>
              <Icon as={locIcons[l]} />{t(`enums.location.${l}`)}{a.location === l && <Icon as={CircleCheck} className="ms-auto text-accent-700" />}
            </button>
          ))}
        </div>
      </Field>
      <DailyActivityField a={a} set={set} />
    </>
  );
}

/** Also reused by the injury add/edit screen. */
export function InjuryDetailsForm({ value, onChange }: { value: InjuryInput; onChange: (v: InjuryInput) => void }) {
  const { t } = useI18n();
  return (
    <div className="flex flex-col gap-4">
      {sideOf(value.region) !== 'none' && (
        <Field label={t('injury.side')}>
          <Segmented label={t('injury.side')} value={value.side} onChange={(side) => onChange({ ...value, side })}
            options={(['left', 'right', 'both'] as const).map((s) => ({ id: s, label: t(`enums.side.${s}`) }))} />
        </Field>
      )}
      <Field label={t('injury.type')}>
        <ChipGroup label={t('injury.type')} options={INJURY_TYPES.map((x) => ({ id: x, label: t(`enums.injuryType.${x}`) }))} value={[value.type]} onChange={(v) => v.length && onChange({ ...value, type: v[v.length - 1] })} />
      </Field>
      <Field label={t('injury.severity', { n: value.severity })} hint={<span className="flex justify-between"><span>{t('injury.mild')}</span><span>{t('injury.severe')}</span></span>}>
        <ScalePicker label={t('injury.severityLabel')} values={[1, 2, 3, 4, 5]} value={value.severity} onChange={(v) => onChange({ ...value, severity: v as InjuryInput['severity'] })} />
      </Field>
      <Field label={t('injury.movements')}>
        <ChipGroup label={t('injury.movements')} options={MOVEMENTS.map((m) => ({ id: m, label: t(`enums.movement.${m}`) }))} value={value.painfulMovements} onChange={(painfulMovements) => onChange({ ...value, painfulMovements })} />
      </Field>
      <Field label={t('injury.restrictions')}>
        <ChipGroup label={t('injury.restrictions')} options={RESTRICTIONS.map((m) => ({ id: m, label: t(`enums.restriction.${m}`) }))} value={value.restrictions} onChange={(restrictions) => onChange({ ...value, restrictions })} />
      </Field>
    </div>
  );
}

/** A lower back marked "after surgery": the surgery recovery setup should follow. */
export const needsSurgerySetup = (a: QuestionnaireAnswers) => a.injuries.some((i) => i.region === 'lowerBack' && i.type === 'postSurgery');

function InjuriesStep({ a, set }: StepProps) {
  const { t } = useI18n();
  const { user } = useSession();
  const selected = a.injuries.map((i) => i.region);
  const toggle = (region: BodyRegion) => set({
    injuries: selected.includes(region)
      ? a.injuries.filter((i) => i.region !== region)
      : [...a.injuries, { region, side: sideOf(region), type: 'unsure', severity: 2, painfulMovements: [], restrictions: [] }],
  });
  const marks = Object.fromEntries(selected.map((r) => [r, 'select'])) as Partial<Record<BodyRegion, RegionState>>;
  return (
    <>
      <div className="flex justify-around rounded-card bg-surface py-3.5">
        <BodyMap view="front" marks={marks} onToggle={toggle} width={138} />
        <BodyMap view="back" marks={marks} onToggle={toggle} width={138} />
      </div>
      <details className="rounded-lg bg-neutral-100 px-4 py-2">
        <summary className="min-h-tap cursor-pointer content-center text-sm font-semibold">{t('onboarding.injuries.pickFromList')}</summary>
        <div className="flex flex-wrap gap-2 pb-2">
          <ChipGroup label={t('onboarding.injuries.pickFromList')} options={REGION_LIST.map((r) => ({ id: r, label: t(`body.${r}`) }))} value={selected} onChange={(next) => {
            const added = next.find((r) => !selected.includes(r)); const removed = selected.find((r) => !next.includes(r));
            toggle((added ?? removed)!);
          }} />
        </div>
      </details>
      {a.injuries.length === 0 && <Button variant="ghost" className="self-start" onClick={() => set({ injuries: [] })}>{t('onboarding.injuries.none')}</Button>}
      {a.injuries.map((inj, i) => (
        <Card key={inj.region} className="gap-4">
          <div className="flex items-center justify-between"><h3 className="m-0 text-xl">{t(`body.${inj.region}`)}</h3>
            <Button variant="secondary" size="icon" icon={X} aria-label={t('common.remove')} onClick={() => toggle(inj.region)} /></div>
          <InjuryDetailsForm value={inj} onChange={(v) => set({ injuries: a.injuries.map((x, j) => (j === i ? v : x)) })} />
          {inj.region === 'lowerBack' && inj.type === 'postSurgery' && (
            <p data-testid="surgery-note" className="m-0 rounded-lg bg-sage-100 px-4 py-3 text-[13.5px] font-semibold text-sage-900">
              {t(user?.onboardingComplete ? 'onboarding.injuries.surgeryNoteNext' : 'onboarding.injuries.surgeryNoteLater')}
            </p>
          )}
        </Card>
      ))}
    </>
  );
}

/** Empty, or a day in the last year (the backend checks it too). */
const surgeryDateValid = (a: QuestionnaireAnswers) => {
  const d = a.health.surgeryDate;
  return !d || (d <= todayIso() && Date.parse(todayIso()) - Date.parse(d) <= 365 * 86_400_000);
};

function HealthStep({ a, set }: StepProps) {
  const { t } = useI18n();
  const anyYes = HEALTH_KEYS.some((k) => a.health[k]);
  return (
    <>
      {HEALTH_KEYS.map((k) => (
        <div key={k} className="flex items-center gap-3 rounded-lg bg-surface py-2.5 pe-2.5 ps-4">
          <span className="flex-1 text-[14.5px] leading-snug">{t(`onboarding.health.q.${k}`)}</span>
          <Segmented className="min-h-tap shrink-0" label={t(`onboarding.health.q.${k}`)} value={a.health[k] ? 'yes' : 'no'}
            onChange={(v) => set({ health: { ...a.health, [k]: v === 'yes', ...(k === 'pregnancy' && v === 'no' ? { pregnancyStage: null } : {}), ...(k === 'recentSurgery' && v === 'no' ? { surgeryDate: null, surgeryCleared: false } : {}) } })}
            options={[{ id: 'no', label: t('common.no') }, { id: 'yes', label: t('common.yes') }]} />
        </div>
      ))}
      {a.health.pregnancy && (
        <div role="radiogroup" aria-label={t('onboarding.health.stage')} data-testid="pregnancy-stage" className="flex flex-col gap-2 rounded-lg bg-surface px-4 py-3">
          <span className="text-[14.5px] font-semibold">{t('onboarding.health.stage')}</span>
          <div className="flex flex-wrap gap-2">
            {PREGNANCY_STAGES.map((st) => (
              <button key={st} type="button" role="radio" aria-checked={a.health.pregnancyStage === st} onClick={() => set({ health: { ...a.health, pregnancyStage: st } })}
                className={cn('min-h-tap rounded-pill px-4 text-sm font-semibold', a.health.pregnancyStage === st ? 'bg-accent text-on-accent' : 'bg-bg hover:bg-neutral-300')}>
                {t(`onboarding.health.stages.${st}`)}
              </button>
            ))}
          </div>
          <span className="text-xs text-neutral-700">{t('onboarding.health.stageNote')}</span>
        </div>
      )}
      {a.health.recentSurgery && (
        <div data-testid="surgery-follow-up" className="flex flex-col gap-3 rounded-lg bg-surface px-4 py-3">
          <Field label={t('onboarding.health.surgery.date')} htmlFor="health-surgery-date" error={surgeryDateValid(a) ? undefined : t('onboarding.health.surgery.dateRange')}>
            <TextInput id="health-surgery-date" type="date" dir="ltr" className="text-start" max={todayIso()} value={a.health.surgeryDate ?? ''}
              onChange={(e) => set({ health: { ...a.health, surgeryDate: e.target.value || null } })} />
          </Field>
          <div className="flex items-center gap-3">
            <span className="flex-1 text-[14.5px] leading-snug">{t('onboarding.health.surgery.cleared')}</span>
            <Segmented className="min-h-tap shrink-0" label={t('onboarding.health.surgery.cleared')} value={a.health.surgeryCleared ? 'yes' : 'no'}
              onChange={(v) => set({ health: { ...a.health, surgeryCleared: v === 'yes' } })} options={[{ id: 'no', label: t('common.no') }, { id: 'yes', label: t('common.yes') }]} />
          </div>
          <span className="text-xs text-neutral-700">{t('onboarding.health.surgery.note')}</span>
        </div>
      )}
      {anyYes && (
        <div role="status" className="flex items-start gap-3 rounded-lg bg-accent-100 px-4 py-4 text-accent-900">
          <Icon as={HeartHandshake} className="text-accent-700" />
          <div className="text-sm"><strong className="mb-0.5 block text-[15px]">{t('onboarding.health.yesTitle')}</strong>{t('onboarding.health.yesBody')}</div>
        </div>
      )}
      <p className="m-0 flex gap-1.5 text-xs text-neutral-700"><Icon as={Lock} size={14} />{t('onboarding.health.private')}</p>
    </>
  );
}

function FoodStep({ a, set }: StepProps) {
  const { t } = useI18n();
  const f = a.food;
  const setFood = (patch: Partial<QuestionnaireAnswers['food']>) => set({ food: { ...f, ...patch } });
  return (
    <>
      <Field label={t('onboarding.food.meals')}>
        <Segmented label={t('onboarding.food.meals')} value={f.mealsPerDay} onChange={(mealsPerDay) => setFood({ mealsPerDay })} options={([2, 3, 4, 5] as const).map((n) => ({ id: n, label: String(n) }))} />
      </Field>
      <Field label={t('onboarding.food.dislikes')}><ChipGroup label={t('onboarding.food.dislikes')} options={FOODS.map((x) => ({ id: x, label: t(`enums.food.${x}`) }))} value={f.dislikes} onChange={(dislikes) => setFood({ dislikes })} /></Field>
      <Field label={t('onboarding.food.allergies')}>
        <ChipGroup label={t('onboarding.food.allergies')} options={ALLERGIES.map((x) => ({ id: x, label: t(`enums.allergy.${x}`) }))} value={f.allergies}
          onChange={(v) => setFood({ allergies: v.at(-1) === 'none' ? ['none'] : v.filter((x) => x !== 'none') })} />
      </Field>
      <Field label={t('onboarding.food.fasting')}>
        <ChipGroup label={t('onboarding.food.fasting')} options={(['ramadan', 'intermittent'] as const).map((x) => ({ id: x, label: t(`enums.fasting.${x}`) }))} value={f.fasting} onChange={(fasting) => setFood({ fasting })} />
      </Field>
      <Field label={t('onboarding.food.cooking')}>
        <Segmented label={t('onboarding.food.cooking')} value={f.cookingMinutes} onChange={(cookingMinutes) => setFood({ cookingMinutes })} options={([15, 30, 60] as const).map((m) => ({ id: m, label: t(`onboarding.food.cook.${m}`) }))} />
      </Field>
      <Field label={t('onboarding.food.variety')} hint={t(`onboarding.food.varietyHint.${f.mealVariety}`)}>
        <Segmented label={t('onboarding.food.variety')} value={f.mealVariety} onChange={(mealVariety) => setFood({ mealVariety })} options={(['simple', 'varied'] as const).map((x) => ({ id: x, label: t(`enums.mealVariety.${x}`) }))} />
      </Field>
      <Field label={<>{t('onboarding.food.amounts')} <span className="text-neutral-700">· {t('common.optional')}</span></>} hint={t('onboarding.food.amountsHint')}>
        <div className="grid grid-cols-2 gap-3" data-testid="monthly-amounts">
          {AMOUNTS.map(({ key, max, step, eg }) => {
            const label = t(`onboarding.food.amount.${key}`);
            return (
              <div key={key} className="flex min-w-0 flex-col gap-1">
                <span className="text-[13px] text-neutral-800">{label}</span>
                <NumberStepper label={label} value={f.monthlyAmounts[key] ?? undefined} min={0} max={max} step={step} digits={step < 1 ? 1 : 0} placeholder={eg}
                  onChange={(v) => setFood({ monthlyAmounts: { ...f.monthlyAmounts, [key]: v ?? null } })} />
              </div>
            );
          })}
        </div>
      </Field>
    </>
  );
}

/** "Lose fat · Steady", "Build muscle", "Nutrition only · Keep my weight" (only fat loss has a pace). */
export function goalText(t: ReturnType<typeof useI18n>['t'], a: Pick<QuestionnaireAnswers, 'planMode' | 'goal' | 'pace'>): string {
  const goal = a.goal !== 'loseFat' ? t(`enums.goal.${a.goal}`) : `${t(`enums.goal.${a.goal}`)} · ${t(`enums.pace.${a.pace}`)}`;
  return a.planMode === 'nutrition' ? t('onboarding.review.goalValueNutrition', { goal }) : goal;
}

const CaloriesPage = ({ a, set }: StepProps) => <CaloriesStep value={a.calories} onChange={(calories) => set({ calories })} />;

function ReviewStep({ a }: StepProps) {
  const { t, num } = useI18n();
  const nav = useNavigate();
  const anyYes = HEALTH_KEYS.some((k) => a.health[k]);
  const nutrition = a.planMode === 'nutrition';
  const all: { step: StepId; icon: LucideIcon; value: string }[] = [
    { step: 'about', icon: UserIcon, value: t('onboarding.review.aboutValue', { sex: t(`enums.sex.${a.sex}`), age: a.age ?? '—', height: a.heightCm ?? '—', weight: a.weightKg === undefined ? '—' : num(a.weightKg, 1), waist: a.waistCm ?? '—' }) },
    { step: 'goal', icon: Target, value: goalText(t, a) },
    { step: 'training', icon: nutrition ? Footprints : Dumbbell, value: nutrition ? t(`enums.dailyActivity.${a.dailyActivity}`)
      : t('onboarding.review.trainingValue', { exp: t(`enums.experience.${a.experience}`), days: a.daysPerWeek, min: a.sessionMinutes, where: t(`enums.location.${a.location}`) }) },
    { step: 'injuries', icon: Bandage, value: a.injuries.length ? a.injuries.map((i) => `${t(`body.${i.region}`)} · ${t(`enums.injuryType.${i.type}`)} · ${i.severity}/5`).join(' — ') : t('onboarding.review.noInjuries') },
    { step: 'health', icon: HeartPulse, value: t(anyYes ? 'onboarding.review.healthFlag' : 'onboarding.review.healthClear') },
    { step: 'food', icon: Utensils, value: t('onboarding.review.foodValue', { meals: a.food.mealsPerDay }) },
    { step: 'calories', icon: Flame, value: a.calories.calorieChoice === null ? t('onboarding.review.caloriesRecommended') : t('onboarding.review.caloriesValue', { n: num(a.calories.calorieChoice) }) },
  ];
  const rows = nutrition ? all.filter((r) => r.step !== 'injuries') : all;
  return (
    <div className="flex flex-col gap-2.5">
      {rows.map((r) => (
        <div key={r.step} className="flex items-center gap-3 rounded-lg bg-surface py-3 pe-2 ps-4">
          <Icon as={r.icon} className="text-accent-700" />
          <div className="min-w-0 flex-1"><strong className="block text-sm">{t(nutrition && r.step === 'training' ? 'onboarding.training.titleNutrition' : `onboarding.${r.step}.title`)}</strong><span className="text-[13px] text-neutral-800">{r.value}</span></div>
          <Button variant="ghost" size="sm" onClick={() => nav(`/onboarding/${r.step}`)}>{t('common.edit')}</Button>
        </div>
      ))}
      {a.food.fasting.includes('ramadan') && <p className="m-0 flex gap-1.5 text-xs text-neutral-700"><Icon as={MoonStar} size={14} />{t('onboarding.review.ramadanNote')}</p>}
      <p className="m-0 flex gap-1.5 text-xs text-neutral-700"><Icon as={Sparkles} size={14} />{t('onboarding.review.changeLater')}</p>
    </div>
  );
}
