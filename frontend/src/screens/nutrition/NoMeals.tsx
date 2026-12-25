import { HeartPulse } from 'lucide-react';
import { Card, Icon } from '@/components';
import { useI18n } from '@/i18n';
import type { LocalizedText } from '@/types';

/** Shown instead of meals and groceries when the plan has none on purpose (kidney disease: see a dietitian). */
export function NoMealsCard({ why }: { why: LocalizedText }) {
  const { t, l } = useI18n();
  return (
    <Card tone="attn" role="note" data-testid="no-meals" className="max-w-2xl gap-1.5">
      <strong className="flex items-center gap-2"><Icon as={HeartPulse} size={18} />{t('nutrition.noMealsTitle')}</strong>
      <p className="m-0 text-[14px]">{l(why)}</p>
    </Card>
  );
}
