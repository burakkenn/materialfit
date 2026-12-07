<script lang="ts">
  import TopStrip from './components/TopStrip.svelte';
  import DropZone from './components/DropZone.svelte';
  import RangeControl from './components/RangeControl.svelte';
  import ChartPanel from './components/ChartPanel.svelte';
  import Notes from './components/Notes.svelte';
  import Results from './components/Results.svelte';
  import Specimens from './components/Specimens.svelte';
  import AnsysBox from './components/AnsysBox.svelte';
  import { app } from './lib/store.svelte';
  import { loadTheme, type Theme } from './lib/theme';

  let theme: Theme = $state('light');
  loadTheme().then((t) => (theme = t));
  void app.restore(); // reopens the work that was open before the page was reloaded

  const res = $derived(app.result);
  const rangeError = $derived(app.error?.field === 'range' ? app.error.message : null);
</script>

<main>
  <TopStrip bind:theme />

  <div class="body">
    <div class="left" class:dim={app.pending && !!app.file}>
      {#if app.file}
        <Notes />
        {#if !app.isAverage}
          <section class="card pad enter" style="--i:0">
            <RangeControl
              value={app.inputs.range}
              auto={res?.auto_range ?? [0, 1]}
              max={res ? Math.ceil(res.stress_max) : 1}
              disabled={!res}
              error={rangeError}
              onchange={(r) => app.setInput('range', r)} />
          </section>
        {/if}
        <section class="card enter" style="--i:1"><ChartPanel /></section>
      {:else}
        <DropZone />
      {/if}
    </div>
    <aside class="right" class:dim={(app.pending || app.busy) && !!app.file && !!app.result}>
      {#if app.multi}<section class="card enter" style="--i:1"><Specimens /></section>{/if}
      <section class="card enter" style="--i:2"><Results /></section>
      <section class="card enter" style="--i:3"><AnsysBox /></section>
    </aside>
  </div>
  {#if app.file}<DropZone />{/if}
</main>

<style>
  main { max-width: 1280px; margin: 0 auto; padding: 20px 24px; display: flex; flex-direction: column; gap: 16px; }
  .body { display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 16px; align-items: start; }
  .left, .right { display: flex; flex-direction: column; gap: 16px; min-width: 0; transition: opacity 150ms; }
  .dim { opacity: 0.55; }
  .pad { padding: 16px 18px; }
  .enter { animation: enter 160ms ease-out both; animation-delay: calc(var(--i) * 50ms); }
  @keyframes enter { from { opacity: 0; } to { opacity: 1; } }
  @media (max-width: 1099px) { .body { grid-template-columns: minmax(0, 1fr); } }
</style>
