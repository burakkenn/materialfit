<script lang="ts">
  import Icon from './Icon.svelte';
  import { t } from '../lib/i18n.svelte';

  let { canUndo, canRedo, onundo, onredo, onreset }: {
    canUndo: boolean; canRedo: boolean; onundo: () => void; onredo: () => void; onreset: () => void;
  } = $props();
</script>

<div class="tools" role="toolbar" aria-label={t('Yakınlaştırma geçmişi')}>
  <button type="button" aria-label={t('Geri al')} title={t('Geri al')} disabled={!canUndo} onclick={onundo}><Icon name="undo" size={17} /></button>
  <button type="button" aria-label={t('İleri al')} title={t('İleri al')} disabled={!canRedo} onclick={onredo}><Icon name="redo" size={17} /></button>
  <button type="button" aria-label={t('Tümünü göster')} title={t('Tümünü göster')} onclick={onreset}><Icon name="expand" size={17} /></button>
</div>

<style>
  .tools { position: absolute; right: 8px; top: 2px; z-index: 6; display: flex; gap: 4px; padding: 3px; background: var(--field); border-radius: 999px; }
  button { width: 34px; height: 34px; padding: 0; display: grid; place-items: center; background: transparent; border-radius: 999px; }
  button:hover:not(:disabled) { background: var(--card); }
  button:disabled { opacity: 0.45; cursor: default; }
  button:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }
</style>
