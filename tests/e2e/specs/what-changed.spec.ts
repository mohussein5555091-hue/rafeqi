import { ANSWERS, api, expect, freshUser, test, waitForContent } from './helpers';

const WIDE = () => document.documentElement.scrollWidth - document.documentElement.clientWidth;

test('Home says what a rebuilt plan changed and why, until I tap Got it', async ({ page }) => {
  await freshUser(page); // opens Home: the first plan has nothing to tell
  const card = page.getByTestId('plan-changes');
  await expect(card).toHaveCount(0);
  const before = (await api(page, '/plan')).calories;
  expect((await page.request.put('/api/onboarding/health', { data: { ...ANSWERS.health, recentSurgery: true } })).ok()).toBeTruthy();
  const after = (await api(page, '/plan')).calories;
  expect(after).not.toBe(before);

  await page.goto('/');
  await waitForContent(page);
  await expect(card.getByTestId('change-calories')).toContainText(`${before.toLocaleString('en-GB')} kcal`);
  await expect(card.getByTestId('change-calories')).toContainText(`${after.toLocaleString('en-GB')} kcal`);
  await expect(card.getByTestId('change-calories')).toContainText('because of your health answers');
  await expect(card.getByTestId('change-training')).toContainText('Lighter weights');
  expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);
  await page.locator('button:visible', { hasText: 'عربي' }).first().click();
  await expect(card).toContainText('إيه اللي اتغيّر في خطتك');
  expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);

  await card.getByRole('button', { name: 'تمام' }).click();
  await expect(card).toHaveCount(0);
  await page.reload();
  await waitForContent(page);
  await expect(page.getByText('وجبات النهارده')).toBeVisible();
  await expect(card).toHaveCount(0);
});
