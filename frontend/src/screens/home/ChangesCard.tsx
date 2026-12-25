import { useState } from 'react';
import { ArrowRight, Dumbbell, Flame, History, Utensils, Beef, type LucideIcon } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Button, Card, Icon, Kicker, useToast } from '@/components';
import { useI18n } from '@/i18n';
import { api } from '@/data/api';
import { useQuery } from '@/data/useQuery';
import type { PlanChange } from '@/types';

const ICONS: Record<PlanChange['kind'], LucideIcon> = { calories: Flame, protein: Beef, training: Dumbbell, meals: Utensils };

/** "What changed": after the plan was rebuilt, what is different from the version last seen, and which answers did it. */
export function ChangesCard() {
  const { t, l, num, lang } = useI18n();
  const toast = useToast();
  const q = useQuery(() => api.getPlanChanges());
  const [hidden, setHidden] = useState(false);
  if (!q.data || hidden || q.data.changes.length === 0) return null;
  const { version, changes } = q.data;
  const seen = async () => {
    setHidden(true);
    try { await api.planSeen(version); } catch { setHidden(false); toast({ message: t('common.saveFailed'), tone: 'error' }); }
  };
  // Every line usually has the same reason: name it once, on the first line that has it.
  const told = new Set<string>();
  return (
    <Card tone="sage" data-testid="plan-changes" role="status">
      <Kicker className="flex items-center gap-1.5 text-sage-800"><Icon as={History} size={14} />{t('changes.title')}</Kicker>
      <ul className="m-0 flex list-none flex-col gap-3 p-0">
        {changes.map((c) => {
          const because = c.because.map((k) => t(`why.answer.${k}`)).join(lang === 'ar' ? '، ' : ', ');
          const say = because && !told.has(because);
          told.add(because);
          return (
            <li key={c.kind} className="flex items-start gap-3" data-testid={`change-${c.kind}`}>
              <Icon as={ICONS[c.kind]} size={19} className="mt-0.5 shrink-0 text-sage-800" />
              <div className="min-w-0 flex-1 text-[14.5px] leading-snug">
                {'from' in c ? (
                  <strong className="flex flex-wrap items-center gap-x-1.5">{t(c.kind === 'calories' ? 'changes.calories' : 'macros.protein')}
                    <span>{t(c.kind === 'calories' ? 'units.kcalN' : 'units.grams', { n: num(c.from) })}</span><Icon as={ArrowRight} size={15} flip /><span>{t(c.kind === 'calories' ? 'units.kcalN' : 'units.grams', { n: num(c.to) })}</span></strong>
                ) : <strong className="block">{t(c.kind === 'training' ? `changes.training.${c.to}` : 'changes.meals')}</strong>}
                {'why' in c && c.why ? <span className="block text-[13.5px]">{l(c.why)}</span>
                  : say && <span className="block text-[13.5px]">{t('changes.because', { answers: because })}</span>}
              </div>
            </li>
          );
        })}
      </ul>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <Button size="sm" onClick={seen}>{t('changes.gotIt')}</Button>
        <Link to="/plan/why" className="flex min-h-tap items-center text-[13px] font-semibold text-sage-800">{t('why.title')}</Link>
      </div>
    </Card>
  );
}
