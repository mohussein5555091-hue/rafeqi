import { SIGNED_OUT, api, expect, freshUser, test, waitForContent } from './helpers';

// Muscle focus: pick a muscle in Profile, and the next plan has the extra work for it (also in Arabic).
// Each test has its own account (intermediate, left shoulder injured, 4 days).
test.use({ storageState: SIGNED_OUT });

type Day = { exercises: { swapKind: string | null; reps: string }[] };

test('pick Chest: the plan gets the extra chest work, Home and Why this plan show it', async ({ page }) => {
  await freshUser(page);
  await page.goto('/profile');
  await waitForContent(page);
  await expect(page.getByRole('link', { name: /Muscle focus/ })).toContainText('Off');
  await page.getByRole('link', { name: /Muscle focus/ }).click();
  await waitForContent(page);

  // The injured shoulder can't be chosen, and says why.
  const shoulders = page.getByTestId('focus-list').getByRole('button', { name: /Shoulders/ });
  await expect(shoulders).toBeDisabled();
  await expect(shoulders).toContainText('left shoulder');

  await page.getByTestId('focus-list').getByRole('button', { name: 'Chest' }).click();
  await page.getByRole('button', { name: 'Start Chest focus' }).click();
  await expect(page).toHaveURL(/\/profile$/);
  await expect(page.getByRole('link', { name: /Muscle focus/ })).toContainText('Chest · week 1');

  // The next plan has the extra work.
  const plan = await api(page, '/plan');
  const extra = plan.program.days.flatMap((d: Day) => d.exercises).filter((e: { swapKind: string | null }) => e.swapKind === 'focus');
  expect(extra.length).toBeGreaterThan(0);
  expect(new Set(extra.map((e: { reps: string }) => e.reps))).toContain('4–6');

  // Home shows the focus; a session marks the extra exercises; Why this plan explains them.
  await page.goto('/');
  await waitForContent(page);
  await expect(page.getByTestId('focus-card')).toContainText('Muscle focus: Chest');
  const week = await api(page, '/workouts/week');
  const session = week.sessions.find((s: { kind: string; exercises: { swap?: { kind: string } }[] }) => s.kind === 'strength' && s.exercises.some((e) => e.swap?.kind === 'focus'));
  await page.goto(`/workouts/${session.id}`);
  await waitForContent(page);
  await expect(page.getByText('Focus: Chest').first()).toBeVisible();
  await page.goto('/plan/why');
  await waitForContent(page);
  await expect(page.getByRole('heading', { name: 'Muscle focus', level: 2 })).toBeVisible();
  await expect(page.getByTestId('result').filter({ hasText: 'Muscle focus: chest' })).toHaveCount(1);
});

test('in Arabic the focus screen, the badge and the reasons are in Arabic', async ({ page }) => {
  await freshUser(page);
  await page.goto('/profile');
  await waitForContent(page);
  await page.getByRole('radio', { name: 'العربية' }).check({ force: true });
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await expect.poll(async () => (await api(page, '/me')).language).toBe('ar');
  await page.goto('/profile/focus');
  await waitForContent(page);
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await expect(page.getByRole('heading', { name: 'تركيز على عضلة', level: 1 })).toBeVisible();
  await page.getByTestId('focus-list').getByRole('button', { name: 'الصدر' }).click();
  await page.getByRole('button', { name: 'ابدأ التركيز على الصدر' }).click();
  await expect(page).toHaveURL(/\/profile$/);
  await expect(page.getByRole('link', { name: /تركيز على عضلة/ })).toContainText('الصدر · الأسبوع 1');
  await page.goto('/');
  await waitForContent(page);
  await expect(page.getByTestId('focus-card')).toContainText('تركيز على: الصدر');
  await page.goto('/plan/why');
  await waitForContent(page);
  await expect(page.getByRole('heading', { name: 'تركيز على عضلة', level: 2 })).toBeVisible();
  await expect(page.getByTestId('result').filter({ hasText: 'تركيز على عضلة: الصدر' })).toHaveCount(1);
});

test('stop the focus: the extra work goes and Home forgets it', async ({ page }) => {
  await freshUser(page);
  await page.request.put('/api/me/focus', { data: { muscle: 'back' } });
  await page.goto('/profile/focus');
  await waitForContent(page);
  await expect(page.getByTestId('focus-current')).toContainText('Now: Back, week 1 of 8');
  await page.getByRole('button', { name: 'Stop the focus' }).click();
  await expect(page).toHaveURL(/\/profile$/);
  const plan = await api(page, '/plan');
  expect(plan.program.days.flatMap((d: Day) => d.exercises).some((e: { swapKind: string | null }) => e.swapKind === 'focus')).toBe(false);
  await page.goto('/');
  await waitForContent(page);
  await expect(page.getByTestId('focus-card')).toHaveCount(0);
});
