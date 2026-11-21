import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Check, Stethoscope } from 'lucide-react';
import { AppShell, Button, Card, Checkbox, Field, FlowShell, Icon, NumberStepper, QueryView, Segmented, TextInput, Toggle, cn, inRange, useToast } from '@/components';
import { useI18n } from '@/i18n';
import { api, ApiError } from '@/data/api';
import { useQuery } from '@/data/useQuery';
import { todayIso } from '@/screens/workouts/SessionExtras';
import type { LocalizedText, Recovery, RecoveryExclusion, RecoveryLimits, RecoveryStage } from '@/types';

const EXCLUSIONS: RecoveryExclusion[] = ['fusion', 'multi_level', 'revision', 'csf_leak', 'infection', 'prior_weakness'];
const STAGES: RecoveryStage[] = ['R0', 'R1', 'R2'];
const DATE_FIELDS = ['noBendingUntil', 'noTwistingUntil', 'noDrivingUntil', 'noSwimmingUntil'] as const;

/** Radio-style row (a button with role radio), like the injury status picker. */
function Choice({ checked, disabled, onClick, title, sub }: { checked: boolean; disabled?: boolean; onClick: () => void; title: string; sub?: string }) {
  return (
    <button type="button" role="radio" aria-checked={checked} disabled={disabled} onClick={onClick}
      className={cn('flex min-h-14 flex-col items-start justify-center gap-0.5 rounded-lg px-4 py-2.5 text-start disabled:cursor-not-allowed disabled:opacity-60',
        checked ? 'bg-accent-100 font-bold text-accent-800 ring-2 ring-inset ring-accent-700' : 'bg-surface font-semibold')}>
      <span className="text-[15px]">{title}</span>{sub && <span className="text-[12.5px] font-normal text-neutral-700">{sub}</span>}
    </button>
  );
}

/** The surgeon's or physio's numbers. Every field is optional; the numbers are typed (Arabic digits work). */
export function LimitsForm({ value, onChange }: { value: RecoveryLimits; onChange: (v: RecoveryLimits) => void }) {
  const { t } = useI18n();
  const set = (patch: Partial<RecoveryLimits>) => onChange({ ...value, ...patch });
  const num = (key: 'maxLiftKg' | 'maxSittingMin' | 'walkingMinPerDay', min: number, max: number, unit: string, digits = 0) => (
    <Field label={t(`recovery.limits.${key}`)} hint={t('recovery.limits.optional')}>
      <NumberStepper label={t(`recovery.limits.${key}`)} value={value[key]} min={min} max={max} digits={digits} step={digits ? 0.5 : 5} unit={unit} start={key === 'maxLiftKg' ? 5 : 20}
        onChange={(v) => set({ [key]: v })} />
    </Field>
  );
  return (
    <div className="flex flex-col gap-4" data-testid="limits-form">
      {num('maxLiftKg', 0, 100, t('units.kg'), 1)}
      {num('maxSittingMin', 1, 600, t('units.minutesUnit'))}
      {num('walkingMinPerDay', 1, 300, t('units.minutesUnit'))}
      {DATE_FIELDS.map((k) => (
        <Field key={k} label={t(`recovery.limits.${k}`)} hint={t('recovery.limits.optional')} htmlFor={`limit-${k}`}>
          <TextInput id={`limit-${k}`} type="date" dir="ltr" className="text-start" value={value[k] ?? ''} onChange={(e) => set({ [k]: e.target.value || undefined })} />
        </Field>
      ))}
      <Toggle checked={!!value.physioExercisesGiven} onChange={(v) => set({ physioExercisesGiven: v || undefined })} label={t('recovery.limits.physioExercisesGiven')} />
    </div>
  );
}

const limitsOk = (l: RecoveryLimits) => (l.maxLiftKg === undefined || inRange(l.maxLiftKg, 0, 100)) && (l.maxSittingMin === undefined || inRange(l.maxSittingMin, 1, 600))
  && (l.walkingMinPerDay === undefined || inRange(l.walkingMinPerDay, 1, 300));

