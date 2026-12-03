<script lang="ts">
  import Icon from './Icon.svelte';
  import Field from './Field.svelte';
  import ThemeToggle from './ThemeToggle.svelte';
  import { app } from '../lib/store.svelte';
  import type { Theme } from '../lib/theme';

  let { theme = $bindable('light') }: { theme: Theme } = $props();

  let picker: HTMLInputElement;
  const off = $derived(!app.file);
  const force = $derived(app.inputs.mode === 'force_extension');
  const errFor = (...fields: string[]) =>
    app.error && fields.includes(app.error.field) ? app.error.message : null;
  const general = $derived(errFor('genel', 'range'));

  /** Blank box -> null, otherwise the number (NaN is treated as blank). */
  const num = (s: string): number | null => {
    const v = s.trim() === '' ? NaN : Number(s.replace(',', '.'));
    return Number.isFinite(v) ? v : null;
  };

  function picked() {
    const f = picker.files?.[0];
    if (f) void app.loadFile(f);
    picker.value = '';
  }
</script>

<header class="strip card">
  <div class="row">
    <h1>MaterialFit</h1>

    {#if app.file}
      <span class="chip" title={app.file.name}>
        <Icon name="file" size={16} />
        <span class="name">{app.file.name}</span>
        <span class="mono rows">{app.file.rows} satır</span>
      </span>
      <button onclick={() => app.reset()}><Icon name="reset" size={16} /> Boş hâle dön</button>
    {:else}
      <button class="primary" onclick={() => picker.click()}><Icon name="upload" size={16} /> Dosya yükle</button>
      <button onclick={() => app.loadSample()}><Icon name="flask" size={16} /> Örnek veri</button>
    {/if}
    <input bind:this={picker} type="file" accept=".csv,.txt,.xlsx,.xls" hidden onchange={picked} />

    <div class="seg" role="group" aria-label="Veri türü">
      <button class:on={!force} disabled={off} onclick={() => app.setInput('mode', 'stress_strain')}>Gerilme–Birim şekil</button>
      <button class:on={force} disabled={off} onclick={() => app.setInput('mode', 'force_extension')}>Kuvvet–Uzama</button>
    </div>

    <span class="spacer"></span>
    <span class="status" aria-live="polite">{app.busy ? 'Hesaplanıyor…' : ''}</span>
    <ThemeToggle bind:theme />
  </div>

  <div class="row inputs">
    <Field label="X sütunu" wide error={errFor('columns')}>
      <select disabled={off} value={app.inputs.x_col} onchange={(e) => app.setInput('x_col', e.currentTarget.value)}>
        {#each app.file?.columns ?? [] as c}<option value={c}>{c}</option>{/each}
      </select>
    </Field>
    <Field label="Y sütunu" wide>
      <select disabled={off} value={app.inputs.y_col} onchange={(e) => app.setInput('y_col', e.currentTarget.value)}>
        {#each app.file?.columns ?? [] as c}<option value={c}>{c}</option>{/each}
      </select>
    </Field>
    {#if force}
      <Field label="A₀ (mm²)" error={errFor('A0')}>
        <input class="mono" inputmode="decimal" disabled={off} value={app.inputs.A0 ?? ''}
          oninput={(e) => app.setInput('A0', num(e.currentTarget.value))} />
      </Field>
      <Field label="L₀ (mm)" error={errFor('L0')}>
        <input class="mono" inputmode="decimal" disabled={off} value={app.inputs.L0 ?? ''}
          oninput={(e) => app.setInput('L0', num(e.currentTarget.value))} />
      </Field>
    {/if}
    <Field label="ν" error={errFor('nu')}>
      <input class="mono" type="number" min="0" max="0.49" step="0.01" disabled={off} value={app.inputs.nu}
        oninput={(e) => { const v = num(e.currentTarget.value); if (v !== null) app.setInput('nu', v); }} />
    </Field>
    <Field label="Z (%)" error={errFor('Z')}>
      <input class="mono" inputmode="decimal" placeholder="yok" disabled={off} value={app.inputs.z_pct ?? ''}
        oninput={(e) => app.setInput('z_pct', num(e.currentTarget.value))} />
    </Field>
    <p class="general" role={general ? 'alert' : undefined}>{general ?? ''}</p>
  </div>
</header>

<style>
  .strip { padding: 14px 18px 6px; display: flex; flex-direction: column; gap: 12px; }
  .row { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 12px; }
  .inputs { align-items: flex-start; }
  h1 { margin: 0 8px 0 0; font-size: 18px; }
  button { display: inline-flex; align-items: center; gap: 6px; }
  .chip {
    display: inline-flex; align-items: center; gap: 8px; max-width: 320px;
    padding: 6px 12px; border-radius: 999px; background: var(--tint); color: var(--accent-ink);
  }
  .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 600; }
  .rows { font-size: 12px; color: var(--muted); }
  .seg { display: inline-flex; gap: 4px; padding: 3px; border-radius: 999px; background: var(--field); }
  .seg button { background: transparent; padding: 5px 14px; }
  .seg button.on { background: var(--tab-active); color: var(--tab-active-ink); }
  .spacer { flex: 1; }
  .status { font-size: 12px; color: var(--muted); min-width: 90px; text-align: right; }
  .general { margin: 0; align-self: center; font-size: 12px; color: var(--series-2); }
</style>
