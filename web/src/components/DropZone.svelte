<script lang="ts">
  import { onMount } from 'svelte';
  import Icon from './Icon.svelte';
  import { app } from '../lib/store.svelte';
  import { ACCEPT } from '../lib/files';

  let dragging = $state(false);
  let depth = 0;
  let picker: HTMLInputElement;

  const hasFiles = (e: DragEvent) => !!e.dataTransfer?.types?.includes('Files');

  function onDragEnter(e: DragEvent) {
    if (!hasFiles(e)) return;
    e.preventDefault();
    depth++;
    dragging = true;
  }
  function onDragOver(e: DragEvent) {
    if (!hasFiles(e)) return;
    e.preventDefault(); // required so the drop event fires
    dragging = true;
  }
  function onDragLeave() {
    depth = Math.max(0, depth - 1);
    if (depth === 0) dragging = false;
  }
  function onDrop(e: DragEvent) {
    if (!hasFiles(e)) return;
    e.preventDefault();
    depth = 0;
    dragging = false;
    void app.loadFiles([...(e.dataTransfer?.files ?? [])]);
  }

  onMount(() => {
    window.addEventListener('dragenter', onDragEnter);
    window.addEventListener('dragover', onDragOver);
    window.addEventListener('dragleave', onDragLeave);
    window.addEventListener('drop', onDrop);
    return () => {
      window.removeEventListener('dragenter', onDragEnter);
      window.removeEventListener('dragover', onDragOver);
      window.removeEventListener('dragleave', onDragLeave);
      window.removeEventListener('drop', onDrop);
    };
  });

  function picked() {
    void app.loadFiles([...(picker.files ?? [])]);
    picker.value = '';
  }
</script>

{#if app.file}
  {#if dragging}
    <div class="overlay" aria-hidden="true"><Icon name="upload" size={32} /><p>Yeni dosyayı bırak</p></div>
  {/if}
{:else}
  <section class="zone" class:dragging aria-label="Dosya bırakma alanı">
    <span class="big"><Icon name="upload" size={40} /></span>
    <h2>Çekme testi dosyanı buraya bırak</h2>
    <p class="hint">ya da seçmek için tıkla. Aynı malzemenin birkaç deneyini birlikte bırakırsan ortalaması alınır.</p>
    <p class="fmt mono">CSV · TXT · XLSX</p>
    <div class="actions">
      <button class="primary" onclick={() => picker.click()} disabled={app.busy}>Dosya seç</button>
      <button onclick={() => app.loadSample()} disabled={app.busy}>Örnek veriyle dene</button>
    </div>
    {#if app.error && app.error.field === 'file'}
      <p class="err" role="alert">{app.error.message}</p>
    {/if}
  </section>
{/if}
<input bind:this={picker} type="file" accept={ACCEPT} multiple hidden onchange={picked} />

<style>
  .zone {
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px;
    min-height: 360px; padding: 32px; text-align: center;
    border: 2px dashed var(--line); border-radius: var(--radius-card);
    transition: background-color 150ms, border-color 150ms;
  }
  .zone.dragging { background: var(--tint); border-color: var(--accent); }
  .big { color: var(--accent-ink); }
  h2 { margin: 8px 0 0; font-size: 20px; }
  .hint { margin: 0; color: var(--muted); }
  .fmt { margin: 0; font-size: 12px; color: var(--muted); }
  .actions { display: flex; gap: 10px; margin-top: 14px; }
  .err { margin: 10px 0 0; color: var(--series-2); }
  .overlay {
    position: fixed; inset: 0; z-index: 10; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 8px; pointer-events: none;
    background: var(--tint); opacity: 0.92; color: var(--accent-ink);
  }
  .overlay p { margin: 0; font-weight: 600; }
</style>
