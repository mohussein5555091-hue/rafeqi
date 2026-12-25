import { api, expect, freshUser, test, waitForContent } from './helpers';

const WIDE = () => document.documentElement.scrollWidth - document.documentElement.clientWidth;

test('how much chicken, meat, fish and eggs I can get: asked in Food, kept by the plan, shown in Groceries', async ({ page }) => {
  await freshUser(page);
  await page.goto('/groceries');
  await waitForContent(page);
  await expect(page.getByTestId('amounts')).toHaveCount(0); // no limits, no card

  await page.goto('/onboarding/food');
  await waitForContent(page);
  const box = (name: string) => page.getByRole('textbox', { name });
  for (const name of ['Chicken, kg a month', 'Meat, kg a month', 'Fish, kg a month', 'Eggs a day', 'Greek yogurt, cups a week', 'Whey protein, scoops a week']) await expect(box(name)).toHaveValue('');
  expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);
  await box('Chicken, kg a month').fill('50'); // more than the most: can't continue
  await expect(page.getByRole('button', { name: 'Next' })).toBeDisabled();
  await box('Chicken, kg a month').fill('5');
  await box('Meat, kg a month').fill('1');
  await box('Fish, kg a month').fill('١'); // Arabic digits work too
  await box('Eggs a day').fill('4');
  await box('Greek yogurt, cups a week').fill('0');
  await box('Whey protein, scoops a week').fill('7');
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page).toHaveURL(/\/onboarding\/calories$/);
  expect((await api(page, '/onboarding')).food.monthlyAmounts).toEqual({ chickenKg: 5, meatKg: 1, fishKg: 1, eggsPerDay: 4, yogurtCupsPerWeek: 0, wheyScoopsPerWeek: 7 });

  expect((await page.request.post('/api/plan')).ok()).toBeTruthy();
  await page.goto('/groceries');
  await waitForContent(page);
  const card = page.getByTestId('amounts');
  await expect(card).toContainText(/Chicken[\d.]+ of 5 kg a month/);
  await expect(card).toContainText(/Eggsup to \d of 4 a day/);
  await expect(card).toContainText('Greek yogurt0 of 0 cups a week');
  await expect(card).toContainText(/Whey protein[\d.]+ of 7 scoops a week/);
  for (const a of (await api(page, '/groceries')).amounts) expect(a.used, a.group).toBeLessThanOrEqual(a.limit);
  expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);

  await page.goto('/plan/why');
  await waitForContent(page);
  const line = page.getByText(/Your meals stay within what you can get: 5 kg of chicken a month/);
  const group = page.getByTestId('rule-group').and(page.locator('[data-rule="nutrition.amount_limits"]'));
  if (await group.count()) await group.locator('summary', { hasText: 'decisions use this rule' }).click(); // folded when the rule made more than one decision
  await expect(line).toBeVisible();

  // Arabic, and the change link opens the question with the saved answers.
  await page.goto('/groceries');
  await waitForContent(page);
  await page.locator('button:visible', { hasText: 'عربي' }).first().click();
  await expect(card).toContainText('من 5 كجم في الشهر');
  await card.getByRole('link').click();
  await expect(page).toHaveURL(/\/onboarding\/food$/);
  await expect(page.getByRole('textbox', { name: 'فراخ، كجم في الشهر' })).toHaveValue('5');
});
