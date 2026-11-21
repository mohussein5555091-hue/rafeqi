import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronRight, Footprints, HeartPulse } from 'lucide-react';
import { Button, Card, Icon, Kicker, QueryView, Segmented, StatusBadge, useToast } from '@/components';
import { useI18n } from '@/i18n';
import { api, ApiError } from '@/data/api';
import { useQuery } from '@/data/useQuery';
import type { Recovery, RecoveryClearedBy } from '@/types';
import { HoldNotice } from './SymptomCheck';

const WHO: RecoveryClearedBy[] = ['surgeon', 'physio', 'doctor'];

/** Stage name, today's walk, what is allowed and not yet, and the clearance button (with who cleared you) and history.
 *  Under a hold only what the hold allows is shown: urgent → today's walk only; emergency → nothing to do (the notice). */
function RecoveryBody({ r, onChange }: { r: Recovery; onChange: (r: Recovery | null) => void }) {
  const { t, l, num, date } = useI18n();
  const toast = useToast();
  const [asking, setAsking] = useState(false);
  const [who, setWho] = useState<RecoveryClearedBy>('surgeon');
  const [busy, setBusy] = useState(false);

  const clear = async () => {
    setBusy(true);
    try {
      onChange(await api.clearStage(r.id, who, r.stage));
      setAsking(false);
      toast({ message: t('recovery.cleared'), tone: 'success' });
    } catch (e) {
      const detail = e instanceof ApiError ? e.detail : undefined;
      if (detail === 'stage_changed') { // it already moved (a double tap, another tab): show where it is now
        setAsking(false);
        const now = await api.getRecovery().catch(() => undefined);
        if (now !== undefined) onChange(now);
        toast({ message: t('recovery.stageChanged'), tone: 'error' });
        return;
      }
      const message = detail && typeof detail === 'object' && 'message' in detail ? l((detail as { message: Recovery['messages']['coming_soon'] }).message) : t('common.saveFailed');
      toast({ message, tone: 'error' });
    } finally { setBusy(false); }
  };

  const planned = r.status === 'planned';
  const canClear = !planned && !r.hold && r.next.stage !== null && r.next.waitingFor === 'clearance';
  const showWalk = !planned && r.hold !== 'emergency'; // an emergency has nothing to do; urgent is walking only
  const showStageLists = !planned && !r.hold;
  return (
    <Card data-testid="recovery-card" className="gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Kicker className="flex items-center gap-1.5"><Icon as={HeartPulse} size={14} />{t('recovery.kicker')}</Kicker>
        <StatusBadge status={r.hold ? 'warning' : planned ? 'attention' : 'onTrack'} label={r.hold ? t(`recovery.hold.${r.hold}`) : planned ? t('recovery.planned') : t('recovery.active')} />
      </div>
      {planned ? (
        <div className="flex flex-col gap-1">
          <h2 className="m-0 text-2xl" data-testid="recovery-stage">{t('recovery.plannedTitle', { date: date(r.startDate, { weekday: 'long', day: 'numeric', month: 'long' }) })}</h2>
          <span className="text-[13.5px] text-neutral-800">{t('recovery.plannedBody')}</span>
        </div>
      ) : (
        <div className="flex flex-col gap-1">
          <h2 className="m-0 text-2xl" data-testid="recovery-stage">{t('recovery.stage', { stage: r.stage, name: l(r.stageName) })}</h2>
          <span className="text-[13px] text-neutral-700" data-testid="recovery-typical">{l(r.typical)} · {l(r.messages.typical_label)}</span>
          {showWalk && <span className="mt-1 flex items-center gap-2 text-[15px] font-semibold" data-testid="recovery-walk"><Icon as={Footprints} size={18} className="text-sage-700" />{t('recovery.walkToday', { n: num(r.walkingMinutes) })}</span>}
        </div>
      )}
      {r.hold && <HoldNotice recovery={r} onResolved={onChange} />}
      {showStageLists && (
        <div className="grid gap-3 lg:grid-cols-2">
          <div className="flex flex-col gap-1.5" data-testid="recovery-allowed">
            <strong className="text-sm">{t('recovery.allowed')}</strong>
            <ul className="m-0 flex list-none flex-col gap-1 p-0 text-[13.5px]">{r.allowed.map((a) => <li key={a.en} className="rounded-lg bg-sage-100 px-3 py-1.5 text-sage-900">{l(a)}</li>)}</ul>
          </div>
          <div className="flex flex-col gap-1.5" data-testid="recovery-notyet">
            <strong className="text-sm">{t('recovery.notYet')}</strong>
            <ul className="m-0 flex list-none flex-col gap-1 p-0 text-[13.5px]">{r.notYet.map((a) => <li key={a.en} className="rounded-lg bg-warn-100 px-3 py-1.5 text-warn-800">{l(a)}</li>)}</ul>
          </div>
        </div>
      )}
      {!planned && (
        <p className="m-0 text-[13px] text-neutral-800" data-testid="recovery-next">
          {r.next.waitingFor === 'hold' ? t('recovery.nextHold') : r.next.stage === null || r.next.waitingFor === 'coming_soon' ? l(r.messages.coming_soon) : t('recovery.nextClearance', { stage: r.next.stage })}
        </p>
      )}
      {canClear && !asking && <Button variant="secondary" className="self-start" onClick={() => setAsking(true)} data-testid="recovery-clear">{t('recovery.clearedMe')}</Button>}
      {asking && (
        <div className="flex flex-col gap-2.5 rounded-lg bg-bg p-3.5" data-testid="recovery-who">
          <strong className="text-sm">{t('recovery.whoCleared')}</strong>
          <Segmented label={t('recovery.whoCleared')} value={who} onChange={setWho} options={WHO.map((w) => ({ id: w, label: t(`recovery.who.${w}`) }))} />
          <div className="flex gap-2"><Button disabled={busy} onClick={clear} data-testid="recovery-clear-confirm">{t('recovery.confirmClear')}</Button><Button variant="ghost" onClick={() => setAsking(false)}>{t('common.cancel')}</Button></div>
        </div>
      )}
      {!r.hold && <Link to={`/injuries/${r.injuryId}/recovery`} className="inline-flex min-h-tap items-center gap-1 text-[13px] font-semibold" data-testid="recovery-edit">{t('recovery.editLimits')}<Icon as={ChevronRight} size={15} flip /></Link>}
      {r.history.length > 0 && (
        <details className="rounded-lg bg-bg px-3 py-2" data-testid="recovery-history">
          <summary className="min-h-tap cursor-pointer list-none text-[13.5px] font-semibold">{t('recovery.history')}</summary>
          <ul className="m-0 mt-1 flex list-none flex-col gap-1.5 p-0 text-[13px]">
            {r.history.map((h) => (
              <li key={h.at} className="flex flex-wrap gap-x-2"><strong>{h.from} → {h.to}</strong>
                <span className="text-neutral-800">{h.why === 'clearance' && h.clearedBy ? t('recovery.historyCleared', { who: t(`recovery.who.${h.clearedBy}`) }) : t('recovery.historySet')} · {date(h.at.slice(0, 10))}</span></li>
            ))}
          </ul>
        </details>
      )}
    </Card>
  );
}

