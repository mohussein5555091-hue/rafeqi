import { SIGNED_OUT, expect, freshUser, test, waitForContent } from './helpers';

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
