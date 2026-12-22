<template>
  <section class="flash-log-view">
    <v-alert v-if="workspace.historyError" dense text type="warning">{{ workspace.historyError }}</v-alert>
    <div class="flash-log-layout">
      <nav class="flash-log-records" aria-label="Flash log records">
        <button v-for="event in workspace.flashLogEvents" :key="event.id" type="button" :class="{ selected: workspace.selectedEvent?.id === event.id }" @click="workspace.recordedLog(event)">
          <v-icon small :color="workspace.resultOk(event.status) ? 'success' : 'warning'">{{ workspace.resultOk(event.status) ? workspace.icons.check : workspace.icons.warning }}</v-icon>
          <span><strong>{{ workspace.eventTitle(event) }}</strong><time>{{ workspace.dateTime(workspace.eventTime(event)) }}</time></span>
        </button>
        <p v-if="!workspace.flashLogEvents.length">{{ workspace.historyLoading ? 'Loading logs' : 'No recorded flash logs' }}</p>
      </nav>
      <section v-if="workspace.selectedEvent" class="flash-log-output">
        <header><h2>{{ workspace.eventTitle(workspace.selectedEvent) }}</h2><a :href="'#/history/' + encodeURIComponent(workspace.selectedEvent.id)">View in History</a></header>
        <p>{{ workspace.dateTime(workspace.eventTime(workspace.selectedEvent)) }} · {{ workspace.selectedEvent.status }}</p>
        <v-alert v-if="workspace.selectedEvent.error" dense text type="error">{{ workspace.selectedEvent.error }}</v-alert>
        <copy-log :key="workspace.selectedEvent.id" :text="[workspace.selectedEvent.error, output].filter(Boolean).join('\n')" />
        <pre class="recorded-output">{{ output || 'No retained log output is available for this older operation.' }}</pre>
      </section>
      <v-alert v-else-if="workspace.route.id && !workspace.historyLoading" dense text type="warning">This record is not available in the retained log. No action has been replayed.</v-alert>
    </div>
  </section>
</template>
<script lang="ts">
import { Component, Prop, Vue } from 'vue-property-decorator'
import WorkspaceStore from '../stores/WorkspaceStore'
import CopyLog from '../CopyLog.vue'
@Component({ components: { CopyLog } })
export default class LogView extends Vue {
  get output() {
    return (this.workspace.selectedEvent?.messages || []).map(item => (item.device ? item.device + ': ' : '') + item.message).join('\n')
  }
  @Prop({ required: true }) readonly workspace!: InstanceType<typeof WorkspaceStore>
  mounted() { void this.workspace.loadHistory() }
}
</script>
