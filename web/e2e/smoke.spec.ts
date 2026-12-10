import { test, expect } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const ORIGIN = 'http://127.0.0.1:8599';

test('smoke: sample → results → export → theme', async ({ page }) => {
  const requests: string[] = [];
  const errors: string[] = [];
  page.on('request', (r) => requests.push(r.url()));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));

  // stands in for the system "Save as" window: records the suggested name and what gets written
  await page.addInitScript(() => {
    const w = window as unknown as Record<string, unknown>;
    w.showSaveFilePicker = async (opts: { suggestedName: string }) => ({
      createWritable: async () => ({
        write: async (b: Blob) => { w.__saved = { name: opts.suggestedName, text: await b.text() }; },
        close: async () => {},
      }),
    });
  });
  await page.goto('/');
  await expect(page.getByText('Çekme testi dosyanı buraya bırak')).toBeVisible();

  await page.getByRole('button', { name: 'Örnek veriyle dene' }).click();
  await expect(page.getByText('GPa').first()).toBeVisible({ timeout: 3000 });
  // one specimen: E and Rp0.2 carry a small "± …" (E window shifted a little)
  await expect(page.locator('.results .pm')).toHaveCount(2);

  await page.getByRole('tab', { name: /UTS sonrası/ }).click();
  await expect(page.getByLabel('α (Swift payı)')).toBeVisible();

  await page.getByRole('button', { name: /Workbench CSV indir/ }).click();
  const saved = await page.waitForFunction(() => (window as unknown as { __saved?: unknown }).__saved);
  const { name, text } = (await saved.jsonValue()) as { name: string; text: string };
  expect(name).toBe('ornek_celik_ansys.csv');
  expect(text.replace(/^\uFEFF/, '').split(/\r?\n/)[0]).toBe('Plastic Strain [-],Stress [MPa]');

  await page.getByRole('button', { name: /Sonu\u00E7 \u00F6zetini kaydet/ }).click();
  const summary = await page.waitForFunction(
    () => ((window as unknown as { __saved?: { name: string } }).__saved?.name.endsWith('.xlsx') ? true : null));
  expect(await summary.jsonValue()).toBe(true);
  const xlsx = await page.evaluate(() => (window as unknown as { __saved: { name: string; text: string } }).__saved);
  expect(xlsx.name).toBe('ornek_celik_ozet.xlsx');
  expect(xlsx.text.startsWith('PK')).toBe(true); // an xlsx file is a zip archive

  await page.getByRole('button', { name: 'Koyu temaya geç' }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.getByLabel('Çalışma adı').fill('Deneme çeliği');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  // the open work comes back by itself after a reload, name included
  await expect(page.getByLabel('Çalışma adı')).toHaveValue('Deneme çeliği', { timeout: 3000 });
  await expect(page.getByText('GPa').first()).toBeVisible();
  await page.getByRole('button', { name: 'Boş hâle dön' }).click();
  await expect(page.getByRole('region', { name: 'Son çalışmalar' })).toContainText('Deneme çeliği');

  expect(errors).toEqual([]);
  const outside = requests.filter(
    (u) => !(u.startsWith(ORIGIN) || u.startsWith('data:') || u.startsWith('blob:')),
  );
  expect(outside).toEqual([]);
});

