import { api, expect, freshUser, test, waitForContent } from './helpers';

// Choose your split (docs/superpowers/specs/2026-11-22-choose-split-design.md): Profile → "Your program". A new account
// per test (these change data). The test clock is Monday 2026-10-05, so a switch starts on Saturday 2026-10-10.

test('pick Legs / Push / Pull: the days note, then next week\'s sessions are named, and this week stays', async ({ page }) => {
  await freshUser(page);
  const before = await api(page, '/plan');
  await page.goto('/profile');
  await waitForContent(page);
  await page.getByRole('link', { name: /Your program/ }).click();
  await expect(page).toHaveURL(/\/profile\/program$/);
  await waitForContent(page);
  await expect(page.getByTestId('program-cards').getByRole('listitem')).toHaveCount(6); // Rafeqi's pick + the five book programs
  await expect(page.getByTestId('program-card-auto')).toContainText('Rafeqi\'s pick');
  await expect(page.getByTestId('program-card-auto')).toContainText('Your program now');

  await page.getByTestId('program-card-lpp_legs_push_pull').click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toContainText('Switch to Legs / Push / Pull');
  await expect(dialog).toContainText('starts on Saturday 10 Oct');
  await expect(page.getByTestId('program-days-note')).toHaveText('This program trains 6 days a week (you train 4 now). Your training days will change to 6.');
  await expect(page.getByTestId('program-advice')).toHaveCount(0); // intermediate: no beginner advice
  await dialog.getByRole('button', { name: 'Switch from next week' }).click();

  const pending = page.getByTestId('program-pending');
  await expect(pending).toContainText('From Saturday 10 Oct: Legs / Push / Pull');
  await expect(pending).toContainText('Legs 1 · Push 1 · Pull 1 · Legs 2 · Push 2 · Pull 2');
  await expect(page.getByTestId('program-card-lpp_legs_push_pull')).toContainText('From next week');
  await expect(page.getByTestId('program-card-auto')).toContainText('Your program now'); // this week is unchanged

  // The plan itself still has this week's program; the training days answer moved to 6.
  const after = await api(page, '/plan');
  expect(after.program.templateId).toBe(before.program.templateId);
  expect(after.id).toBe(before.id);
  expect((await api(page, '/onboarding')).training.daysPerWeek).toBe(6);

  // Profile shows what comes next; back to Rafeqi's pick is a choice too.
  await page.goto('/profile');
  await waitForContent(page);
  await expect(page.getByRole('link', { name: /Your program.*Legs \/ Push \/ Pull/ })).toBeVisible();
  await page.goto('/profile/program');
  await waitForContent(page);
  await page.getByTestId('program-card-auto').click();
  await page.getByRole('dialog').getByRole('button', { name: 'Back to Rafeqi\'s pick' }).click();
  await expect(page.getByTestId('program-pending')).toContainText('back to Rafeqi\'s pick');
});

test('a beginner choosing Legs / Push / Pull sees the books\' advice, and it does not block', async ({ page }) => {
  await freshUser(page);
  await page.request.put('/api/onboarding/training', { data: { experience: 'beginner', daysPerWeek: 3, sessionMinutes: 60, location: 'gym', dailyActivity: 'onFeet' } });
  await page.goto('/profile/program');
  await waitForContent(page);
  await page.getByTestId('program-card-lpp_legs_push_pull').click();
  await expect(page.getByTestId('program-advice')).toContainText('Fundamentals program');
  await page.getByRole('dialog').getByRole('button', { name: 'Switch from next week' }).click();
  await expect(page.getByTestId('program-pending')).toBeVisible();
});

test('Arabic: the cards, the days note and the confirmation are in Arabic, right to left', async ({ page }) => {
  await freshUser(page);
  await page.goto('/profile/program');
  await waitForContent(page);
  await page.locator('button:visible', { hasText: 'عربي' }).first().click();
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await expect(page.getByRole('heading', { name: 'برنامجك', level: 1 })).toBeVisible();
  await expect(page.getByTestId('program-card-auto')).toContainText('اختيار رفيقي');
  await page.getByTestId('program-card-lpp_legs_push_pull').click();
  await expect(page.getByRole('dialog')).toContainText('تغيّر لـ');
  await expect(page.getByTestId('program-days-note')).toContainText('6 أيام');
  await page.getByRole('dialog').getByRole('button', { name: 'غيّر من الأسبوع الجاي' }).click();
  await expect(page.getByTestId('program-pending')).toContainText('رجل ١ · دفع ١ · سحب ١');
});
