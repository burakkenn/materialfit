<script lang="ts">
  import TopStrip from './components/TopStrip.svelte';
  import DropZone from './components/DropZone.svelte';
  import RangeControl from './components/RangeControl.svelte';
  import ChartPanel from './components/ChartPanel.svelte';
  import { app } from './lib/store.svelte';
  import { loadTheme, type Theme } from './lib/theme';

  let theme: Theme = $state('light');
  loadTheme().then((t) => (theme = t));

  const res = $derived(app.result);
  const rangeError = $derived(app.error?.field === 'range' ? app.error.message : null);
</script>

<main>
  <TopStrip bind:theme />
  <DropZone />

  {#if app.file}
    <!-- Old results stay visible but dimmed while a recalculation is pending. -->
    <div class="body" class:dim={app.pending}>
      <section class="card pad">
        <RangeControl
          value={app.inputs.range}
          auto={res?.auto_range ?? [0, 1]}
          max={res ? Math.ceil(res.stress_max) : 1}
          disabled={!res}
          error={rangeError}
          onchange={(r) => app.setInput('range', r)} />
      </section>
      <section class="card"><ChartPanel /></section>
      <section class="card placeholder">Sonuç kartları (Görev 9–10).</section>
    </div>
  {/if}
</main>

<style>
  main { max-width: 1280px; margin: 0 auto; padding: 20px 24px; display: flex; flex-direction: column; gap: 16px; }
  .body { display: grid; gap: 16px; transition: opacity 150ms; }
  .body.dim { opacity: 0.55; }
  .pad { padding: 16px 18px; }
  .placeholder { padding: 32px; color: var(--muted); }
</style>
