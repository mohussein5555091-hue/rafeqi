import { SIGNED_OUT, api, expect, freshUser, test, waitForContent } from './helpers';

// Phones have no Check-in or Reviews tab, so the Progress tab is where both are reached (2026-11-30).
test.use({ storageState: SIGNED_OUT });

test('progress: shows when the next check-in opens and links to past reviews', async ({ page }) => {
  await freshUser(page);
  await page.goto('/progress');
  await waitForContent(page);
  const card = page.getByTestId('progress-checkin');
  await expect(card).toContainText('Next check-in:'); // Monday: not open yet
  await expect(card.getByRole('link', { name: 'Start check-in' })).toHaveCount(0);
  await card.getByRole('link', { name: 'Past reviews' }).click();
  await expect(page).toHaveURL(/\/reviews$/);
});

test('progress: a due check-in starts from the Progress tab', async ({ page }) => {
  await freshUser(page);
  await page.route('**/api/checkins/next', (route) => route.fulfill({ json: { date: '2026-10-08', due: true } }));
  await page.goto('/progress');
  await waitForContent(page);
  const card = page.getByTestId('progress-checkin');
  await expect(card).toContainText('Your weekly check-in is due');
  await card.getByRole('link', { name: 'Start check-in' }).click();
  await expect(page).toHaveURL(/\/check-in\/body$/);
});

test('progress: add a weight for an earlier day, fix it, then delete it', async ({ page }) => {
  await freshUser(page);
  await page.goto('/progress');
  await waitForContent(page);
  const box = page.getByTestId('weight-editor');
  await box.getByRole('button', { name: 'Add a weight' }).click();
  await box.getByLabel('Date').fill('2026-10-03');
  await box.getByLabel('Weight, kg').fill('500');
  await box.getByRole('button', { name: 'Save changes' }).click();
  await expect(box.getByRole('alert')).toContainText('between 30 and 300');
  await box.getByLabel('Weight, kg').fill('86,4'); // a comma works too
  await box.getByRole('button', { name: 'Save changes' }).click();
  const row = box.getByRole('listitem').filter({ hasText: '3 Oct' });
  await expect(row).toContainText('86.4');
  expect((await api(page, '/weights')).some((w: { date: string; weightKg: number }) => w.date === '2026-10-03' && w.weightKg === 86.4)).toBe(true);

  await row.getByRole('button', { name: /^Edit/ }).click();
  await box.getByLabel('Weight, kg').fill('86.1');
  await box.getByRole('button', { name: 'Save changes' }).click();
  await expect(box.getByRole('listitem').filter({ hasText: '3 Oct' })).toContainText('86.1');

  await box.getByRole('listitem').filter({ hasText: '3 Oct' }).getByRole('button', { name: /^Delete/ }).click();
  await expect(box.getByRole('listitem').filter({ hasText: '3 Oct' })).toHaveCount(0);
  expect((await api(page, '/weights')).some((w: { date: string }) => w.date === '2026-10-03')).toBe(false);
});

test('progress: add measurements between check-ins, fix them, then delete them', async ({ page }) => {
  await freshUser(page);
  await page.goto('/progress');
  await waitForContent(page);
  const box = page.getByTestId('measurement-editor');
  await box.getByRole('button', { name: 'Add measurements' }).click();
  await box.getByRole('button', { name: 'Save changes' }).click();
  await expect(box.getByRole('alert')).toContainText('at least one');
  await box.getByLabel('Waist (cm)').fill('20'); // the check-in's range is 40–200
  await box.getByRole('button', { name: 'Save changes' }).click();
  await expect(box.getByRole('alert')).toContainText('outside the usual range');
  await box.getByLabel('Waist (cm)').fill('92.5');
  await box.getByLabel('Hips (cm)').fill('101');
  await box.getByRole('button', { name: 'Save changes' }).click();
  const row = box.getByRole('listitem').filter({ hasText: '5 Oct' });
  await expect(row).toContainText('Waist 92.5 · Hips 101');
  expect((await api(page, '/progress')).measurements).toMatchObject([{ date: '2026-10-05', source: 'manual', waist: 92.5, hips: 101 }]);

  await row.getByRole('button', { name: /^Edit/ }).click();
  await expect(box.getByLabel('Hips (cm)')).toHaveValue('101');
  await box.getByLabel('Waist (cm)').fill('92');
  await box.getByRole('button', { name: 'Save changes' }).click();
  await expect(box.getByRole('listitem').filter({ hasText: '5 Oct' })).toContainText('Waist 92 · Hips 101');

  await box.getByRole('listitem').filter({ hasText: '5 Oct' }).getByRole('button', { name: /^Delete/ }).click();
  await expect(box.getByRole('listitem')).toHaveCount(0);
  expect((await api(page, '/progress')).measurements).toEqual([]);
});
