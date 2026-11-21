import { SIGNED_OUT, TODAY, api, expect, freshUser, test, waitForContent } from './helpers';
import type { Page } from '@playwright/test';

// Recovery mode, slice 1 (path A, lumbar microdiscectomy). Each test changes data, so each makes its own account.
test.use({ storageState: SIGNED_OUT });

const BACK = { region: 'lowerBack', side: 'none', type: 'postSurgery', severity: 5, painfulMovements: [], restrictions: [], status: 'active' };
const ARABIC = /[؀-ۿ]/;

async function addBackInjury(page: Page): Promise<string> {
  const res = await page.request.post('/api/injuries', { data: BACK });
  expect(res.ok(), await res.text()).toBeTruthy();
  return (await res.json()).id;
}

async function startViaApi(page: Page, injuryId: string) {
  const res = await page.request.post('/api/recovery', {
    data: { injuryId, protocol: 'lumbar_microdiscectomy', path: 'A', kind: 'surgery', startDate: TODAY, stage: 'R0', limits: {}, exclusions: [] },
  });
  expect(res.status(), await res.text()).toBe(201);
}

/** The setup screens, with the surgery date left at today (the form's default is the app's today). */
async function setUpRecovery(page: Page, injuryId: string) {
  await page.goto(`/injuries/${injuryId}/recovery`);
  await waitForContent(page);
  await expect(page.locator('#surgery-date')).toHaveValue(TODAY);
  await page.getByRole('button', { name: 'Next' }).click(); // procedure and date
  await page.locator('label', { hasText: 'Yes' }).click(); // a surgeon has told me what I may do
  await page.getByRole('button', { name: 'Next' }).click();
  await page.getByRole('button', { name: 'Next' }).click(); // none of the exclusions apply
  await page.getByRole('button', { name: 'Next' }).click(); // no limits typed
  await page.getByRole('button', { name: 'Start my recovery plan' }).click();
  await expect(page).toHaveURL(/\/$/);
}

async function todaysSessionId(page: Page): Promise<string> {
  const week = await api(page, '/workouts/week');
  return week.sessions.find((s: { kind: string; date: string }) => s.date === TODAY && s.kind !== 'cardio').id;
}

const dir = (loc: ReturnType<Page['locator']>) => loc.evaluate((el) => getComputedStyle(el).direction);
const noSideScroll = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1);

test('a recovery from setup to clearance: Home card, warning-sign check, emergency screen, then R1', async ({ page }) => {
  await freshUser(page);
  const injuryId = await addBackInjury(page);
  await setUpRecovery(page, injuryId);

  // Home shows the stage and today's walking minutes.
  await waitForContent(page);
  const card = page.getByTestId('recovery-card');
  await expect(card.getByTestId('recovery-stage')).toContainText('R0');
  const walk = (await api(page, '/recovery')).recovery.walkingMinutes;
  await expect(card.getByTestId('recovery-walk')).toContainText(String(walk));
  await expect(card.getByTestId('recovery-typical')).toContainText('typical');

  // The day's session starts with the warning-sign check; "None of these" opens the session.
  const sessionId = await todaysSessionId(page);
  await page.goto(`/workouts/${sessionId}`);
  await waitForContent(page);
  await expect(page.getByTestId('symptom-check')).toBeVisible();
  await page.getByTestId('symptom-none').click();
  await expect(page.getByTestId('symptom-check')).toHaveCount(0);
  await expect(page.getByTestId('emergency-screen')).toHaveCount(0);
  await expect(page.getByRole('heading', { name: 'Gentle exercises' }).first()).toBeVisible(); // the session itself, not "not found"

  // A second run (the answer is remembered per browser session, so start a new one): trouble peeing -> emergency screen.
  await page.evaluate(() => sessionStorage.clear());
  await page.goto(`/workouts/${sessionId}`);
  await waitForContent(page);
  await page.getByRole('checkbox', { name: /Trouble peeing/ }).click();
  await page.getByTestId('symptom-send').click();
  const emergency = page.getByTestId('emergency-screen');
  await expect(emergency).toBeVisible();
  await expect(page.getByTestId('call-123')).toHaveAttribute('href', 'tel:123');
  await expect(emergency.getByTestId('emergency-message')).toContainText('Call 123');

  // Locked: Home shows the notice with the call link and the plan is empty, until "a doctor has seen me since".
  await page.goto('/');
  await waitForContent(page);
  await expect(page.getByTestId('emergency-notice')).toBeVisible();
  await expect(page.getByTestId('emergency-notice').getByTestId('call-123')).toHaveAttribute('href', 'tel:123');
  // nothing to do during an emergency: no "Allowed" / "Not yet" lists and no walk target next to the notice
  await expect(page.getByTestId('recovery-card')).toBeVisible();
  await expect(page.getByTestId('recovery-allowed')).toHaveCount(0);
  await expect(page.getByTestId('recovery-notyet')).toHaveCount(0);
  await expect(page.getByTestId('recovery-walk')).toHaveCount(0);
  expect((await api(page, '/workouts/week')).sessions).toEqual([]); // the plan is empty while locked
  await page.getByRole('button', { name: /A doctor has seen me since/ }).click();
  await expect(page.getByTestId('emergency-notice')).toHaveCount(0);
  expect((await api(page, '/recovery')).recovery.hold).toBeNull();

  // Cleared by the surgeon: the card shows R1.
  await page.goto('/');
  await waitForContent(page);
  await page.getByTestId('recovery-clear').click();
  await page.getByTestId('recovery-clear-confirm').click();
  await expect(page.getByTestId('recovery-stage')).toContainText('R1');
});

