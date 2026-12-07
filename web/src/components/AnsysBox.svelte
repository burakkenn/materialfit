<script lang="ts">
  import Icon from './Icon.svelte';
  import { app } from '../lib/store.svelte';
  import * as api from '../lib/api';
  import { num } from '../lib/format';
  import { csvName, saveBlob } from '../lib/save';

  const res = $derived(app.result);
  const brittle = $derived(res?.brittle ?? false);
  const off = $derived(!res);
  let open = $state(false);
  let copied = $state(false);
  let err = $state<string | null>(null);
  let copyTimer: ReturnType<typeof setTimeout> | null = null;

  async function downloadCsv() {
    const req = app.request();
    if (!req) return;
    err = null;
    try {
      const blob = await api.exportCsv(req);
      // the system "Save as" window opens with this name; the user can rename it and pick the folder
      const name = app.isAverage
        ? csvName(app.specimens[0].info.name, app.specimens.filter((p) => p.included).length, app.title)
        : csvName(app.file?.name ?? '', undefined, app.title, app.multi);
      await saveBlob(blob, name);
    } catch (e) {
      err = e instanceof api.ApiError ? e.message : 'CSV kaydedilemedi.';
    }
  }

  async function copyApdl() {
    const req = app.request();
    if (!req) return;
    err = null;
    try {
      await navigator.clipboard.writeText(await api.exportApdl(req));
      copied = true;
      if (copyTimer) clearTimeout(copyTimer);
      copyTimer = setTimeout(() => (copied = false), 2000);
    } catch (e) {
      err = e instanceof api.ApiError ? e.message : 'Panoya kopyalanamadı.';
    }
  }
</script>

<div class="ansys">
  <h2>ANSYS'e aktar</h2>

  {#if brittle && res}
    <p class="brittle">
      Plastisite tablosu yok (gevrek malzeme). Isotropic Elasticity: E = <span class="mono">{num(res.results.E, 0)} MPa</span>, ν = <span class="mono">{num(app.inputs.nu, 2)}</span>. ANSYS'te sadece E ve ν gir.
    </p>
  {:else}
    <button class="primary btn" disabled={off} onclick={downloadCsv}><Icon name="download" size={16} /> Workbench CSV indir</button>
    <button class="btn" disabled={off} aria-expanded={open} onclick={() => (open = !open)}>
      <Icon name="table" size={16} /> {open ? 'Tabloyu gizle' : 'Tabloyu göster'}
    </button>
  {/if}
  <button class="btn" disabled={off} onclick={copyApdl}>
    <Icon name={copied ? 'check' : 'copy'} size={16} /> {copied ? 'Kopyalandı' : 'APDL komutlarını kopyala'}
  </button>

  {#if err}<p class="err" role="alert">{err}</p>{/if}

  {#if open && res && !brittle}
    <div class="tbl">
      <table>
        <thead><tr><th>Plastik gerinim</th><th>Gerilme (MPa)</th><th>Kaynak</th></tr></thead>
        <tbody>
          {#each res.table as t}
            <tr><td class="mono">{num(t.eps, 5)}</td><td class="mono">{num(t.sigma, 1)}</td><td>{t.source}</td></tr>
          {/each}
        </tbody>
      </table>
    </div>
  {/if}

  <p class="unit"><span class="chip mono">Birimler: MPa · mm-t-N-s</span></p>
  <p class="warn">
    <Icon name="warn" size={16} />
    <span>Birim kontrolü: yapıştırmadan önce Engineering Data'da gerilme sütununun birimini <b>MPa</b> yap (veya Units menüsünden mm-t-N-s sistemini seç). Workbench varsayılan olarak Pa kullanıyorsa değerler 10⁶ kat küçük girilir.</span>
  </p>
</div>

<style>
  .ansys { padding: 16px 18px; display: flex; flex-direction: column; gap: 8px; }
  h2 { margin: 0 0 4px; font-size: 14px; color: var(--muted); font-weight: 600; }
  .btn { display: flex; align-items: center; justify-content: center; gap: 8px; width: 100%; transition: background-color 150ms; }
  .brittle { margin: 0; font-size: 13px; }
  .err { margin: 0; color: var(--series-2); font-size: 13px; }
  .tbl { max-height: 240px; overflow: auto; border-radius: 9px; background: var(--field); }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th { position: sticky; top: 0; background: var(--field); text-align: left; padding: 6px 8px; color: var(--muted); font-weight: 600; }
  td { padding: 4px 8px; }
  .unit { margin: 4px 0 0; }
  .chip { display: inline-block; padding: 3px 10px; font-size: 12px; border-radius: 999px; background: var(--tint); color: var(--accent-ink); }
  .warn { display: flex; gap: 8px; margin: 0; font-size: 12px; color: var(--muted); }
  .warn :global(svg) { flex: none; color: var(--series-2); margin-top: 1px; }
</style>
