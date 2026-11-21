import { useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { OctagonAlert, Phone, ShieldAlert, Check } from 'lucide-react';
import { Button, Card, Checkbox, Icon, PageControls, QueryView, useToast } from '@/components';
import { useI18n } from '@/i18n';
import { api, ApiError, NotFoundError } from '@/data/api';
import { useSession } from '@/data/session';
import { useQuery } from '@/data/useQuery';
import type { Recovery, RecoveryHold } from '@/types';
import { todayIso as today } from '@/screens/workouts/SessionExtras';

/** "Today's date" key part for remembering that today's check was answered (a per-viewer convenience only). */
export const remember = (key: string) => { try { sessionStorage.setItem(key, today()); } catch { /* private window: asked again */ } };
export const remembered = (key: string) => { try { return sessionStorage.getItem(key) === today(); } catch { return false; } };

/** The recovery, or null when there is none. Any other failure throws: a safety gate must not open on an error. */
export const loadRecovery = () => api.getRecovery().catch((e) => { if (e instanceof NotFoundError) return null; throw e; });

/** The emergency number shown in the app (Egypt ambulance). */
export const EMERGENCY_NUMBER = '123';

function CallLink({ className }: { className?: string }) {
  const { t, num } = useI18n();
  return (
    <a href={`tel:${EMERGENCY_NUMBER}`} data-testid="call-123"
      className={`inline-flex h-[54px] items-center justify-center gap-2 rounded-pill bg-warn-600 px-6 font-heading text-[17px] text-white no-underline hover:text-white hover:opacity-90 ${className ?? ''}`}>
      <Icon as={Phone} />{t('recovery.callNow', { n: num(Number(EMERGENCY_NUMBER)).replace(/,/g, '') })}
    </a>
  );
}

/** Full screen. The wording is the fixed text from the rules (messages.emergency); 123 is a call link. The only way out is
 *  "a doctor has seen me since" (the plan stays locked until then). */
export function EmergencyScreen({ recovery, onResolved }: { recovery: Recovery; onResolved: (r: Recovery) => void }) {
  const { t, l } = useI18n();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const seen = async () => {
    setBusy(true);
    try { onResolved(await api.resolveHold(recovery.id, 'seenDoctor')); } catch { toast({ message: t('common.saveFailed'), tone: 'error' }); } finally { setBusy(false); }
  };
  return (
    <div role="alertdialog" aria-modal="true" aria-labelledby="emergency-title" data-testid="emergency-screen" className="fixed inset-0 z-50 overflow-auto bg-warn-100 text-warn-800">
      <div className="mx-auto flex min-h-full max-w-xl flex-col gap-5 px-6 pb-10 pt-4">
        <div className="flex justify-end"><PageControls /></div>
        <span className="grid h-[88px] w-[88px] place-items-center rounded-full bg-warn-600 text-white"><Icon as={OctagonAlert} size={40} /></span>
        <h1 id="emergency-title" className="m-0 text-[32px]">{t('recovery.emergencyTitle')}</h1>
        <p className="m-0 text-[17px] leading-relaxed" data-testid="emergency-message">{l(recovery.messages.emergency)}</p>
        <CallLink className="self-start" />
        <Card tone="plain" className="text-ink">
          <span className="text-sm">{t('recovery.emergencyLocked')}</span>
        </Card>
        <div className="mt-auto flex flex-col gap-2.5">
          <Button variant="danger" size="lg" disabled={busy} onClick={seen}>{t('recovery.seenDoctor')}</Button>
          <Link to="/" className="inline-flex min-h-tap items-center justify-center text-sm font-semibold text-warn-800">{t('recovery.backHome')}</Link>
        </div>
      </div>
    </div>
  );
}

/** Urgent: "contact your surgeon or doctor today". The plan is walking only until they tick "I contacted them". */
export function UrgentNotice({ recovery, onResolved }: { recovery: Recovery; onResolved: (r: Recovery) => void }) {
  const { t, l } = useI18n();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const contacted = async () => {
    setBusy(true);
    try { onResolved(await api.resolveHold(recovery.id, 'contacted')); } catch { toast({ message: t('common.saveFailed'), tone: 'error' }); } finally { setBusy(false); }
  };
  return (
    <Card tone="warn" role="alert" data-testid="urgent-notice" className="gap-3 ring-2 ring-inset ring-warn-300">
      <div className="flex items-start gap-3">
        <span className="grid h-tap w-tap shrink-0 place-items-center rounded-full bg-warn-600 text-white"><Icon as={ShieldAlert} /></span>
        <div className="flex flex-col gap-1"><strong>{t('recovery.urgentTitle')}</strong><p className="m-0 text-[14.5px]">{l(recovery.messages.urgent)}</p></div>
      </div>
      <Button variant="danger" disabled={busy} onClick={contacted} className="self-start">{t('recovery.contacted')}</Button>
    </Card>
  );
}

/** The held state of a recovery as a notice (emergency: the 123 link and "a doctor has seen me since"; urgent: the notice). */
export function HoldNotice({ recovery, onResolved }: { recovery: Recovery; onResolved: (r: Recovery) => void }) {
  const { t, l } = useI18n();
  const toast = useToast();
  if (recovery.hold === 'urgent') return <UrgentNotice recovery={recovery} onResolved={onResolved} />;
  if (recovery.hold !== 'emergency') return null;
  return (
    <Card tone="warn" role="alert" data-testid="emergency-notice" className="gap-3 ring-2 ring-inset ring-warn-300">
      <strong>{t('recovery.emergencyTitle')}</strong>
      <p className="m-0 text-[14.5px]">{l(recovery.messages.emergency)}</p>
      <div className="flex flex-wrap gap-2">
        <CallLink />
        <Button variant="danger" size="lg" onClick={() => api.resolveHold(recovery.id, 'seenDoctor').then(onResolved, () => toast({ message: t('common.saveFailed'), tone: 'error' }))}>{t('recovery.seenDoctor')}</Button>
      </div>
    </Card>
  );
}

/**
 * The warning-sign check: the questions that apply to this recovery, each a plain yes/no (tick = yes), and one tap on
 * "None of these". Nothing is ever free text. The answer decides what happens next:
 * ok → `onOk`; urgent → UrgentNotice; emergency → EmergencyScreen.
 */
export function SymptomCheck({ recovery, source, onOk, onChange }: { recovery: Recovery; source: 'session' | 'checkin'; onOk: () => void; onChange: (r: Recovery) => void }) {
  const { t, l } = useI18n();
  const toast = useToast();
  const [yes, setYes] = useState<Record<string, boolean>>({});
  const [busy, setBusy] = useState(false);
  const [outcome, setOutcome] = useState<RecoveryHold>();

  const send = async (ticked: Record<string, boolean>) => {
    setBusy(true);
    try {
      const answers = Object.fromEntries(recovery.symptomQuestions.map((q) => [q.id, !!ticked[q.id]]));
      const r = await api.checkSymptoms(recovery.id, source, answers);
      if (r.result === 'ok') { onOk(); return; }
      const fresh = await api.getRecovery();
      if (fresh) onChange(fresh);
      setOutcome(r.result);
    } catch (e) {
      if (e instanceof ApiError && e.status === 409 && e.detail === 'recovery_not_started') { onOk(); return; } // not started yet: nothing to check
      toast({ message: t('common.saveFailed'), tone: 'error' });
    } finally { setBusy(false); }
  };

  if (outcome === 'emergency') return <EmergencyScreen recovery={{ ...recovery, hold: 'emergency' }} onResolved={(r) => { onChange(r); setOutcome(undefined); }} />;
  if (outcome === 'urgent') {
    return (
      <div className="flex flex-col gap-3">
        <UrgentNotice recovery={{ ...recovery, hold: 'urgent' }} onResolved={(r) => { onChange(r); setOutcome(undefined); onOk(); }} />
        <Button variant="secondary" onClick={onOk} className="self-start">{t('recovery.walkOnly')}</Button>
      </div>
    );
  }
  return (
    <Card data-testid="symptom-check" className="gap-3">
      <div className="flex flex-col gap-1"><h2 className="m-0 text-xl">{t('recovery.checkTitle')}</h2><p className="m-0 text-[13.5px] text-neutral-800">{t('recovery.checkIntro')}</p></div>
      <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
        {recovery.symptomQuestions.map((q) => (
          <li key={q.id} data-testid="symptom-question" className="flex min-h-[52px] items-center gap-2 rounded-lg bg-bg ps-1 pe-3">
            <Checkbox checked={!!yes[q.id]} onChange={(v) => setYes({ ...yes, [q.id]: v })} label={l(q.text)} />
            <span className="flex-1 cursor-pointer py-2 text-[14px]" onClick={() => setYes({ ...yes, [q.id]: !yes[q.id] })}>{l(q.text)}</span>
          </li>
        ))}
      </ul>
      <div className="flex flex-col gap-2">
        <Button size="lg" icon={Check} disabled={busy} onClick={() => send({})} data-testid="symptom-none">{t('recovery.noneOfThese')}</Button>
        <Button variant="secondary" disabled={busy || !Object.values(yes).some(Boolean)} onClick={() => send(yes)} data-testid="symptom-send">{t('recovery.sendAnswers')}</Button>
      </div>
    </Card>
  );
}

/**
 * Wraps a recovery-day screen. While an emergency hold is set the screen is the emergency screen; an urgent hold shows its
 * notice above the (walking-only) plan; with `needCheck`, the warning-sign check comes first, once per session per day.
 * With no active recovery it just renders the children.
 */
export function RecoveryGate({ id, needCheck, children }: { id: string; needCheck: boolean; children: ReactNode }) {
  const { user } = useSession();
  const q = useQuery(loadRecovery, [id]);
  const key = `rafeqi.symptoms.ok.${user?.id ?? ''}.${id}`; // per person, per session, stamped with today's date
  const [done, setDone] = useState(() => remembered(key));
  const [override, setOverride] = useState<Recovery | null>();
  return (
    <QueryView query={q}>
      {(loaded) => {
        const r = override === undefined ? loaded : override;
        if (!r || r.status !== 'active') return <>{children}</>;
        const changed = (x: Recovery) => { setOverride(x); q.setData(x); };
        if (r.hold === 'emergency') return <EmergencyScreen recovery={r} onResolved={changed} />;
        if (needCheck && !done) return <SymptomCheck recovery={r} source="session" onOk={() => { remember(key); setDone(true); }} onChange={changed} />;
        return <>{r.hold === 'urgent' && <UrgentNotice recovery={r} onResolved={changed} />}{children}</>;
      }}
    </QueryView>
  );
}

/** At the top of the weekly check-in: asked once (while `done` is false), or the hold notice while one is open. */
export function CheckInSymptoms({ recovery, done, onDone, onChange }: { recovery: Recovery | null | undefined; done: boolean; onDone: () => void; onChange: (r: Recovery) => void }) {
  const r = recovery;
  if (!r || r.status !== 'active') return null;
  if (r.hold === 'emergency') return <HoldNotice recovery={r} onResolved={onChange} />; // a later check never softens it
  if (done) return r.hold === 'urgent' ? <HoldNotice recovery={r} onResolved={onChange} /> : null;
  return <SymptomCheck recovery={r} source="checkin" onOk={onDone} onChange={onChange} />;
}

/** The check-in's Next button waits for the check while a recovery is active (and not locked by an emergency). */
export const checkInSymptomsPending = (r: Recovery | null | undefined, done: boolean) => !!r && r.status === 'active' && r.hold !== 'emergency' && !done;
