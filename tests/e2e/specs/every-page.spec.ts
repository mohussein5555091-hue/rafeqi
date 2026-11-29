import type { Page } from '@playwright/test';
import { APP_ROUTES, PUBLIC_ROUTES, SIGNED_OUT, TODAY, api, expect, freshNutritionUser, freshUser, resolve, test, waitForContent } from './helpers';

// Money must never appear: people shop at different stores, so Rafeqi shows no prices, costs or budgets.
// (Careful in Arabic: سعرة/سعرات means *calories*, so the bare word سعر is not matched.)
const MONEY = /\bEGP\b|\bL\.?E\b|\bbudget|\bprices?\b|\bpriced\b|\bcost estimate|\btotal cost|ج\.م|جنيه|ميزانية|أسعار|الأسعار|تكلفة/i;

// The designed error screens ("Something didn't load", "We couldn't find that"), in both languages.
const ERROR_SCREEN = /Something didn't load|We couldn't find that|حاجة ماحمّلتش|مش لاقيين/;

async function checkPage(page: Page, route: string) {
  const crashes: string[] = [];
  page.on('pageerror', (e) => crashes.push(e.message));
  await page.goto(await resolve(page, route));
  await waitForContent(page);
  for (const lang of ['en', 'ar'] as const) {
    // Exactly one light/dark toggle is visible (sidebar on desktop, header on phones).
    await expect(page.locator('[data-testid="theme-toggle"]:visible'), `theme toggle on ${route} (${lang})`).toHaveCount(1);
    const text = await page.locator('body').innerText();
    expect(text.match(MONEY)?.[0], `money text on ${route} (${lang})`).toBeUndefined();
    expect(text.match(ERROR_SCREEN)?.[0], `error screen on ${route} (${lang})`).toBeUndefined();
    expect(crashes, `script errors on ${route} (${lang})`).toEqual([]);
    if (lang === 'en') {
      await page.locator('button:visible', { hasText: 'عربي' }).first().click();
      await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
      await waitForContent(page);
    }
  }
}

test.describe('public pages', () => {
  test.use({ storageState: SIGNED_OUT });
  for (const route of PUBLIC_ROUTES) test(`${route}: theme toggle, no prices`, async ({ page }) => checkPage(page, route));
});

test.describe('signed-in pages', () => {
  for (const route of APP_ROUTES) test(`${route}: theme toggle, no prices`, async ({ page }) => checkPage(page, route));
});

// Recovery mode: the same scan on an account that has a recovery. One account per page, because checkPage leaves the
// account in Arabic (the language is saved with the account).
test.describe('recovery pages', () => {
  test.use({ storageState: SIGNED_OUT });
  for (const route of ['/', '/injuries/:injury/recovery', '/workouts/:today', '/nutrition', '/plan/why']) {
    test(`${route}: theme toggle, no prices`, async ({ page }) => {
      await freshUser(page);
      const injury = await page.request.post('/api/injuries', { data: { region: 'lowerBack', side: 'none', type: 'postSurgery', severity: 5, painfulMovements: [], restrictions: [], status: 'active' } });
      const injuryId = (await injury.json()).id;
      const started = await page.request.post('/api/recovery', { data: { injuryId, protocol: 'lumbar_microdiscectomy', path: 'A', kind: 'surgery', startDate: TODAY, stage: 'R0', limits: {}, exclusions: [] } });
      expect(started.status()).toBe(201);
      const week = await api(page, '/workouts/week');
      const today = week.sessions.find((s: { kind: string; date: string }) => s.date === TODAY && s.kind !== 'cardio').id;
      await checkPage(page, route.replace(':injury', injuryId).replace(':today', today));
    });
  }
});

// Nutrition only (no workout plan): the same scan on a nutrition-only account, one account per page (see above).
test.describe('nutrition-only pages', () => {
  test.use({ storageState: SIGNED_OUT });
  for (const route of ['/', '/plan-ready', '/plan/why', '/nutrition', '/groceries', '/progress', '/reviews', '/injuries', '/profile',
    '/profile/plan-mode', '/profile/plan-mode/full/goal', '/onboarding/training', '/onboarding/review', '/check-in/body', '/check-in/life', '/check-in/note']) {
    test(`${route}: theme toggle, no prices`, async ({ page }) => {
      await freshNutritionUser(page);
      await checkPage(page, route);
    });
  }
});
