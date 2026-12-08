import { expect, freshUser, resolve, test, waitForContent } from './helpers';

// The rebuilt Nutrition screens (docs/superpowers/specs/2026-12-08-nutrition-rebuild-design.md): meal cards whose
// numbers add up (4/4/9), the day total against the targets, ingredient rows that fit a phone in English and Arabic,
// the recipe grouped by part, and no book photos. Read-only: the shared account.

const number = (s: string | null) => Number((s ?? '').replace(/[^\d]/g, ''));

test('meal card numbers add up', async ({ page }) => {
  await page.goto('/nutrition');
  const cards = page.getByTestId('meal-card');
  await expect(cards.first()).toBeVisible();
  let sum = 0;
  for (const card of await cards.all()) {
    const kcal = number(await card.getByTestId('meal-kcal').textContent());
    const [p, c, f] = await Promise.all(['p', 'c', 'f'].map(async (k) => number(await card.getByTestId(`meal-${k}`).textContent())));
    expect(Math.abs(kcal - (4 * p + 4 * c + 9 * f))).toBeLessThanOrEqual(9);
    sum += kcal;
  }
  expect(number(await page.getByTestId('day-total-kcal').textContent())).toBe(sum);
  await expect(page.getByTestId('day-target-kcal')).toBeVisible();
});

test('meal cards show the protein and carb amounts, raw or cooked', async ({ page }) => {
  await page.goto('/nutrition');
  const parts = page.getByTestId('meal-part');
  await expect(parts.first()).toBeVisible();
  const texts = await parts.allTextContents();
  expect(texts.some((x) => / g (raw|cooked)$|\d+½? \w+/.test(x))).toBe(true);
});

test('ingredient rows never overflow at phone width in English and Arabic', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  for (const lang of ['en', 'ar']) {
    await page.goto('/nutrition');
    if (lang === 'ar') {
      await page.getByRole('button', { name: /العربية|Arabic/ }).first().click();
      await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
    }
    const cards = page.getByTestId('meal-card');
    await expect(cards.first()).toBeVisible();
    for (const card of await cards.all()) {
      await card.getByRole('button', { expanded: false }).first().click();
      const rows = card.getByTestId('ingredient');
      await expect(rows.first()).toBeVisible();
      for (const row of await rows.all()) {
        const fit = await row.evaluate((el) => {
          const name = el.querySelector('[data-testid="ingredient-name"]') as HTMLElement;
          return { scroll: el.scrollWidth, client: el.clientWidth, name: name.getBoundingClientRect().width, row: el.getBoundingClientRect().width };
        });
        expect(fit.scroll).toBeLessThanOrEqual(fit.client);
        expect(fit.name).toBeGreaterThanOrEqual(fit.row * 0.5);
      }
    }
  }
});

test('recipe page groups ingredients by part', async ({ page }) => {
  await page.goto(await resolve(page, '/nutrition/recipes/:recipe'));
  const headings = page.getByTestId('recipe-group');
  await expect(headings.first()).toBeVisible();
  const order = ['Protein', 'Carb', 'Vegetables & fruit', 'Sauces & spices'];
  const seen = (await headings.allTextContents()).map((x) => x.trim());
  expect(seen.length).toBeGreaterThan(0);
  expect(seen).toEqual(order.filter((h) => seen.includes(h)));
});

test('recipe page: everyday amounts, the book it comes from, and Prep 3', async ({ page }) => {
  await page.goto(await resolve(page, '/nutrition/recipes/:recipe'));
  await expect(page.getByTestId('recipe-group').first()).toBeVisible();
  await expect(page.getByTestId('everyday').first()).toBeVisible(); // "1 cup" after the scaled grams
  await expect(page.getByTestId('recipe-source')).toContainText(/Diet & Cheat|Rafeqi/);
  // "Prep 3" shows three meals' worth in grams (counted foods too: 4 eggs → 600 g, as before the rebuild).
  const amounts = page.getByTestId('ingredient-amount');
  const texts = await amounts.allTextContents();
  const n = texts.findIndex((x) => /^\d+ g\b/.test(x.trim()));
  expect(n, texts.join(' | ')).toBeGreaterThanOrEqual(0);
  const one = Number(texts[n].trim().match(/^\d+/)![0]);
  await page.locator('label', { hasText: 'Prep 3' }).click();
  await expect(amounts.nth(n)).toHaveText(`${one * 3} g`);
});

test('recipe ingredient rows never overflow at phone width in Arabic', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto(await resolve(page, '/nutrition/recipes/:recipe'));
  await page.getByRole('button', { name: /العربية|Arabic/ }).first().click();
  await expect(page.locator('html')).toHaveAttribute('dir', 'rtl');
  await expect(page.getByTestId('recipe-group').first()).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
  for (const row of await page.locator('[data-testid="recipe-group"] + * li').all()) {
    const box = (await row.boundingBox())!;
    expect(box.x >= 0 && box.x + box.width <= 360).toBe(true);
  }
});

test('no book photos', async ({ page }) => {
  await page.goto('/nutrition');
  await expect(page.getByTestId('meal-card').first()).toBeVisible();
  await expect(page.locator('[data-testid="meal-photo"]')).toHaveCount(0);
  await page.goto(await resolve(page, '/nutrition/recipes/:recipe'));
  await expect(page.getByTestId('recipe-art')).toBeVisible();
  await expect(page.locator('[data-testid="meal-photo"], [data-testid="recipe-photo"]')).toHaveCount(0);
});

// The book meals have long names: in the weekly check-in's "Meals you'd like to change" they wrap inside the phone's
// width, and the Next button stays reachable.
test('long meal names wrap in the check-in, and Next still works', async ({ page }) => {
  await freshUser(page);
  await page.setViewportSize({ width: 360, height: 740 });
  for (const lang of ['en', 'ar']) {
    if (lang === 'ar') await page.getByRole('button', { name: /العربية|Arabic/ }).first().click();
    await page.goto('/check-in/nutrition');
    await waitForContent(page);
    await expect(page.locator('[role="group"] button').first()).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    expect(overflow, lang).toBeLessThanOrEqual(0);
    const chips = await page.locator('[role="group"] button').evaluateAll((els) => els.map((e) => e.getBoundingClientRect()).map((r) => [r.left, r.right]));
    for (const [left, right] of chips) expect(left >= 0 && right <= 360, `${lang}: ${left}-${right}`).toBe(true);
  }
  await page.getByRole('button', { name: /^(Next|التالي)$/ }).click({ timeout: 5000 });
  await expect(page).toHaveURL(/\/check-in\/life$/);
});

