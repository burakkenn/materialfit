<script lang="ts">
  import ThemeToggle from './components/ThemeToggle.svelte';
  import { loadTheme, type Theme } from './lib/theme';

  let theme: Theme = $state('light');
  loadTheme().then((t) => (theme = t));
</script>

<main>
  <header>
    <h1>MaterialFit</h1>
    <ThemeToggle bind:theme />
  </header>
  <section class="card placeholder">Arayüz yakında burada olacak.</section>
</main>

<style>
  main { max-width: 1280px; margin: 0 auto; padding: 24px; }
  header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
  h1 { margin: 0; font-size: 20px; }
  .placeholder { padding: 32px; color: var(--muted); }
</style>
