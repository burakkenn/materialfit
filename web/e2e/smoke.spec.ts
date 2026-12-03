import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const ORIGIN = 'http://127.0.0.1:8599';

test('smoke: sample → results → export → theme', async ({ page }) => {
  const requests: string[] = [];
  const errors: string[] = [];
  page.on('request', (r) => requests.push(r.url()));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));

  await page.goto('/');
  await expect(page.getByText('Çekme testi dosyanı buraya bırak')).toBeVisible();

  await page.getByRole('button', { name: 'Örnek veriyle dene' }).click();
  await expect(page.getByText('GPa').first()).toBeVisible({ timeout: 3000 });

  await page.getByRole('tab', { name: /UTS sonrası/ }).click();
  await expect(page.getByLabel('α (Swift payı)')).toBeVisible();

  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: /Workbench CSV indir/ }).click(),
  ]);
  expect(download.suggestedFilename()).toBe('materialfit_ansys.csv');
  const text = await readFile(await download.path(), 'utf8');
  expect(text.replace(/^\uFEFF/, '').split(/\r?\n/)[0]).toBe('Plastic Strain [-],Stress [MPa]');

  await page.getByRole('button', { name: 'Koyu temaya geç' }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');

  expect(errors).toEqual([]);
  const outside = requests.filter(
    (u) => !(u.startsWith(ORIGIN) || u.startsWith('data:') || u.startsWith('blob:')),
  );
  expect(outside).toEqual([]);
});
