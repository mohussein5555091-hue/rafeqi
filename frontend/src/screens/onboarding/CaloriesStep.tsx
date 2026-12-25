import { Lock, Minus, Plus, RotateCcw, HeartHandshake } from 'lucide-react';
import { Button, Card, Checkbox, Icon, Kicker, QueryView } from '@/components';
import { useI18n } from '@/i18n';
import { api, ApiError } from '@/data/api';
import { useQuery } from '@/data/useQuery';
import type { CalorieChoice, CalorieOption, CalorieOptions } from '@/types';

/** Where a saved choice sits in today's list: the answers may have changed since, so the nearest allowed number. */
function positionOf(options: CalorieOption[], choice: number | null): number {
  if (choice === null) return 0;
  const i = options.findIndex((o) => o.calories <= choice);
  return i < 0 ? options.length - 1 : i;
}

/** The calories the plan will have, and − / + to eat less. Every number on the page comes from the backend's list. */
export function CaloriesStep({ value, onChange }: { value: CalorieChoice; onChange: (v: CalorieChoice) => void }) {
  const { t } = useI18n();
  const q = useQuery<CalorieOptions | null>(() => api.getCalorieOptions().catch((e) => {
    if (e instanceof ApiError && e.status === 409) return null; // an earlier step isn't answered yet
    throw e;
  }));
  if (q.data === null && !q.loading && !q.error) return <p className="m-0 rounded-lg bg-surface px-4 py-3 text-sm" role="status">{t('onboarding.calories.incomplete')}</p>;
  return <QueryView query={q}>{(o) => (o ? <Chooser offer={o} value={value} onChange={onChange} /> : null)}</QueryView>;
}

function Chooser({ offer, value, onChange }: { offer: CalorieOptions; value: CalorieChoice; onChange: (v: CalorieChoice) => void }) {
  const { t, num } = useI18n();
  const { options, locked } = offer;
  const at = locked ? 0 : positionOf(options, value.calorieChoice);
  const now = options[at];
  const pick = (i: number) => onChange({ calorieChoice: i === 0 ? null : options[i].calories, doctorOk: options[i].needsDoctor && value.doctorOk });
  const change = Math.abs(now.weeklyChangeKg);
  const weekly = change < 0.05 ? 'same' : now.weeklyChangeKg < 0 ? 'less' : 'more';
  const label = t('onboarding.calories.label');
  return (
    <>
      <Card className="items-center gap-3 text-center" data-testid="calories">
        <Kicker>{t(at === 0 ? 'onboarding.calories.recommended' : 'onboarding.calories.yours')}</Kicker>
        <div role="group" aria-label={label} className="flex w-full items-center justify-between gap-2">
          <Button variant="secondary" size="icon" icon={Minus} aria-label={t('common.decrease', { label })} disabled={at === options.length - 1} onClick={() => pick(at + 1)} />
          <div aria-live="polite" className="min-w-0">
            <strong className="block font-heading text-[44px] font-normal leading-none tabular" data-testid="calories-now">{num(now.calories)}</strong>
            <span className="text-[13px] text-neutral-800">{t('onboarding.calories.aDay')}</span>
          </div>
          <Button variant="secondary" size="icon" icon={Plus} aria-label={t('common.increase', { label })} disabled={at === 0} onClick={() => pick(at - 1)} />
        </div>
        <p className="m-0 text-[14.5px] font-semibold" data-testid="calories-weekly">{t(`onboarding.calories.weekly.${weekly}`, { kg: num(change, 1) })}</p>
        <dl className="m-0 grid w-full grid-cols-3 gap-2">
          {([['protein', now.proteinG], ['carbs', now.carbsG], ['fat', now.fatG]] as const).map(([k, g]) => (
            <div key={k} className="flex flex-col rounded-lg bg-bg px-2 py-2.5"><dt className="text-xs text-neutral-700">{t(`macros.${k}`)}</dt><dd className="m-0 text-[15px] font-bold">{t('units.grams', { n: num(g) })}</dd></div>
          ))}
        </dl>
        {at > 0 && <Button variant="ghost" size="sm" icon={RotateCcw} onClick={() => pick(0)}>{t('onboarding.calories.back', { n: num(offer.recommended) })}</Button>}
      </Card>

      {now.needsDoctor && (
        <div className="flex items-start gap-2 rounded-lg bg-accent-100 py-3 pe-4 ps-2 text-accent-900" data-testid="calories-doctor">
          <Checkbox checked={value.doctorOk} label={t('onboarding.calories.doctorOk')} onChange={(doctorOk) => onChange({ ...value, doctorOk })} />
          <div className="pt-2.5 text-sm"><strong className="block text-[15px]">{t('onboarding.calories.doctorOk')}</strong>{t('onboarding.calories.doctorWhy')}</div>
        </div>
      )}
      {locked ? (
        <p className="m-0 flex items-start gap-2.5 rounded-lg bg-surface px-4 py-3 text-sm" data-testid="calories-locked"><Icon as={Lock} size={17} className="mt-0.5 shrink-0" />{t(`onboarding.calories.locked.${locked}`)}</p>
      ) : options.length === 1 ? <p className="m-0 rounded-lg bg-surface px-4 py-3 text-sm">{t('onboarding.calories.lowest')}</p>
        : !now.needsDoctor && options.some((o) => o.needsDoctor) && (
          <p className="m-0 flex items-start gap-2.5 rounded-lg bg-surface px-4 py-3 text-sm" data-testid="calories-health"><Icon as={HeartHandshake} size={17} className="mt-0.5 shrink-0" />{t('onboarding.calories.healthNote')}</p>
        )}
      <p className="m-0 text-[13px] text-neutral-700">{t('onboarding.calories.maintenance', { n: num(offer.maintenance) })}</p>
      {!locked && options.length > 1 && <p className="m-0 text-[13px] text-neutral-700">{t('onboarding.calories.note', { low: num(options[options.length - 1].calories) })}</p>}
    </>
  );
}
