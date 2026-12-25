import { ANSWERS, api, expect, freshUser, test, waitForContent } from './helpers';

// "Your calories" (see them, choose less inside the safety limits) and the surgery question that eases off by itself.

const WIDE = () => document.documentElement.scrollWidth - document.documentElement.clientWidth;
const shown = (n: number) => n.toLocaleString('en-GB');

test('I see my calories, choose less, and the plan is rebuilt with them', async ({ page }) => {
  await freshUser(page);
  const before = await api(page, '/plan');
  const offer = await api(page, '/onboarding/calories');
  await page.goto('/profile');
  await waitForContent(page);
  await page.getByRole('link', { name: /Your calories/ }).click();
  await expect(page).toHaveURL(/\/onboarding\/calories$/);
  await waitForContent(page);

  const now = page.getByTestId('calories-now');
  await expect(now).toHaveText(shown(before.calories));
  await expect(page.getByTestId('calories')).toContainText('Recommended for you');
  await expect(page.getByTestId('calories-weekly')).toContainText(/About [\d.]+ kg less a week/);
  await expect(page.getByRole('button', { name: 'Increase calories' })).toBeDisabled(); // never above the recommended calories
  await page.getByRole('button', { name: 'Decrease calories' }).click();
  await expect(now).toHaveText(shown(offer.options[1].calories));
  await expect(page.getByTestId('calories')).toContainText('Your choice');
  await expect(page.getByTestId('calories')).toContainText(`Protein${offer.options[1].proteinG} g`);
  for (let i = 2; i < offer.options.length; i++) await page.getByRole('button', { name: 'Decrease calories' }).click();
  await expect(now).toHaveText(shown(offer.options.at(-1).calories));
  await expect(page.getByRole('button', { name: 'Decrease calories' })).toBeDisabled(); // the lowest that's allowed
  expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);

  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page.getByText('Your plan has your new calories')).toBeVisible({ timeout: 15_000 });
  await expect(page).toHaveURL(/\/$/);
  const after = await api(page, '/plan');
  expect([after.calories, after.trigger]).toEqual([offer.options.at(-1).calories, 'calories']);

  // Arabic keeps the choice, and "back" returns to the recommended calories.
  await page.goto('/onboarding/calories');
  await waitForContent(page);
  await page.locator('button:visible', { hasText: 'عربي' }).first().click();
  await expect(page.getByTestId('calories')).toContainText('اختيارك');
  expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);
  await page.getByRole('button', { name: /ارجع لـ/ }).click();
  await expect(now).toHaveText(shown(offer.recommended));
});

test('with a health answer, going lower needs my doctor’s agreement', async ({ page }) => {
  await freshUser(page);
  expect((await page.request.put('/api/onboarding/health', { data: { ...ANSWERS.health, diabetes: true } })).ok()).toBeTruthy();
  const offer = await api(page, '/onboarding/calories');
  await page.goto('/onboarding/calories');
  await waitForContent(page);
  await expect(page.getByTestId('calories-health')).toContainText('smaller cut');
  await expect(page.getByTestId('calories-doctor')).toHaveCount(0);
  for (let i = 1; i < offer.options.length; i++) await page.getByRole('button', { name: 'Decrease calories' }).click();
  await expect(page.getByTestId('calories-doctor')).toBeVisible();
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page.getByText(/Tick “My doctor agreed to this”/)).toBeVisible();
  await expect(page).toHaveURL(/\/onboarding\/calories$/);
  await page.getByRole('checkbox', { name: 'My doctor agreed to this' }).click();
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page).toHaveURL(/\/$/, { timeout: 15_000 });
  expect((await api(page, '/plan')).calories).toBe(offer.options.at(-1).calories);
});

test('kidney disease: the page says why the calories cannot be lowered', async ({ page }) => {
  await freshUser(page);
  expect((await page.request.put('/api/onboarding/health', { data: { ...ANSWERS.health, kidneyDisease: true } })).ok()).toBeTruthy();
  await page.goto('/onboarding/calories');
  await waitForContent(page);
  await expect(page.getByTestId('calories-locked')).toContainText('kidney dietitian');
  await expect(page.getByRole('button', { name: 'Decrease calories' })).toBeDisabled();
});

test('surgery asks when it was and whether the surgeon cleared me, and stops counting after 12 weeks', async ({ page }) => {
  await freshUser(page);
  const usual = (await api(page, '/plan')).calories;
  await page.goto('/onboarding/health');
  await waitForContent(page);
  await expect(page.getByTestId('surgery-follow-up')).toHaveCount(0);
  await page.getByRole('radiogroup', { name: 'Surgery in the last 6 months' }).getByText('Yes').click();
  const box = page.getByTestId('surgery-follow-up');
  const next = page.getByRole('button', { name: 'Next' });
  await box.getByLabel('When was the surgery?').fill('2024-01-01');
  await expect(box.getByText('Pick a day in the last year.')).toBeVisible();
  await expect(next).toBeDisabled();
  await box.getByLabel('When was the surgery?').fill('2026-08-10'); // 8 weeks ago, not cleared: the careful plan
  expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);
  await next.click();
  await expect(page).not.toHaveURL(/\/onboarding\/health$/, { timeout: 15_000 });
  const careful = (await api(page, '/plan')).calories;
  expect(careful).toBeGreaterThan(usual);
  await page.goto('/profile');
  await waitForContent(page);
  await expect(page.getByRole('link', { name: /Health check/ })).toContainText('Careful plan');

  await page.goto('/onboarding/health');
  await waitForContent(page);
  await expect(box.getByLabel('When was the surgery?')).toHaveValue('2026-08-10');
  await box.getByLabel('When was the surgery?').fill('2026-07-01'); // over 12 weeks ago
  await box.getByRole('radiogroup').getByText('Yes').click();
  await next.click();
  await expect(page).not.toHaveURL(/\/onboarding\/health$/, { timeout: 15_000 });
  expect((await api(page, '/plan')).calories).toBe(usual);
  expect((await api(page, '/onboarding')).conservative).toBe(false);
});
