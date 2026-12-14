<script lang="ts">
  import { untrack } from 'svelte';
  import { app } from '../lib/store.svelte';
  import { gpa, mpa, pct, num } from '../lib/format';
  import { changedKeys, type Results } from '../lib/diff';
  import Icon from './Icon.svelte';
  import { t, tr } from '../lib/i18n.svelte';
  import * as api from '../lib/api';
  import { saveBlob, summaryName } from '../lib/save';

  let saveErr = $state<string | null>(null);

  async function saveSummary() {
    const req = app.request();
    if (!req) return;
    saveErr = null;
    try {
      const blob = await api.exportSummary(req, app.title.trim());
      const name = app.isAverage
        ? summaryName(app.specimens[0].info.name, app.specimens.filter((p) => p.included).length, app.title)
        : summaryName(app.file?.name ?? '', undefined, app.title, app.multi);
      await saveBlob(blob, name);
    } catch (e) {
      saveErr = e instanceof api.ApiError ? e.message : 'Özet kaydedilemedi.';
    }
  }

  const res = $derived(app.result);
  const r = $derived(res?.results ?? null);

  const sd = $derived(res?.stats?.sd ?? null);
  /** Adds "± sd" on the average screen. */
  const pm = (key: string, text: string, fmt: (v: number | null) => string) =>
    sd && sd[key] !== null && sd[key] !== undefined ? `${text} ± ${fmt(sd[key])}` : text;

  /** One specimen: ± from shifting the E window (shown small, after the value). */
  const unc = (v: number | null | undefined, fmt: (v: number | null) => string) =>
    !sd && v !== null && v !== undefined ? fmt(v) : undefined;
  /** E this uncertain (share of E) gets a hint to type E in. */
  const E_WARN = 0.03;
  const eWarn = $derived(r && !sd && r.E_unc != null && r.E != null && r.E > 0 && r.E_unc / r.E > E_WARN
    ? Math.round((r.E_unc / r.E) * 100) : null);

  type Row = { key: string; label: string; value: string; unit: string; tag?: string; pm?: string };
  const rows = $derived.by<Row[]>(() => {
    const x = r;
    const out: Row[] = [
      { key: 'E', label: 'E', value: x ? (x.E_fixed ? gpa(x.E) : pm('E', gpa(x.E), gpa)) : '', unit: 'GPa',
        tag: x?.E_fixed ? t('sabit') : undefined, pm: unc(x?.E_unc, (v) => num(v === null ? null : v / 1000, v !== null && v < 1000 ? 2 : 1)) },
      { key: 'rp02', label: t('Rp0,2'), value: x ? (res?.brittle ? '—' : pm('rp02', mpa(x.rp02), mpa)) : '', unit: 'MPa',
        pm: res?.brittle ? undefined : unc(x?.rp02_unc, (v) => num(v, v !== null && v >= 0.05 && v < 10 ? 1 : 0)) },
      { key: 'uts', label: 'UTS', value: x ? pm('uts', mpa(x.uts), mpa) : '', unit: 'MPa' },
      { key: 'ag', label: t('Üniform uzama'), value: x ? pm('ag', pct(x.ag), pct) : '', unit: '%' },
      { key: 'af', label: t('Kopma uzaması'), value: x ? pm('af', pct(x.af), pct) : '', unit: '%' },
      { key: 'n', label: 'Hollomon n', value: x ? pm('n', num(x.n, 3), (v) => num(v, 3)) : '', unit: '' },
    ];
    if (x && x.upper_yield !== null && x.lower_yield !== null) {
      out.push({ key: 'yield', label: t('Üst / alt akma'), value: `${mpa(x.upper_yield)} / ${mpa(x.lower_yield)}`, unit: 'MPa' });
    }
    return out;
  });

  // Rows whose value changed flash for 900 ms; a new generation restarts the animation.
  let flash = $state<Set<string>>(new Set());
  let gen = $state(0);
  let prev: Results | null = null;
  let timer: ReturnType<typeof setTimeout> | null = null;

  $effect(() => {
    const next = r;
    untrack(() => {
      if (!next) { prev = null; flash = new Set(); return; }
      const keys = changedKeys(prev, next);
      prev = { ...next };
      if (keys.has('upper_yield') || keys.has('lower_yield')) keys.add('yield');
      if (!keys.size) return;
      flash = keys;
      gen++;
      if (timer) clearTimeout(timer);
      timer = setTimeout(() => (flash = new Set()), 900);
    });
  });
</script>

<div class="results" aria-busy={app.busy}>
  <h2>{res?.stats ? t('Ortalama ({n} numune)', { n: res.stats.n_specimens }) : t('Sonuçlar')}</h2>
  {#each rows as row (row.key)}
    {#key gen}
      <div class="row" class:flash={flash.has(row.key)}>
        <span class="label">{row.label}{#if row.tag}<span class="tag">{row.tag}</span>{/if}</span>
        {#if r}
          <span class="val mono">{row.value}{#if row.pm}<span class="pm"> ± {row.pm}</span>{/if}{#if row.unit}<small>{row.unit}</small>{/if}</span>
        {:else}
          <span class="skel" aria-hidden="true"></span>
        {/if}
      </div>
    {/key}
  {/each}
  <p class="r2 mono">{r?.E_fixed ? t('E elle girildi (ölçülmedi)') : sd ? t('± numuneler arası standart sapma') : r && r.r2 !== null ? `R² (E) = ${num(r.r2, 4)}` : ' '}</p>
  {#if eWarn !== null}
    <p class="warn">{t('⚠ E belirsiz (±%{v}): eğrinin başı doğrusal değil ya da gürültülü. E\'yi biliyorsan "E sabit" kutusuna yaz.', { v: eWarn })}</p>
  {/if}
  <button class="save" disabled={!res} onclick={saveSummary}
    title={t('Sonuçlar, ayarlar, E hesap aralığı, R², uyarılar ve her numune tek Excel dosyasında')}>
    <Icon name="download" size={16} /> {t('Sonuç özetini kaydet (Excel)')}
  </button>
  {#if saveErr}<p class="err" role="alert">{tr(saveErr)}</p>{/if}
</div>

<style>
  .results { padding: 16px 18px; }
  h2 { margin: 0 0 8px; font-size: 14px; color: var(--muted); font-weight: 600; }
  .row { display: flex; justify-content: space-between; align-items: center; min-height: 34px; padding: 0 8px; margin: 0 -8px; border-radius: 8px; }
  .label { color: var(--muted); }
  .val { font-size: 16px; font-weight: 600; white-space: nowrap; }
  .val small { margin-left: 4px; font-size: 12px; font-weight: 400; color: var(--muted); }
  .pm { margin-left: 6px; font-size: 13px; font-weight: 500; color: var(--muted); }
  .warn { margin: 6px 0 0; font-size: 12px; line-height: 1.4; color: var(--series-2); }
  .skel { width: 72px; height: 12px; border-radius: 6px; background: var(--field); }
  .r2 { margin: 6px 0 0; min-height: 18px; white-space: pre-wrap; font-size: 12px; color: var(--muted); }
  .tag { margin-left: 8px; padding: 2px 7px; border-radius: 999px; font-size: 10px; font-weight: 600;
    background: var(--tint); color: var(--accent-ink); vertical-align: middle; }
  .save { width: 100%; margin-top: 12px; display: flex; align-items: center; justify-content: center; gap: 8px; }
  .err { margin: 6px 0 0; font-size: 12px; color: var(--series-2); }
  .flash { animation: flash 900ms ease-out; }
  @keyframes flash { from { background: var(--tint); } to { background: transparent; } }
</style>