/** What the API said when it refused: the wording from the rules for "coming soon" and the exclusions. */
function useRefusal() {
  const { t, l } = useI18n();
  const toast = useToast();
  return (e: unknown) => {
    const d = e instanceof ApiError && e.detail && typeof e.detail === 'object' ? (e.detail as { error?: string; message?: LocalizedText }) : undefined;
    const code = e instanceof ApiError && typeof e.detail === 'string' ? e.detail : d?.error;
    toast({ message: d?.message ? l(d.message) : code === 'recovery_locked' ? t('recovery.locked') : code === 'recovery_exists' ? t('recovery.exists') : t('common.saveFailed'), tone: 'error' });
  };
}

/** /injuries/:id/recovery. No recovery yet: the setup, step by step (procedure and date; has a surgeon told you what you
 *  may do; the exclusion questions; the limits; what may you do now). A recovery already set up: its date and limits. */
export function RecoverySetup() {
  const { id = '' } = useParams();
  const q = useQuery(() => Promise.all([api.getInjury(id), api.getRecovery()]), [id]);
  return (
    <QueryView query={q}>
      {([injury, recovery]) => (recovery && recovery.injuryId === id ? <RecoveryEdit r={recovery} /> : <SetupSteps injuryId={id} region={injury.region} />)}
    </QueryView>
  );
}

function RecoveryEdit({ r }: { r: Recovery }) {
  const { t } = useI18n();
  const nav = useNavigate();
  const refused = useRefusal();
  const [limits, setLimits] = useState<RecoveryLimits>(r.limits);
  const [date, setDate] = useState(r.startDate);
  const locked = !!r.hold;
  // Once the recovery has started the date can't move to a later day (the API answers 422 already_started).
  const started = r.status !== 'planned';
  const tooLate = started && date > todayIso();
  return (
    <AppShell back hideTabs title={t('recovery.editTitle')}>
      <div className="mx-auto flex w-full max-w-xl flex-col gap-4">
        {locked && <p role="alert" className="m-0 rounded-lg bg-warn-100 px-4 py-3 text-[13.5px] text-warn-800">{t('recovery.locked')}</p>}
        <Field label={t('recovery.surgeryDate')} hint={started ? t('recovery.alreadyStarted') : undefined} error={tooLate ? t('recovery.alreadyStarted') : undefined} htmlFor="surgery-date">
          <TextInput id="surgery-date" type="date" dir="ltr" className="text-start" value={date} max={started ? todayIso() : undefined} onChange={(e) => setDate(e.target.value)} />
        </Field>
        <LimitsForm value={limits} onChange={setLimits} />
        <Button size="lg" disabled={locked || !date || tooLate || !limitsOk(limits)} onClick={() => api.updateRecovery(r.id, limits, date).then(() => nav('/', { replace: true }), refused)}>{t('common.save')}</Button>
      </div>
    </AppShell>
  );
}

