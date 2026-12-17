<template>
  <text-files-page :areas="['commands']" kind="commands" />
</template>

<script setup lang="ts">
/** Comandi del gioco (`definitions/commands/*.yaml`): alias, livello, posizione, attese e comandi dichiarativi, a strati. */
import TextFilesPage from './TextFilesPage.vue'
</script>
