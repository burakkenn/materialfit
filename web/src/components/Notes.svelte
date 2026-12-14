<script lang="ts">
  import Icon from './Icon.svelte';
  import { tr } from '../lib/i18n.svelte';
  import { app } from '../lib/store.svelte';

  const notes = $derived((app.result?.notes ?? []).filter((n) => n.area === 'genel'));
</script>

{#if notes.length}
  <div class="notes">
    {#each notes as n}
      <p class:warn={n.kind === 'uyarı'} class:info={n.kind === 'bilgi'}>
        <Icon name={n.kind === 'uyarı' ? 'warn' : 'info'} size={16} />
        <span>{tr(n.text)}</span>
      </p>
    {/each}
  </div>
{/if}

<style>
  .notes { display: flex; flex-direction: column; gap: 4px; }
  p { display: flex; align-items: flex-start; gap: 8px; margin: 0; padding: 6px 12px; border-radius: 9px; font-size: 13px; }
  p :global(svg) { flex: none; margin-top: 1px; }
  .info { color: var(--accent-ink); background: var(--tint); }
  .warn { color: var(--series-2); background: color-mix(in srgb, var(--series-2) 12%, transparent); }
</style>
