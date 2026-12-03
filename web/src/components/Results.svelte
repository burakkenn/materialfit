<script lang="ts">
  import { untrack } from 'svelte';
  import { app } from '../lib/store.svelte';
  import { gpa, mpa, pct, num } from '../lib/format';
  import { changedKeys, type Results } from '../lib/diff';

  const res = $derived(app.result);
  const r = $derived(res?.results ?? null);

  type Row = { key: string; label: string; value: string; unit: string };
  const rows = $derived.by<Row[]>(() => {
    const x = r;
    const out: Row[] = [
      { key: 'E', label: 'E', value: x ? gpa(x.E) : '', unit: 'GPa' },
      { key: 'rp02', label: 'Rp0.2', value: x ? (res?.brittle ? '—' : mpa(x.rp02)) : '', unit: 'MPa' },
      { key: 'uts', label: 'UTS', value: x ? mpa(x.uts) : '', unit: 'MPa' },
      { key: 'ag', label: 'Uniform uzama', value: x ? pct(x.ag) : '', unit: '%' },
      { key: 'af', label: 'Kopma uzaması', value: x ? pct(x.af) : '', unit: '%' },
      { key: 'n', label: 'Hollomon n', value: x ? num(x.n, 3) : '', unit: '' },
    ];
    if (x && x.upper_yield !== null && x.lower_yield !== null) {
      out.push({ key: 'yield', label: 'Üst / alt akma', value: `${mpa(x.upper_yield)} / ${mpa(x.lower_yield)}`, unit: 'MPa' });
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

<div class="results" class:dim={app.busy && !!r} aria-busy={app.busy}>
  <h2>Sonuçlar</h2>
  {#each rows as row (row.key)}
    {#key gen}
      <div class="row" class:flash={flash.has(row.key)}>
        <span class="label">{row.label}</span>
        {#if r}
          <span class="val mono">{row.value}{#if row.unit}<small>{row.unit}</small>{/if}</span>
        {:else}
          <span class="skel" aria-hidden="true"></span>
        {/if}
      </div>
    {/key}
  {/each}
  {#if r && !app.busy && r.r2 !== null}
    <p class="r2 mono">R² (E) = {num(r.r2, 4)}</p>
  {/if}
</div>

<style>
  .results { padding: 16px 18px; transition: opacity 150ms; }
  .results.dim { opacity: 0.55; }
  h2 { margin: 0 0 8px; font-size: 14px; color: var(--muted); font-weight: 600; }
  .row { display: flex; justify-content: space-between; align-items: center; min-height: 34px; padding: 0 8px; margin: 0 -8px; border-radius: 8px; }
  .label { color: var(--muted); }
  .val { font-size: 16px; font-weight: 600; }
  .val small { margin-left: 4px; font-size: 12px; font-weight: 400; color: var(--muted); }
  .skel { width: 72px; height: 12px; border-radius: 6px; background: var(--field); }
  .r2 { margin: 6px 0 0; font-size: 12px; color: var(--muted); }
  .flash { animation: flash 900ms ease-out; }
  @keyframes flash { from { background: var(--tint); } to { background: transparent; } }
</style>
