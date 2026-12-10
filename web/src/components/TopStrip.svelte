<script lang="ts">
  import Icon from './Icon.svelte';
  import Field from './Field.svelte';
  import NumberBox from './NumberBox.svelte';
  import A0Calc from './A0Calc.svelte';
  import { parseNum } from '../lib/parse';
  import { ACCEPT } from '../lib/files';
  import ThemeToggle from './ThemeToggle.svelte';
  import { app } from '../lib/store.svelte';
  import type { Theme } from '../lib/theme';

  let { theme = $bindable('light') }: { theme: Theme } = $props();

  let picker: HTMLInputElement;
  let adder: HTMLInputElement;
  const off = $derived(!app.file);
  const force = $derived(app.inputs.mode === 'force_extension');
  const errFor = (...fields: string[]) =>
    app.error && fields.includes(app.error.field) ? app.error.message : null;
  const general = $derived(errFor('genel'));
  /** "✓ dosyadan" while the box still holds the value read from the file's header. */
  const fromFile = (k: 'A0' | 'L0') =>
    app.file?.defaults_from_file && app.inputs[k] !== null && app.inputs[k] === app.file.defaults[k] ? '✓ dosyadan' : null;

  function added() {
    void app.addFiles([...(adder.files ?? [])]);
    adder.value = '';
  }

  function picked() {
    void app.loadFiles([...(picker.files ?? [])]);
    picker.value = '';
  }
</script>

<header class="strip card">
  <div class="row">
    <h1>MaterialFit</h1>

    {#if app.file}
      <label class="title" title="Çalışmanın adı: son çalışmalar listesinde ve CSV adında görünür">
        <Icon name="pencil" size={14} />
        <input value={app.title} placeholder="adsız çalışma" maxlength="60" aria-label="Çalışma adı"
          oninput={(e) => app.setTitle(e.currentTarget.value)} />
      </label>
      <span class="chip" title={app.isAverage ? undefined : app.file.name}>
        <Icon name="file" size={16} />
        {#if app.isAverage}
          <span class="name">{app.specimens.length} numune</span>
        {:else}
          <span class="name">{app.file.name}</span>
          <span class="mono rows">{app.file.rows} satır</span>
        {/if}
      </span>
      {#if !app.file.is_sample}
        <button onclick={() => adder.click()} title="Aynı malzemenin başka deneylerini ekle"><Icon name="plus" size={16} /> Numune ekle</button>
      {/if}
      <button onclick={() => app.reset()}><Icon name="reset" size={16} /> Boş hâle dön</button>
    {:else}
      <button class="primary" onclick={() => picker.click()}><Icon name="upload" size={16} /> Dosya yükle</button>
      <button onclick={() => app.loadSample()}><Icon name="flask" size={16} /> Örnek veri</button>
    {/if}
    {#if errFor('file') ?? app.skipped}<span class="fileerr" role="alert">{errFor('file') ?? app.skipped}</span>{/if}
    <input bind:this={picker} type="file" accept={ACCEPT} multiple hidden onchange={picked} />
    <input bind:this={adder} type="file" accept={ACCEPT} multiple hidden onchange={added} />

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
    <Field label="Devam sütunu" wide>
      <select disabled={off} value={app.inputs.x2_col ?? ''}
        title="Ekstensometre deney ortasında çıkarıldıysa eğri bu sütunla (makine uzaması) sürdürülür"
        onchange={(e) => app.setInput('x2_col', e.currentTarget.value || null)}>
        <option value="">yok</option>
        {#each app.file?.columns ?? [] as c}<option value={c}>{c}</option>{/each}
      </select>
    </Field>
    {#if force}
      <Field label="A₀ (mm²)" error={errFor('A0')} hint={fromFile('A0')}>
        <NumberBox disabled={off} value={app.inputs.A0} onchange={(v) => app.setInput('A0', v)} />
      </Field>
      <A0Calc disabled={off} onapply={(v) => app.setInput('A0', v)} />
      <Field label="L₀ (mm)" error={errFor('L0')} hint={fromFile('L0')}>
        <NumberBox disabled={off} value={app.inputs.L0} onchange={(v) => app.setInput('L0', v)} />
      </Field>
    {/if}
    <Field label="ν" error={errFor('nu')}>
      <input class="mono" type="number" min="0" max="0.49" step="0.01" disabled={off} value={app.inputs.nu}
        oninput={(e) => { const v = parseNum(e.currentTarget.value); if (v !== null && v !== undefined) app.setInput('nu', v); }} />
    </Field>
    <Field label="E sabit (GPa)" mid error={errFor('E_fixed')}
      hint={app.inputs.E_fixed === null ? 'boş: otomatik bulunur' : 'Rp0.2 bu E ile bulunur'} quiet>
      <NumberBox placeholder="otomatik" disabled={off} value={app.inputs.E_fixed}
        onchange={(v) => app.setInput('E_fixed', v)} />
    </Field>
    <Field label="Z (%)" error={errFor('Z')}>
      <NumberBox placeholder="yok" disabled={off} value={app.inputs.z_pct} onchange={(v) => app.setInput('z_pct', v)} />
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
  .title {
    display: inline-flex; align-items: center; gap: 6px; width: 170px;
    padding: 0 12px; border-radius: 999px; background: var(--field); color: var(--muted);
  }
  .title:focus-within { color: var(--accent-ink); box-shadow: 0 0 0 2px var(--tint); }
  .title input {
    flex: 1; min-width: 0; border: 0; background: transparent; padding: 6px 0;
    font-weight: 600; color: var(--ink); box-shadow: none; outline: none;
  }
  .title input::placeholder { color: var(--muted); font-weight: 500; }
  .chip {
    display: inline-flex; align-items: center; gap: 8px; max-width: 240px;
    padding: 6px 12px; border-radius: 999px; background: var(--tint); color: var(--accent-ink);
  }
  .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 600; }
  .rows { flex: none; white-space: nowrap; font-size: 12px; color: var(--muted); }
  .seg { display: inline-flex; gap: 4px; padding: 3px; border-radius: 999px; background: var(--field); }
  .seg button { background: transparent; padding: 5px 14px; }
  .seg button.on { background: var(--tab-active); color: var(--tab-active-ink); }
  .fileerr { font-size: 12px; color: var(--series-2); }
  .spacer { flex: 1; }
  .status { font-size: 12px; color: var(--muted); text-align: right; }
  .general { margin: 0; align-self: center; font-size: 12px; color: var(--series-2); }
</style>
