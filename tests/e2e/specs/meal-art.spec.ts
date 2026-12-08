import { expect, resolve, test } from './helpers';

// Meal illustrations (frontend/src/components/MealArt.tsx): shown in every meal card's image box (there are no photos).
// They are decorative: the meal name is already text beside them, so screen readers skip them. Read-only: uses the shared account.
test('a meal card shows its illustration, hidden from screen readers, in English and Arabic', async ({ page }) => {
  await page.goto('/nutrition');
  const card = page.getByTestId('meal-card').first();
  const art = card.getByTestId('meal-art');
  await expect(art).toBeVisible();
  const svg = art.locator('svg');
  await expect(svg).toHaveAttribute('aria-hidden', 'true');
  await expect(svg).toHaveAttribute('data-meal-art', /^(chicken_rice|molokhia|ful|egg_pan|fish|oats|yogurt|pasta|tagine|wrap|toast|salad|soup|stuffed|eggs|pancakes|steak|shrimp|pizza|fruit_nuts|shake|rice_cakes|sambousek)$/);
  expect((await art.boundingBox())?.width).toBe(84);
  await expect(page.getByRole('img', { name: /./ })).toHaveCount(0); // the art adds no named images

  await page.getByRole('button', { name: /العربية|Arabic/ }).first().click();
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await expect(page.getByTestId('meal-card').first().getByTestId('meal-art').locator('svg')).toBeVisible();
});

test('the recipe page and Home show the illustration too', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('li svg[data-meal-art]').first()).toBeVisible();
  await page.goto(await resolve(page, '/nutrition/recipes/:recipe'));
  await expect(page.getByTestId('recipe-art').locator('svg[aria-hidden="true"]')).toBeVisible();
});
