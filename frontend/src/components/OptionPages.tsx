import { useState } from 'react';
import { RefreshCw } from 'lucide-react';
import { useI18n } from '@/i18n';
import { Button } from './Button';

const AT_A_TIME = 4;

/**
 * A swap list shown four at a time. `shown`: the four to draw. `more`: the "Show other options" button for the next
 * four (none repeated), which goes back to the first ones after the last. `onTurn` runs when the list changes.
 */
export function useOptionPages<T>(options: T[] | undefined, onTurn?: () => void) {
  const { t } = useI18n();
  const [page, setPage] = useState(0);
  const all = options ?? [];
  const pages = Math.ceil(all.length / AT_A_TIME);
  const last = page >= pages - 1;
  const more = all.length === 0 ? null : pages === 1
    ? <span className="text-center text-[12.5px] text-neutral-700">{t('swap.all')}</span>
    : <Button variant="ghost" size="sm" icon={RefreshCw} className="shrink-0" onClick={() => { setPage(last ? 0 : page + 1); onTurn?.(); }}>{t(last ? 'swap.first' : 'swap.other')}</Button>;
  return { shown: all.slice(page * AT_A_TIME, (page + 1) * AT_A_TIME), more };
}
