import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Salad } from 'lucide-react';
import { AppShell, Badge, Button, QueryView, useToast } from '@/components';
import { useI18n } from '@/i18n';
import { api } from '@/data/api';
import { useQuery } from '@/data/useQuery';
import { useSession } from '@/data/session';
import { GOALS_BY_MODE } from '@/constants';
import type { PlanMode, QuestionnaireAnswers } from '@/types';
import { DailyActivityField, GoalStep, PlanModeChoice, isUnderweightError, underweight } from '@/screens/onboarding/Onboarding';

/**
 * Profile → "What you want from Rafeqi": a full plan or nutrition only.
 * To nutrition only: pick the goal (lose fat or keep the weight) and the usual day, then the new plan is built here.
 * To a full plan: the goal, training and injuries questions come next (/profile/plan-mode/full/…), then the new plan.
 */
export function PlanModeScreen() {
  const { t } = useI18n();
  const q = useQuery(() => api.getOnboarding());
  return (
    <AppShell back hideTabs title={t('profile.mode')}>
      <QueryView query={q}>{(s) => <PlanModeForm initial={s.answers} />}</QueryView>
    </AppShell>
  );
}

function PlanModeForm({ initial }: { initial: QuestionnaireAnswers }) {
  const { t } = useI18n();
  const nav = useNavigate();
  const toast = useToast();
  const { refresh } = useSession();
  const current = initial.planMode;
  const [a, setA] = useState<QuestionnaireAnswers>(initial);
  const [saving, setSaving] = useState(false);
  const set = (patch: Partial<QuestionnaireAnswers>) => setA((prev) => ({ ...prev, ...patch }));
  const choose = (planMode: PlanMode) => set({ planMode, goal: GOALS_BY_MODE[planMode].includes(initial.goal) ? initial.goal : 'loseFat' });
  const toNutrition = async () => {
    setSaving(true);
    try {
      await api.switchPlanMode(a);
      await refresh();
      toast({ message: t('profile.modeSaved'), tone: 'success' });
      nav('/plan-ready', { replace: true });
    } catch (e) {
      toast({ message: t(isUnderweightError(e) ? 'onboarding.goal.underweight' : 'common.saveFailed'), tone: 'error' });
    } finally {
      setSaving(false);
    }
  };
  return (
    <div className="flex max-w-md flex-col gap-4" data-testid="plan-mode-screen">
      <p className="m-0 text-[14.5px] text-neutral-800">{t('profile.modeIntro')}</p>
      <Badge className="self-start bg-sage-100 text-sage-900" icon={Salad}>{t('profile.modeCurrent')}: {t(`enums.planMode.${current}`)}</Badge>
      <PlanModeChoice value={a.planMode} onChange={choose} />
      {a.planMode !== current && a.planMode === 'nutrition' && (
        <>
          <GoalStep a={a} set={set} switching />
          <DailyActivityField a={a} set={set} />
          <span className="text-[13px] text-neutral-700">{t('profile.modeToNutritionNote')}</span>
          <Button size="lg" disabled={saving || !a.dailyActivity || (a.goal === 'loseFat' && underweight(a))} onClick={toNutrition}>{t('profile.modeToNutrition')}</Button>
        </>
      )}
      {a.planMode !== current && a.planMode === 'full' && (
        <>
          <span className="text-[13px] text-neutral-700">{t('profile.modeToFullNote')}</span>
          <Button size="lg" icon={ArrowRight} iconFlip onClick={() => nav('/profile/plan-mode/full/goal')}>{t('profile.modeToFull')}</Button>
        </>
      )}
    </div>
  );
}
