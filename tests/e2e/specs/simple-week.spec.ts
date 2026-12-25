import { TODAY, WEEK_START, api, expect, freshUser, test, waitForContent } from './helpers';

const WIDE = () => document.documentElement.scrollWidth - document.documentElement.clientWidth;

test('a few meals, repeated: I choose it in Food, and lunch and dinner say when to cook', async ({ page }) => {
  await freshUser(page);
  await page.goto('/onboarding/food');
  await waitForContent(page);
  const question = page.getByRole('radiogroup', { name: 'How many different meals?' });
  await expect(question.getByRole('radio', { name: 'Lots of variety' })).toBeChecked();
  await question.getByText('A few, repeated').click();
  await expect(page.getByText('so you cook lunch and dinner once')).toBeVisible();
  expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page).toHaveURL(/\/onboarding\/calories$/);
  expect((await api(page, '/onboarding')).food.mealVariety).toBe('simple');
  expect((await page.request.post('/api/plan')).ok()).toBeTruthy();

  // Saturday cooks for two days; Sunday eats it and says so. Monday (today) starts the next two days.
  await page.goto(`/nutrition/day/${WEEK_START}`);
  await waitForContent(page);
  await expect(page.getByTestId('cook-ahead')).toHaveText(['Cook for 2 days', 'Cook for 2 days']);
  const saturday = await page.getByTestId('meal-card').locator('strong').allTextContents();
  await page.getByRole('link', { name: 'Next day' }).click();
  await expect(page.getByTestId('cook-ahead')).toHaveText(['Already cooked on Saturday', 'Already cooked on Saturday']);
  expect(await page.getByTestId('meal-card').locator('strong').allTextContents()).toEqual(saturday);
  await page.goto(`/nutrition/day/${TODAY}`);
  await waitForContent(page);
  await page.locator('button:visible', { hasText: 'عربي' }).first().click();
  await expect(page.getByTestId('cook-ahead').first()).toHaveText('اطبخ ليومين');
  expect(await page.evaluate(WIDE)).toBeLessThanOrEqual(0);

  await page.goto('/plan/why');
  await waitForContent(page);
  await expect(page.locator('[data-rule="nutrition.simple_week"]').first()).toContainText('قليلة وبتتكرر');
});