/** No recovery yet, but an open lower-back injury: a link to set one up (the setup lives on the injury's own page,
 *  which was too hard to find). Nothing for anyone else. */
function SurgeryPrompt() {
  const { t } = useI18n();
  const q = useQuery(() => api.getInjuries().catch(() => []));
  const back = (q.data ?? []).find((i) => i.region === 'lowerBack' && i.status !== 'resolved');
  if (!back) return null;
  return (
    <Link to={`/injuries/${back.id}/recovery`} data-testid="recovery-prompt" className="flex min-h-14 items-center gap-3 rounded-lg bg-sage-100 px-4 py-3 text-sage-900 no-underline hover:text-sage-900">
      <Icon as={HeartPulse} />
      <span className="flex flex-1 flex-col gap-0.5">
        <span className="text-[14.5px] font-semibold">{t('recovery.promptTitle')}</span>
        <span className="text-[13px]">{t('recovery.promptBody')}</span>
      </span>
      <Icon as={ChevronRight} flip size={18} />
    </Link>
  );
}

/** The Home card for a recovery that is planned or active. With none: the set-up link when there's an open lower-back
 *  injury, else nothing (nor while loading); the designed error state with Retry when it can't be loaded (a
 *  recovery's hold must never just disappear). */
export function RecoveryCard() {
  const q = useQuery(() => api.getRecovery());
  const [override, setOverride] = useState<Recovery | null>();
  if (override !== undefined) return override ? <RecoveryBody r={override} onChange={setOverride} /> : <SurgeryPrompt />;
  return (
    <QueryView query={q} loading={<></>}>
      {(r) => (r ? <RecoveryBody r={r} onChange={setOverride} /> : <SurgeryPrompt />)}
    </QueryView>
  );
}
