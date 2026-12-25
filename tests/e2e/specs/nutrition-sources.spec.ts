import { ANSWERS, TODAY, api, expect, freshUser, test, waitForContent } from './helpers';

// The owner's decisions on the external nutrition sources (data/REVIEW.md Part S): the new health answers
// (kidney disease, the pregnancy stage) and the "Checked against" sources on "Why this plan".

test('the health step asks about kidney disease, and the pregnancy stage only after a yes', async ({ page }) => {
  await freshUser(page);
  await page.goto('/onboarding/health');
  await waitForContent(page);
  await expect(page.getByRole('radiogroup', { name: 'Kidney disease' })).toBeVisible();
  await expect(page.getByTestId('pregnancy-stage')).toHaveCount(0);
  await page.getByRole('radiogroup', { name: 'Kidney disease' }).getByText('Yes').click();
  await page.getByRole('radiogroup', { name: /Pregnant or given birth/ }).getByText('Yes').click();
  const stages = page.getByRole('radiogroup', { name: 'Which stage are you at?' });
  await expect(stages.getByRole('radio')).toHaveCount(5);
  await stages.getByRole('radio', { name: '3rd trimester' }).click();
  await expect(stages.getByRole('radio', { name: '3rd trimester' })).toHaveAttribute('aria-checked', 'true');
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page).not.toHaveURL(/\/onboarding\/health$/);
  const saved = await api(page, '/onboarding');
  expect(saved.health).toMatchObject({ kidneyDisease: true, pregnancy: true, pregnancyStage: 'third' });
  expect(saved.conservative).toBe(true);

  // Answering "no" to pregnancy hides the stage and clears it.
  await page.goto('/onboarding/health');
  await waitForContent(page);
  await page.getByRole('radiogroup', { name: /Pregnant or given birth/ }).getByText('No').click();
  await expect(page.getByTestId('pregnancy-stage')).toHaveCount(0);
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page).not.toHaveURL(/\/onboarding\/health$/);
  expect((await api(page, '/onboarding')).health.pregnancyStage).toBeNull();
});

test('a kidney-disease plan keeps protein low, has no meals and says to see a kidney dietitian', async ({ page }) => {
  await freshUser(page);
  const put = await page.request.put('/api/onboarding/health', { data: { ...ANSWERS.health, kidneyDisease: true } });
  expect(put.ok()).toBeTruthy();
  expect((await page.request.post('/api/plan')).ok()).toBeTruthy();
  const plan = await api(page, '/plan');
  expect(plan.proteinG).toBe(Math.round(0.8 * ANSWERS.about.weightKg));
  for (const path of ['/', '/nutrition', '/nutrition?view=week', `/nutrition/day/${TODAY}`, '/groceries']) {
    await page.goto(path);
    await waitForContent(page);
    await expect(page.getByTestId('no-meals').first(), path).toContainText('kidney dietitian');
    await expect(page.getByTestId('meal-card'), path).toHaveCount(0);
  }
  await page.goto('/plan/why');
  await waitForContent(page);
  const card = page.locator('[data-rule="safety.kidney"]').first();
  await expect(card).toContainText('kidney dietitian');
  await expect(card.getByTestId('safety-badge')).toHaveText('Rafeqi safety rule');
});

test('a health answer changed in Profile rebuilds the plan at once', async ({ page }) => {
  await freshUser(page);
  expect((await api(page, '/plan')).version).toBe(1);
  await page.goto('/onboarding/health');
  await waitForContent(page);
  await page.getByRole('radiogroup', { name: 'Kidney disease' }).getByText('Yes').click();
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page.getByText('Your plan was updated for your health answers')).toBeVisible();
  const plan = await api(page, '/plan');
  expect([plan.version, plan.trigger, plan.meals.length]).toEqual([2, 'health', 0]);
});

test('"Lose fat" is off for someone underweight, with the reason', async ({ page }) => {
  await freshUser(page);
  await page.request.put('/api/onboarding/about', { data: { ...ANSWERS.about, heightCm: 180, weightKg: 58, waistCm: null } }); // BMI 17.9
  await page.goto('/onboarding/goal');
  await waitForContent(page);
  await expect(page.getByRole('radio', { name: /Drop weight/ })).toBeDisabled();
  await expect(page.getByTestId('underweight-note')).toContainText('doctor or dietitian');
  await expect(page.getByRole('button', { name: 'Next' })).toBeDisabled();
  await page.getByRole('radio', { name: /Build muscle/ }).click();
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page).toHaveURL(/\/onboarding\/training$/);
});

test('"Why this plan" shows the published sources that match a rule, folded, with no "differs"', async ({ page }) => {
  await freshUser(page);
  await page.goto('/plan/why');
  await waitForContent(page);
  const bmr = page.locator('[data-rule="nutrition.bmr"]').first();
  const checks = bmr.getByTestId('checked-against');
  await expect(checks).toContainText('Checked against 2 published sources');
  await expect(checks.getByTestId('check').first()).toBeHidden(); // folded until opened
  await checks.locator('summary').click();
  await expect(checks.getByTestId('check')).toHaveCount(2);
  await expect(checks.getByText('Matches')).toHaveCount(2);
  await expect(checks.getByRole('link', { name: /A new predictive equation for resting energy expenditure/ }))
    .toHaveAttribute('href', 'https://doi.org/10.1093/ajcn/51.2.241');
  // A source that differs from the app is never shown (data/REVIEW.md S11).
  const why = await api(page, '/plan/why');
  const all = why.groups.flatMap((g: { decisions: { source: { checkedAgainst?: { supports: string }[] } }[] }) => g.decisions)
    .flatMap((d: { source: { checkedAgainst?: { supports: string }[] } }) => d.source.checkedAgainst ?? []);
  expect(all.length).toBeGreaterThan(5);
  expect(all.every((c: { supports: string }) => c.supports === 'exact' || c.supports === 'range')).toBe(true);
});

test('in Arabic the sources block is in Arabic', async ({ page }) => {
  await freshUser(page);
  await page.goto('/profile');
  await waitForContent(page);
  await page.getByRole('radio', { name: 'العربية' }).check({ force: true });
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await expect.poll(async () => (await api(page, '/me')).language).toBe('ar');
  await page.goto('/plan/why');
  await waitForContent(page);
  const checks = page.locator('[data-rule="nutrition.bmr"]').first().getByTestId('checked-against');
  await expect(checks).toContainText('اتراجعت على');
  await checks.locator('summary').click();
  await expect(checks.getByText('مطابقة')).toHaveCount(2);
});
