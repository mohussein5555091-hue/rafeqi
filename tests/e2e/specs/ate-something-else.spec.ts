import { TODAY, api, expect, freshUser, test, waitForContent } from './helpers';

const WIDE = () => document.documentElement.scrollWidth - document.documentElement.clientWidth;

test('I ate something else: pick a dish and a size, see the day, undo, or say I skipped it', async ({ page }) => {
  await freshUser(page);
  await page.goto('/nutrition');
  await waitForContent(page);
  const lunch = page.getByTestId('meal-card').nth(1);
  const plan = await page.getByTestId('day-total-kcal').textContent();
  await lunch.getByRole('button', { name: 'I ate something else' }).click();
  const sheet = page.getByRole('dialog', { name: 'What did you eat instead?' });
  await expect(sheet.getByRole('button', { name: 'Save' })).toBeDisabled();
  const koshary = sheet.getByRole('radio', { name: /Koshary/ });
  const medium = await koshary.textContent();
  // The long list scrolls; it must not squash the button under it.
  expect((await sheet.getByRole('button', { name: 'Save' }).boundingBox())!.height).toBeGreaterThanOrEqual(44);
  await sheet.getByText('Large', { exact: true }).click();
  await expect(koshary).not.toHaveText(medium!);
  await koshary.click();
  expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);
  await sheet.getByRole('button', { name: 'Save' }).click();
  await expect(sheet).toHaveCount(0);
  await expect(lunch.getByTestId('ate')).toContainText(/You ate: Koshary \(Large\), about [\d,]+ kcal/);
  await expect(page.getByTestId('day-eaten')).toContainText('What you ate: about');
  await expect(page.getByTestId('day-total-kcal')).toHaveText(plan!); // the plan itself doesn't move
  expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);

  // Home names what was eaten.
  await page.goto('/');
  await waitForContent(page);
  await expect(page.getByText('Koshary')).toBeVisible();

  // Undo, then skipped, in Arabic.
  await page.goto(`/nutrition/day/${TODAY}`);
  await waitForContent(page);
  await lunch.getByTestId('ate').getByRole('button', { name: 'Undo' }).click();
  await expect(page.getByTestId('day-eaten')).toHaveCount(0);
  await page.locator('button:visible', { hasText: 'عربي' }).first().click();
  await lunch.getByRole('button', { name: 'أكلت حاجة تانية' }).click();
  await page.getByRole('dialog').getByRole('radio', { name: 'ماكلتش الوجبة دي' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'احفظ' }).click();
  await expect(lunch.getByTestId('ate')).toContainText('ماكلتش الوجبة دي');
  expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);
  const day = await api(page, `/meals/day/${TODAY}`);
  expect(day.meals[1].ate.id).toBe('skipped');
});

test('a day still to come has nothing to log', async ({ page }) => {
  await freshUser(page);
  await page.goto(`/nutrition/day/${TODAY.replace('05', '06')}`);
  await waitForContent(page);
  await expect(page.getByTestId('meal-card').first()).toBeVisible();
  await expect(page.getByRole('button', { name: 'I ate something else' })).toHaveCount(0);
});