test('Arabic: the limits form (Arabic digits), the card, the check and the emergency screen work right to left', async ({ page }) => {
  await freshUser(page);
  const injuryId = await addBackInjury(page);
  await startViaApi(page, injuryId);
  const questions = (await api(page, '/recovery')).recovery.symptomQuestions as { id: string }[];
  const peeing = questions.findIndex((q) => q.id === 'bladder_bowel');
  expect(peeing).toBeGreaterThanOrEqual(0);

  await page.goto('/');
  await waitForContent(page);
  await page.locator('button:visible', { hasText: 'عربي' }).first().click();
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await waitForContent(page);

  // The limits form takes Arabic digits: type ٥ for the lifting limit and save; the API gets 5.
  await page.goto(`/injuries/${injuryId}/recovery`);
  await waitForContent(page);
  const lift = page.getByTestId('limits-form').locator('input[type="text"]').first();
  await expect(lift).toBeVisible();
  expect(await noSideScroll(page)).toBe(true);
  await lift.fill('٥');
  await lift.blur();
  await page.getByRole('button', { name: 'حفظ التغييرات' }).click();
  await expect(page).toHaveURL(/\/$/);
  await waitForContent(page);
  expect((await api(page, '/recovery')).recovery.limits.maxLiftKg).toBe(5);

  // The Home card, in Arabic.
  const card = page.getByTestId('recovery-card');
  await expect(card).toBeVisible();
  await expect(card).toContainText(ARABIC);
  await expect(card.getByTestId('recovery-stage')).toContainText('R0');
  expect(await dir(card)).toBe('rtl');
  await expect(card.getByTestId('recovery-clear')).toBeVisible();
  expect(await noSideScroll(page)).toBe(true);

  // The warning-sign check, in Arabic; the bladder question gives the emergency screen with the call link.
  await page.goto(`/workouts/${await todaysSessionId(page)}`);
  await waitForContent(page);
  const check = page.getByTestId('symptom-check');
  await expect(check).toBeVisible();
  await expect(check).toContainText(ARABIC);
  expect(await dir(check)).toBe('rtl');
  expect(await noSideScroll(page)).toBe(true);
  await page.getByTestId('symptom-question').nth(peeing).getByRole('checkbox').click();
  await page.getByTestId('symptom-send').click();
  const emergency = page.getByTestId('emergency-screen');
  await expect(emergency).toBeVisible();
  expect(await dir(emergency)).toBe('rtl');
  await expect(emergency.getByTestId('emergency-message')).toContainText(ARABIC);
  await expect(page.getByTestId('call-123')).toHaveAttribute('href', 'tel:123');
});

