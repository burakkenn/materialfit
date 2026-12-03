<script lang="ts">
  import TopStrip from './components/TopStrip.svelte';
  import DropZone from './components/DropZone.svelte';
  import { app } from './lib/store.svelte';
  import { loadTheme, type Theme } from './lib/theme';

  let theme: Theme = $state('light');
  loadTheme().then((t) => (theme = t));
</script>

<main>
  <TopStrip bind:theme />
  <DropZone />

  {#if app.file}
    <!-- Old results stay visible but dimmed while a recalculation is pending. -->
    <div class="body" class:dim={app.pending}>
      <section class="card placeholder">Grafikler ve E aralığı kaydırıcısı (Görev 8–10).</section>
      <section class="card placeholder">Sonuç kartları (Görev 8–10).</section>
    </div>
  {/if}
</main>

<style>
  main { max-width: 1280px; margin: 0 auto; padding: 20px 24px; display: flex; flex-direction: column; gap: 16px; }
  .body { display: grid; gap: 16px; transition: opacity 150ms; }
  .body.dim { opacity: 0.55; }
  .placeholder { padding: 32px; color: var(--muted); }
</style>