test('several specimens: average → one specimen → back', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  const [head, ...rows] = (await readFile('../samples/ornek_celik.csv', 'utf8')).trim().split(/\r?\n/);
  const sep = head.includes(';') ? ';' : ',';
  const forceCol = head.split(sep).findIndex((h) => /kuvvet|force/i.test(h));
  const files = [1, 1.03, 0.96].map((k, i) => ({
    name: `deney${i + 1}.csv`, mimeType: 'text/csv',
    buffer: Buffer.from([head, ...rows.map((r) => r.split(sep)
      .map((v, c) => (c === forceCol ? String(Number(v.replace(',', '.')) * k) : v)).join(sep))].join('\n')),
  }));

  await page.goto('/');
  await page.locator('input[type=file]').first().setInputFiles(files);
  // Force data needs A₀ and L₀; typed once on the average screen, they apply to all three.
  await page.getByLabel('A₀ (mm²)').fill('78.5');
  await page.getByLabel('L₀ (mm)').fill('50');
  await expect(page.getByText('Ortalama (3 numune)')).toBeVisible();
  await expect(page.locator('.results')).toContainText('±');
  await page.screenshot({ path: 'test-results/ortalama.png' });

  await page.getByRole('button', { name: 'Numuneler (3)' }).click();
  await page.getByRole('button', { name: /deney2\.csv/ }).click();
  await expect(page.getByRole('heading', { name: 'Sonuçlar' })).toBeVisible();
  await expect(page.locator('.results')).not.toContainText('±');
  await page.screenshot({ path: 'test-results/numune.png' });

  await page.getByRole('button', { name: 'Ortalama', exact: true }).click();
  await page.getByRole('button', { name: 'Numune ekle' }).click({ trial: true });
  await page.locator('input[type=file]').nth(1).setInputFiles([{ ...files[0], name: 'deney4.csv' }]);
  await expect(page.getByText('Ortalama (4 numune)')).toBeVisible();
  await expect(page.getByText('±1 sapma')).toBeVisible();
  await page.getByLabel('deney3.csv ortalamaya dahil').uncheck();
  await expect(page.getByText('Ortalama (3 numune)')).toBeVisible();
  // a browser without the "Save as" window: plain download with the suggested name
  await page.evaluate(() => { delete (window as unknown as Record<string, unknown>).showSaveFilePicker; });
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: /Workbench CSV indir/ }).click(),
  ]);
  expect(download.suggestedFilename()).toBe('deney1_ortalama_3_numune_ansys.csv');
  expect((await readFile(await download.path(), 'utf8')).split(/\r?\n/).length).toBeGreaterThan(10);
  expect(errors).toEqual([]);
});

test('machine export: kN + extensometer taken off → continued with the crosshead', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  const [head, ...rows] = (await readFile('../samples/ornek_celik.csv', 'utf8')).trim().split(/\r?\n/);
  const sep = head.includes(';') ? ';' : ',';
  const cols = head.split(sep);
  const fi = cols.findIndex((h) => /kuvvet|force/i.test(h));
  const ei = cols.findIndex((h) => /uzama|ext/i.test(h));
  const num = (v: string) => Number(v.replace(',', '.'));
  const lines = rows.map((r) => {
    const v = r.split(sep);
    const ext = num(v[ei]);
    const keep = ext < 1.5; // extensometer off at 1.5 mm (3 % over L0 = 50)
    return [keep ? String(ext) : '', String(num(v[fi]) / 1000), String(ext * 1.4 + 0.3)].join(';');
  });
  const file = { name: 'makine.csv', mimeType: 'text/csv',
    buffer: Buffer.from(['Extensometer (mm);Load (kN);Crosshead (mm)', ...lines].join('\n')) };

  await page.goto('/');
  await page.locator('input[type=file]').first().setInputFiles(file);
  await page.getByRole('button', { name: 'Kuvvet–Uzama' }).click();
  await page.getByLabel('A₀ (mm²)').fill('78.5');
  await page.getByLabel('L₀ (mm)').fill('50');
  await expect(page.getByLabel('Devam sütunu')).toHaveValue('Crosshead (mm)');
  await expect(page.getByText(/birleştirildi/)).toBeVisible({ timeout: 3000 });
  await expect(page.getByText(/kN olarak okundu/)).toBeVisible();
  await page.getByLabel('Devam sütunu').selectOption('');
  await expect(page.getByText(/sonrası kullanılmadı/)).toBeVisible({ timeout: 3000 });
  expect(errors).toEqual([]);
});
