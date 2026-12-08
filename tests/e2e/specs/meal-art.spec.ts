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

// /dev/meal-art is a development-only page (import.meta.env.DEV) that draws every dish family once.
test('every family renders', async ({ page }) => {
  await page.goto('/dev/meal-art');
  const arts = page.locator('svg[data-meal-art]');
  await expect(arts).toHaveCount(23);
  const names = await arts.evaluateAll((els) => els.map((e) => e.getAttribute('data-meal-art')));
  expect(new Set(names).size).toBe(23);
  expect(names).not.toContain('plate');
  for (const art of await arts.all()) await expect(art).toBeVisible();
});

test('the art keeps still for people who prefer reduced motion', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/dev/meal-art');
  await expect(page.locator('svg[data-meal-art]')).toHaveCount(23);
  const moving = await page.locator('svg [class*="ma-"]').evaluateAll((els) =>
    els.filter((e) => getComputedStyle(e).animationName !== 'none').length);
  expect(moving).toBe(0);

  await page.emulateMedia({ reducedMotion: 'no-preference' });
  const animated = await page.locator('svg [class*="ma-"]').evaluateAll((els) =>
    els.filter((e) => getComputedStyle(e).animationName !== 'none').length);
  expect(animated).toBeGreaterThan(0); // the check above isn't passing just because nothing ever animates
});
