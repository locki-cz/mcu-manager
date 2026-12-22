<template>
  <div class="d-flex align-center justify-end">
    <span role="status" class="mr-2">{{ feedback }}</span>
    <v-btn small text color="primary" :disabled="!text" @click="copy">
      <v-icon small left>{{ icon }}</v-icon>Copy log
    </v-btn>
  </div>
</template>
<script lang="ts">
import { mdiContentCopy } from '@mdi/js'
import { Component, Prop, Vue } from 'vue-property-decorator'
import { copyText } from './clipboard'
@Component
export default class CopyLog extends Vue {
  @Prop({ required: true }) readonly text!: string
  icon = mdiContentCopy
  feedback = ''
  timer = 0
  async copy() {
    window.clearTimeout(this.timer)
    try { await copyText(this.text); this.feedback = 'Copied' }
    catch { this.feedback = 'Clipboard unavailable' }
    this.timer = window.setTimeout(() => { this.feedback = '' }, 2500)
  }
  beforeDestroy() { window.clearTimeout(this.timer) }
}
</script>