test('the onboarding injuries step (Profile) refuses to remove an injury that has a recovery plan', async ({ page }) => {
  await freshUser(page);
  const injuryId = await addBackInjury(page);
  await startViaApi(page, injuryId);
  const id = (await api(page, '/recovery')).recovery.id;

  await page.goto('/onboarding/injuries');
  await waitForContent(page);
  await page.getByRole('heading', { name: 'Lower back' }).locator('..').getByRole('button', { name: 'Remove' }).click();
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page.getByText('This injury has a recovery plan. Remove it from its own page.')).toBeVisible();
  await expect(page).toHaveURL(/\/onboarding\/injuries$/);
  expect((await api(page, '/recovery')).recovery.id).toBe(id);
});

test('the Home recovery card shows the error state with Retry when it cannot load, then the card', async ({ page }) => {
  await freshUser(page);
  await startViaApi(page, await addBackInjury(page));
  let fail = true;
  await page.route('**/api/recovery', (route) => (fail ? route.fulfill({ status: 500, body: '{"detail":"boom"}' }) : route.continue()));
  await page.goto('/');
  await waitForContent(page);
  await expect(page.getByTestId('recovery-card')).toHaveCount(0);
  const retry = page.getByRole('button', { name: 'Try again' });
  await expect(retry).toBeVisible();
  fail = false;
  await retry.click();
  await expect(page.getByTestId('recovery-card')).toBeVisible();
});

test('Home offers the surgery setup for an open lower-back injury, and the link opens it', async ({ page }) => {
  await freshUser(page);
  await expect(page.getByTestId('recovery-prompt')).toHaveCount(0); // no back injury, no link
  const injuryId = await addBackInjury(page);
  await page.goto('/');
  await waitForContent(page);
  await page.getByTestId('recovery-prompt').click();
  await expect(page).toHaveURL(new RegExp(`/injuries/${injuryId}/recovery$`));
  await setUpRecovery(page, injuryId);
  await waitForContent(page);
  await expect(page.getByTestId('recovery-prompt')).toHaveCount(0); // the recovery card takes its place
  await expect(page.getByTestId('recovery-card')).toBeVisible();
});

test('questionnaire from Profile: "After surgery" on the lower back, then Next opens the surgery setup', async ({ page }) => {
  await freshUser(page);
  await page.goto('/onboarding/injuries');
  await waitForContent(page);
  await page.getByText('Or pick from a list').click();
  await page.getByRole('checkbox', { name: 'Lower back' }).or(page.getByRole('button', { name: 'Lower back' })).first().click();
  const card = page.locator('h3', { hasText: 'Lower back' }).locator('xpath=ancestor::*[contains(@class,"gap-4")][1]');
  await card.getByText('After surgery', { exact: true }).click();
  await expect(page.getByTestId('surgery-note')).toContainText('surgery recovery setup');
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page).toHaveURL(/\/injuries\/[^/]+\/recovery$/);
  await expect(page.locator('#surgery-date')).toBeVisible();
});

test('"Leg weakness before the surgery" is information, not a block: Next works and the recovery starts', async ({ page }) => {
  await freshUser(page);
  const injuryId = await addBackInjury(page);
  await page.goto(`/injuries/${injuryId}/recovery`);
  await waitForContent(page);
  await page.getByRole('button', { name: 'Next' }).click(); // procedure and date
  await page.locator('label', { hasText: 'Yes' }).click();
  await page.getByRole('button', { name: 'Next' }).click();
  await page.getByText('Leg weakness before the surgery', { exact: true }).click();
  await expect(page.getByTestId('exclusion-note')).toContainText('every stage waits until your surgeon or physio clears you');
  await expect(page.getByRole('button', { name: 'Next' })).toBeEnabled();
  await page.getByRole('button', { name: 'Next' }).click();
  await page.getByRole('button', { name: 'Next' }).click(); // no limits typed
  await page.getByRole('button', { name: 'Start my recovery plan' }).click();
  await expect(page).toHaveURL(/\/$/);
  await waitForContent(page);
  await expect(page.getByTestId('recovery-card')).toBeVisible();
});
