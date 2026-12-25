import { useState } from 'react';
import { Ban, Undo2, UtensilsCrossed, X } from 'lucide-react';
import { Button, Icon, QueryView, Segmented, cn, useToast } from '@/components';
import { useI18n } from '@/i18n';
import { api } from '@/data/api';
import { useQuery } from '@/data/useQuery';
import type { Meal, MealDay, PortionSize } from '@/types';

const SIZES: PortionSize[] = ['small', 'medium', 'large'];

/** On a meal card: "I ate something else", or what was logged with Undo. Only for today and earlier days of this week. */
export function AteLine({ day, meal, onOpen, onChange }: { day: MealDay; meal: Meal; onOpen: () => void; onChange: (d: MealDay) => void }) {
  const { t, l, num } = useI18n();
  const toast = useToast();
  if (!meal.ate) {
    return day.canLog ? <Button variant="ghost" size="sm" icon={UtensilsCrossed} onClick={onOpen}>{t('ate.open')}</Button> : null;
  }
  const { ate } = meal;
  return (
    <div className="flex items-center gap-2 rounded-lg bg-accent-100 py-1.5 pe-1.5 ps-3.5 text-[13.5px] text-accent-900" data-testid="ate">
      <span className="min-w-0 flex-1">{ate.id === 'skipped' ? t('ate.skippedLine')
        : t('ate.line', { name: ate.name ? l(ate.name) : t('ate.other'), size: t(`ate.size.${ate.size ?? 'medium'}`), kcal: num(ate.kcal) })}</span>
      <Button variant="ghost" size="sm" icon={Undo2} onClick={() => api.undoMealLog(day.date, meal).then(onChange, () => toast({ message: t('common.saveFailed'), tone: 'error' }))}>{t('ingredients.undo')}</Button>
    </div>
  );
}

/** Pick a common dish and its size, or "I skipped it". The plan stays as it is. */
export function AteSheet({ day, meal, onClose, onSaved }: { day: MealDay; meal: Meal; onClose: () => void; onSaved: (d: MealDay) => void }) {
  const { t, l, num } = useI18n();
  const toast = useToast();
  const q = useQuery(() => api.getQuickMeals());
  const [pick, setPick] = useState<string | undefined>(meal.ate?.id);
  const [size, setSize] = useState<PortionSize>(meal.ate?.size ?? 'medium');
  const [saving, setSaving] = useState(false);
  const title = t('ate.title');
  const save = async () => {
    if (!pick) return;
    setSaving(true);
    try {
      onSaved(await api.logMeal(day.date, meal, pick, pick === 'skipped' ? null : size));
      toast({ message: t('ate.saved'), tone: 'success' });
    } catch { toast({ message: t('common.saveFailed'), tone: 'error' }); setSaving(false); }
  };
  const row = (on: boolean) => cn('flex min-h-tap items-center gap-3 rounded-lg px-4 py-2.5 text-start', on ? 'bg-accent-100 ring-2 ring-inset ring-accent-700' : 'bg-surface');
  const dot = (on: boolean) => <span className={cn('h-6 w-6 shrink-0 rounded-full', on ? 'border-[7px] border-accent-700' : 'border-2 border-neutral-500')} />;
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-neutral-900/50 lg:items-center" role="dialog" aria-modal="true" aria-label={title} onClick={onClose}>
      <div className="flex max-h-[90vh] w-full max-w-lg flex-col gap-3 rounded-t-[36px] bg-bg px-4 pb-7 pt-3 shadow-lg lg:rounded-card" onClick={(e) => e.stopPropagation()}>
        <span className="h-1.5 w-11 self-center rounded-pill bg-neutral-400 lg:hidden" />
        <div className="flex items-center justify-between gap-3"><h2 className="m-0 text-2xl">{title}</h2><Button variant="secondary" size="icon" icon={X} aria-label={t('common.close')} onClick={onClose} /></div>
        <span className="text-[13px] text-neutral-700">{t(`enums.mealSlot.${meal.slot}`)} · {l(meal.name)}</span>
        <Segmented label={t('ate.howMuch')} value={size} onChange={setSize} options={SIZES.map((s) => ({ id: s, label: t(`ate.size.${s}`) }))} />
        <div className="min-h-0 flex-1 overflow-auto">
          <QueryView query={q}>
            {(dishes) => (
              <div role="radiogroup" aria-label={title} className="flex flex-col gap-2">
                <button type="button" role="radio" aria-checked={pick === 'skipped'} className={row(pick === 'skipped')} onClick={() => setPick('skipped')}>
                  <Icon as={Ban} size={18} /><strong className="flex-1">{t('ate.skipped')}</strong>{dot(pick === 'skipped')}
                </button>
                {dishes.map((d) => (
                  <button key={d.id} type="button" role="radio" aria-checked={pick === d.id} className={row(pick === d.id)} onClick={() => setPick(d.id)}>
                    <span className="min-w-0 flex-1"><strong className="block">{l(d.name)}</strong>
                      <span className="text-[12.5px] text-neutral-800">{t('ate.about', { kcal: num(d.sizes[size].kcal), p: num(d.sizes[size].proteinG) })}</span></span>
                    {dot(pick === d.id)}
                  </button>
                ))}
              </div>
            )}
          </QueryView>
        </div>
        <Button size="lg" className="shrink-0" disabled={!pick || saving} onClick={save}>{t('ate.save')}</Button>
        <span className="text-center text-xs text-neutral-700">{t('ate.note')}</span>
      </div>
    </div>
  );
}