function SetupSteps({ injuryId, region }: { injuryId: string; region: string }) {
  const { t } = useI18n();
  const nav = useNavigate();
  const refused = useRefusal();
  const [step, setStep] = useState(0);
  const [date, setDate] = useState(todayIso());
  const [told, setTold] = useState<boolean>();
  const [excluded, setExcluded] = useState<RecoveryExclusion[]>([]);
  const [limits, setLimits] = useState<RecoveryLimits>({});
  const [stage, setStage] = useState<RecoveryStage>('R0');
  const [busy, setBusy] = useState(false);
  const future = date > todayIso();
  const lumbar = region === 'lowerBack';
  const total = 5;
  // The exclusions never block: path A only moves on with a clearance anyway; they're kept with the recovery.
  const blocked = [!date || !lumbar, told !== true, false, !limitsOk(limits), busy][step];

  const start = async () => {
    setBusy(true);
    try {
      await api.startRecovery({ injuryId, protocol: 'lumbar_microdiscectomy', path: 'A', kind: 'surgery', startDate: date, stage: future ? 'R0' : stage, limits, exclusions: excluded });
      nav('/', { replace: true });
    } catch (e) { refused(e); } finally { setBusy(false); }
  };
  const toggleExcluded = (x: RecoveryExclusion) => setExcluded(excluded.includes(x) ? excluded.filter((e) => e !== x) : [...excluded, x]);

  return (
    <FlowShell title={t(`recovery.setup.title${step}`)} step={step + 1} total={total} onBack={step > 0 ? () => setStep(step - 1) : () => nav(-1)}
      onNext={step === total - 1 ? start : () => setStep(step + 1)} nextLabel={step === total - 1 ? t('recovery.setup.start') : undefined} nextDisabled={blocked}>
      {step === 0 && (
        <>
          <p className="m-0 text-[14px] text-neutral-800">{t('recovery.setup.intro')}</p>
          <div role="radiogroup" aria-label={t('recovery.setup.procedure')} className="flex flex-col gap-2">
            <Choice checked title={t('recovery.setup.microdiscectomy')} onClick={() => undefined} />
            <Choice checked={false} disabled title={t('recovery.setup.otherSurgery')} sub={t('recovery.setup.nextUpdate')} onClick={() => undefined} />
            <Choice checked={false} disabled title={t('recovery.setup.seriousInjury')} sub={t('recovery.setup.nextUpdate')} onClick={() => undefined} />
          </div>
          {!lumbar && <p role="alert" className="m-0 rounded-lg bg-attn-100 px-4 py-3 text-[13.5px] text-attn-800">{t('recovery.setup.lumbarOnly')}</p>}
          <Field label={t('recovery.surgeryDate')} hint={future ? t('recovery.setup.futureNote') : t('recovery.setup.dateHint')} htmlFor="surgery-date">
            <TextInput id="surgery-date" type="date" dir="ltr" className="text-start" value={date} onChange={(e) => setDate(e.target.value)} />
          </Field>
        </>
      )}
      {step === 1 && (
        <>
          <p className="m-0 text-[15px]">{t('recovery.setup.told')}</p>
          <Segmented label={t('recovery.setup.told')} value={told === undefined ? '' : told ? 'yes' : 'no'} onChange={(v) => setTold(v === 'yes')}
            options={[{ id: 'yes', label: t('common.yes') }, { id: 'no', label: t('common.no') }]} />
          {told === false && <Card tone="attn" role="note" data-testid="path-b-note" className="gap-2"><span className="flex gap-2 text-[14px]"><Icon as={Stethoscope} />{t('recovery.setup.pathB')}</span></Card>}
        </>
      )}
      {step === 2 && (
        <>
          <p className="m-0 text-[14px] text-neutral-800">{t('recovery.setup.exclusionsIntro')}</p>
          <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
            {EXCLUSIONS.map((x) => (
              <li key={x} className="flex min-h-[52px] items-center gap-2 rounded-lg bg-surface ps-1 pe-3">
                <Checkbox checked={excluded.includes(x)} label={t(`recovery.exclusion.${x}`)} onChange={() => toggleExcluded(x)} />
                <span className="flex-1 cursor-pointer py-2 text-[14px]" onClick={() => toggleExcluded(x)}>{t(`recovery.exclusion.${x}`)}</span>
              </li>
            ))}
          </ul>
          {excluded.length > 0 && <Card tone="sage" data-testid="exclusion-note"><span className="text-[14px]">{t('recovery.setup.exclusionsNote')}</span></Card>}
        </>
      )}
      {step === 3 && (
        <>
          <p className="m-0 text-[14px] text-neutral-800">{t('recovery.setup.limitsIntro')}</p>
          <LimitsForm value={limits} onChange={setLimits} />
        </>
      )}
      {step === 4 && (
        <>
          <p className="m-0 text-[15px]">{t('recovery.setup.now')}</p>
          {future ? <p className="m-0 text-[13.5px] text-neutral-800" data-testid="stage-future">{t('recovery.setup.nowFuture')}</p> : (
            <div role="radiogroup" aria-label={t('recovery.setup.now')} className="flex flex-col gap-2">
              {STAGES.map((s) => <Choice key={s} checked={stage === s} onClick={() => setStage(s)} title={t(`recovery.setup.stage.${s}`)} sub={t(`recovery.setup.stageSub.${s}`)} />)}
            </div>
          )}
          <p className="m-0 flex items-start gap-2 text-[12.5px] text-neutral-700"><Icon as={Check} size={15} className="mt-0.5" />{t('recovery.setup.typicalNote')}</p>
        </>
      )}
    </FlowShell>
  );
}
