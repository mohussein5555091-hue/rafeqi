import { SIGNED_OUT, api, expect, freshNutritionUser, test, waitForContent } from './helpers';

// "Nutrition only" plan mode (docs/superpowers/specs/2026-11-29-nutrition-only-design.md): no workout plan anywhere.
test.use({ storageState: SIGNED_OUT });

test('nutrition-only onboarding through the first plan: no training or injuries steps, no workouts anywhere', async ({ page }) => {
  await page.goto('/signup');
  await page.getByLabel('First name').fill('Salma');
  await page.getByLabel('Email').fill(`salma-${Date.now()}-${Math.random().toString(36).slice(2, 6)}@example.com`);
  await page.getByLabel('Password', { exact: true }).fill('password1');
  await page.getByRole('checkbox').check();
  await page.getByRole('button', { name: 'Create account' }).click();
  await expect(page).toHaveURL(/\/onboarding\/about$/);
  await waitForContent(page);
  await page.getByRole('textbox', { name: 'Age' }).fill('34');
  await page.getByRole('textbox', { name: 'Height' }).fill('162');
  await page.getByRole('textbox', { name: 'Weight' }).fill('70');
  await page.getByRole('radio', { name: 'Female' }).check({ force: true });
  await page.getByRole('button', { name: 'Next' }).click();

  // The goal step asks first what they want from Rafeqi. Nutrition only offers just "Lose fat" and "Keep my weight".
  await expect(page).toHaveURL(/\/onboarding\/goal$/);
  await expect(page.getByText('What do you want from Rafeqi?')).toBeVisible();
  await expect(page.getByRole('radio', { name: /Build muscle/ })).toBeVisible();
  await page.getByRole('radio', { name: /Nutrition only/ }).click();
  await expect(page.getByRole('radio', { name: /Build muscle/ })).toHaveCount(0);
  await expect(page.getByRole('radio', { name: /Get stronger/ })).toHaveCount(0);
  await expect(page.getByRole('radio', { name: /Lose fat/ })).toBeVisible();
  await page.getByRole('radio', { name: /Keep my weight/ }).click();
  await expect(page.getByText('Preferred pace')).toHaveCount(0); // keeping the weight has no pace
  await expect(page.getByText('Step 2 of 7')).toBeVisible(); // no injuries step
  await page.getByRole('button', { name: 'Next' }).click();

  // The training step is only "Your usual day".
  await expect(page).toHaveURL(/\/onboarding\/training$/);
  await expect(page.getByRole('heading', { name: 'Your day' })).toBeVisible();
  await expect(page.getByText('Experience')).toHaveCount(0);
  await expect(page.getByText('Where do you train?')).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Next' })).toBeDisabled();
  await page.getByRole('radio', { name: /Mostly sitting/ }).click();
  await page.getByRole('button', { name: 'Next' }).click();

  // Straight to the health check: the injuries step is skipped.
  for (const step of ['health', 'food', 'calories']) {
    await expect(page).toHaveURL(new RegExp(`/onboarding/${step}$`));
    await page.getByRole('button', { name: 'Next' }).click();
  }
  await expect(page).toHaveURL(/\/onboarding\/review$/);
  await expect(page.getByText('Nutrition only · Keep my weight')).toBeVisible();
  await expect(page.getByText('Any injuries?')).toHaveCount(0);
  await page.getByRole('button', { name: 'Build my plan' }).click();
  await expect(page).toHaveURL(/\/plan-ready$/, { timeout: 15_000 });
  await waitForContent(page);

  // The plan: calories and meals, no program.
  const plan = await api(page, '/plan');
  expect(plan.program).toBeNull();
  expect(plan.reasons.training).toBeUndefined();
  await expect(page.getByText(plan.calories.toLocaleString('en-GB'), { exact: true })).toBeVisible();
  await expect(page.getByText('Your program')).toHaveCount(0);
  await expect(page.getByRole('link', { name: 'See my workout plan' })).toHaveCount(0);
  await expect(page.getByRole('link', { name: 'See my grocery list' })).toBeVisible();

  // Home: no workout card and no Workouts tab; the workout pages lead Home.
  await page.goto('/');
  await waitForContent(page);
  await expect(page.getByText("Today's session")).toHaveCount(0);
  await expect(page.getByText("Today's meals")).toBeVisible();
  await expect(page.locator('nav a:visible', { hasText: 'Workouts' })).toHaveCount(0);
  await expect(page.locator('nav a:visible', { hasText: 'Nutrition' })).toHaveCount(1);
  await page.goto('/workouts');
  await expect(page).toHaveURL(/\/$/);

  // "Why this plan": the nutrition sections only, with the standard activity factor.
  await page.goto('/plan/why');
  await waitForContent(page);
  await expect(page.getByRole('heading', { name: 'Calories' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Program choice' })).toHaveCount(0);
  await expect(page.getByRole('heading', { name: 'Warm-up' })).toHaveCount(0);
  await expect(page.locator('[data-rule="nutrition.activity_standard"]')).toHaveCount(1);

  // A quick look in Arabic.
  await page.goto('/profile');
  await waitForContent(page);
  await page.locator('button:visible', { hasText: 'عربي' }).first().click();
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await expect(page.getByText('عايز إيه من رفيقي')).toBeVisible();
  await expect(page.getByTestId('plan-mode-link')).toContainText('تغذية بس');
});

test('the weekly check-in has no training or injuries steps', async ({ page }) => {
  await freshNutritionUser(page);
  await page.goto('/check-in/body');
  await waitForContent(page);
  await expect(page.getByText('Step 1 of 4')).toBeVisible();
  await page.goto('/check-in/training');
  await expect(page).toHaveURL(/\/check-in\/body$/);
});

test('Profile: switch to a full plan (training and injuries asked), then back to nutrition only', async ({ page }) => {
  await freshNutritionUser(page);
  await page.goto('/profile');
  await waitForContent(page);
  await expect(page.getByText('Equipment')).toHaveCount(0); // no training place
  await page.getByTestId('plan-mode-link').click();
  await expect(page).toHaveURL(/\/profile\/plan-mode$/);
  await waitForContent(page);

  // To full: the goal, training and injuries questions, then the new plan.
  await page.getByRole('radio', { name: /Full plan/ }).click();
  await page.getByRole('button', { name: 'Next: your training' }).click();
  await expect(page).toHaveURL(/\/profile\/plan-mode\/full\/goal$/);
  await expect(page.getByRole('radio', { name: /Keep my weight/ })).toHaveCount(0);
  await page.getByRole('radio', { name: /Build muscle/ }).click();
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page).toHaveURL(/\/profile\/plan-mode\/full\/training$/);
  await page.getByRole('radio', { name: 'Intermediate' }).check({ force: true });
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page).toHaveURL(/\/profile\/plan-mode\/full\/injuries$/);
  await page.getByRole('button', { name: 'Build my full plan' }).click();
  await expect(page).toHaveURL(/\/plan-ready$/, { timeout: 15_000 });
  await waitForContent(page);
  const full = await api(page, '/plan');
  expect(full.program.days.length).toBe(4);
  await expect(page.getByRole('link', { name: 'See my workout plan' })).toBeVisible();
  await page.goto('/');
  await waitForContent(page);
  await expect(page.locator('nav a:visible', { hasText: 'Workouts' })).toHaveCount(1);

  // Back to nutrition only: the goal must be one without training.
  await page.goto('/profile/plan-mode');
  await waitForContent(page);
  await page.getByRole('radio', { name: /Nutrition only/ }).click();
  await expect(page.getByRole('radio', { name: /Build muscle/ })).toHaveCount(0);
  await page.getByRole('radio', { name: /Lose fat/ }).click();
  await page.getByRole('button', { name: 'Switch to nutrition only' }).click();
  await expect(page).toHaveURL(/\/plan-ready$/, { timeout: 15_000 });
  await waitForContent(page);
  const back = await api(page, '/plan');
  expect(back.program).toBeNull();
  expect(back.calories).toBeLessThan(back.maintenanceCalories);
  expect(back.version).toBe(3);
});
