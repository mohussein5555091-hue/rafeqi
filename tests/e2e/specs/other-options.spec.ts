import { TODAY, api, expect, freshUser, test, waitForContent } from './helpers';
import type { Locator, Page } from '@playwright/test';

const WIDE = () => document.documentElement.scrollWidth - document.documentElement.clientWidth;
const todaySession = async (page: Page) =>
  (await api(page, '/workouts/week')).sessions.find((s: { kind: string; status: string }) => s.kind === 'strength' && s.status === 'today');
const names = (options: Locator) => options.locator('strong').allInnerTexts();

/** Turns through every list; returns all the names seen, and ends on the first list again. */
async function turnAll(page: Page, sheet: Locator, options: Locator): Promise<string[]> {
  const first = await names(options);
  const seen = [...first];
  expect(first).toHaveLength(4);
  for (;;) {
    const before = await names(options);
    await sheet.getByRole('button', { name: 'Show other options' }).click();
    await expect.poll(() => names(options)).not.toEqual(before);
    const now = await names(options);
    expect(now.filter((n) => seen.includes(n)), 'a new list repeats nothing').toEqual([]);
    seen.push(...now);
    expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);
    if (await sheet.getByRole('button', { name: 'Back to the first options' }).isVisible()) break;
  }
  await sheet.getByRole('button', { name: 'Back to the first options' }).click();
  await expect.poll(() => names(options)).toEqual(first);
  return seen;
}

test('swap a meal: "Show other options" gives four new meals each time, and one of them can be picked', async ({ page }) => {
  await freshUser(page);
  const day = await api(page, '/meals/day/today');
  let index = -1;
  let all: { name: { en: string } }[] = [];
  for (const [i, m] of day.meals.entries()) {
    all = await api(page, `/meals/${m.id}/swap-options`);
    if (all.length > 8) { index = i; break; }
  }
  expect(index, 'a meal today with more than two lists').toBeGreaterThanOrEqual(0);
  await page.goto(`/nutrition/day/${TODAY}`);
  await waitForContent(page);
  const card = page.getByTestId('meal-card').nth(index);
  await card.getByRole('button', { name: 'Swap' }).click();
  const sheet = page.getByRole('dialog');
  const options = sheet.getByRole('radio');
  await expect(options.first()).toBeVisible();
  expect(await turnAll(page, sheet, options)).toEqual(all.map((o) => o.name.en));

  await sheet.getByRole('button', { name: 'Show other options' }).click();
  const pick = all[5].name.en;
  await sheet.getByRole('radio').nth(1).click();
  await sheet.getByRole('button', { name: `Swap to ${pick}` }).click();
  await expect(sheet).toHaveCount(0);
  await expect(card).toContainText(pick);
});

test('swap an exercise: other options too, and a new list clears the pick', async ({ page }) => {
  await freshUser(page);
  const s = await todaySession(page);
  let index = -1;
  for (const [i, e] of s.exercises.entries()) {
    if ((await api(page, `/workouts/${s.id}/exercises/${e.exerciseId}/alternatives?reason=busy`)).length > 4) { index = i; break; }
  }
  expect(index, 'an exercise with more than one list').toBeGreaterThanOrEqual(0);
  await page.goto(`/workouts/${s.id}`);
  await waitForContent(page);
  await page.getByTestId('exercise-row').nth(index).getByRole('button', { name: /^Swap/ }).click();
  const sheet = page.getByRole('dialog');
  await sheet.getByRole('radio', { name: /Machine is busy today/ }).click();
  const options = sheet.getByRole('radiogroup', { name: 'Pick the new exercise' }).getByRole('radio');
  await expect(options.first()).toBeVisible();
  await turnAll(page, sheet, options);

  await options.first().click();
  await sheet.getByRole('button', { name: 'Show other options' }).click();
  await expect(sheet.getByRole('button', { name: 'Swap', exact: true })).toBeDisabled();
  const name = (await options.first().locator('strong').innerText()).trim();
  await options.first().click();
  await sheet.getByRole('button', { name: `Swap to ${name}` }).click();
  await expect(sheet).toHaveCount(0);
  await expect(page.getByTestId('exercise-row').nth(index)).toContainText(name);
});
