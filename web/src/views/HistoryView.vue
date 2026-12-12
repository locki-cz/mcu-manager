<template>
  <section class="history-view">
    <div class="history-toolbar">
      <v-select v-model="workspace.historyDevice" :items="workspace.deviceFilters" label="Device" outlined dense hide-details />
      <v-select v-model="workspace.historyOperation" :items="operations" label="Operation" outlined dense hide-details />
      <v-select v-model="workspace.historyRange" :items="periods" label="Period" outlined dense hide-details />
      <v-select v-model="workspace.historyResult" :items="results" label="Result" outlined dense hide-details />
      <v-text-field v-model="workspace.historySearch" label="Search history" :prepend-inner-icon="workspace.icons.search" outlined dense hide-details clearable />
    </div>
    <v-alert v-if="workspace.historyError" dense text type="warning">{{ workspace.historyError }}</v-alert>
    <div class="split-view">
      <div class="timeline">
        <div v-if="!workspace.filteredEvents.length" class="empty-state"><v-icon size="36">{{ workspace.icons.history }}</v-icon><h2>{{ workspace.historyLoading ? 'Loading history' : 'No recorded events' }}</h2><p>{{ workspace.historyScope }}</p></div>
        <template v-for="(event, index) in workspace.filteredEvents">
          <h3 v-if="index === 0 || workspace.day(workspace.eventTime(event)) !== workspace.day(workspace.eventTime(workspace.filteredEvents[index - 1]))" :key="event.id + '-day'" class="timeline-day">{{ workspace.logDay(workspace.eventTime(event)) }}</h3>
          <article :key="event.id" class="timeline-event" :class="{ selected: workspace.selectedEvent?.id === event.id }">
            <time>{{ workspace.time(workspace.eventTime(event)) }}</time>
            <span class="timeline-node"><v-icon size="22" :color="workspace.resultOk(event.status) ? 'success' : 'warning'">{{ workspace.resultOk(event.status) ? workspace.icons.check : workspace.icons.warning }}</v-icon></span>
            <div class="event-body">
              <button class="event-summary" :aria-expanded="event.action === 'update_all' ? (workspace.logExpanded(event) ? 'true' : 'false') : undefined" @click="workspace.selectLogEvent(event)">
                <v-icon size="24">{{ event.action === 'switch_firmware_ref' ? workspace.icons.branch : workspace.icons.chip }}</v-icon>
                <div class="event-content"><strong>{{ workspace.timelineTitle(event) }}</strong><span>{{ event.action === 'update_all' ? 'Update All · ' : '' }}{{ event.source === 'aldis' ? 'Aldis' : 'MCU Manager' }}<template v-if="event.status !== 'ok'"> · {{ event.status }}</template></span><small v-if="event.before_version || event.target_ref">{{ workspace.transition(event.before_version, event.target_ref) }}</small><small v-if="event.error" class="warning-text">{{ event.error }}</small></div>
                <v-icon small>{{ event.action === 'update_all' && workspace.logExpanded(event) ? workspace.icons.down : workspace.icons.chevron }}</v-icon>
              </button>
              <div v-if="event.devices?.length && workspace.logExpanded(event)" class="event-devices">
                <button v-for="device in event.devices" :key="device.name" class="event-device-row" :class="{ selected: workspace.selectedEvent?.id === event.id && workspace.selectedLogDevice?.name === device.name }" @click="workspace.selectLogDevice(event, device.name)">
                  <v-icon small :color="workspace.resultOk(device.status) ? 'success' : 'warning'">{{ workspace.resultOk(device.status) ? workspace.icons.check : workspace.icons.warning }}</v-icon><img class="mcu-icon" :src="'./mcu-icon.png'" alt=""><strong>{{ device.name }}</strong><span class="event-device-version">{{ workspace.transition(device.before_version, device.target_version) }}</span>
                </button>
              </div>
            </div>
          </article>
        </template>
        <p v-if="workspace.filteredEvents.length" class="history-scope muted">{{ workspace.historyScope }}</p>
      </div>
      <aside v-if="workspace.selectedEvent" class="inspector history-inspector">
        <h2 class="log-record-title"><img class="mcu-icon" :src="'./mcu-icon.png'" alt="">{{ workspace.selectedLogDevice?.name || workspace.eventTitle(workspace.selectedEvent) }}</h2>
        <p>{{ workspace.dateTime(workspace.eventTime(workspace.selectedEvent)) }}</p>
        <dl class="details">
          <dt>Operation</dt><dd>{{ workspace.eventTitle(workspace.selectedEvent) }}</dd>
          <dt>Source</dt><dd>{{ workspace.selectedEvent.source === 'aldis' ? 'Aldis' : 'MCU Manager' }}</dd>
          <dt>Result</dt><dd :class="workspace.resultOk(workspace.selectedLogDevice?.status || workspace.selectedEvent.status) ? 'good' : 'warning-text'">{{ workspace.selectedLogDevice?.status || workspace.selectedEvent.status }}</dd>
          <dt>Before</dt><dd>{{ workspace.selectedLogDevice?.before_version || workspace.selectedEvent.before_version || 'Not recorded' }}</dd>
          <dt>Target / ref</dt><dd>{{ workspace.selectedLogDevice?.target_version || workspace.selectedEvent.target_ref || 'Not recorded' }}</dd>
          <dt>Completed</dt><dd>{{ workspace.selectedEvent.completed_at ? workspace.dateTime(workspace.selectedEvent.completed_at) : 'Time not recorded' }}</dd>
          <dt v-if="workspace.selectedEvent.host?.before_commit">Previous commit</dt><dd v-if="workspace.selectedEvent.host?.before_commit">{{ workspace.selectedEvent.host.before_commit }}</dd>
          <dt v-if="workspace.selectedEvent.installed_version">Installed</dt><dd v-if="workspace.selectedEvent.installed_version">{{ workspace.selectedEvent.installed_version }}</dd>
          <dt v-if="workspace.selectedEvent.profile_id">Profile</dt><dd v-if="workspace.selectedEvent.profile_id">{{ workspace.selectedEvent.profile_id }}</dd>
        </dl>
        <p v-if="workspace.selectedLogDevice?.message">{{ workspace.selectedLogDevice.message }}</p>
        <v-btn v-if="workspace.logDeviceId" outlined color="primary" class="mt-5" @click="workspace.openVersions(workspace.logDeviceId)"><v-icon small left>{{ workspace.icons.rollback }}</v-icon>Review available versions</v-btn>
        <v-btn v-if="workspace.hostRollbackRef" outlined color="primary" class="mt-5" :disabled="workspace.hostBlocked || workspace.busy" @click="workspace.reviewHostRollback"><v-icon small left>{{ workspace.icons.rollback }}</v-icon>Review host rollback</v-btn>
        <p v-else-if="workspace.selectedEvent.action === 'switch_firmware_ref'" class="muted">The exact previous host channel and commit were not recorded. Select an older revision in Klipper.</p>
        <section class="inspector-section"><v-alert v-if="workspace.selectedEvent.error" dense text type="error">{{ workspace.selectedEvent.error }}</v-alert><v-btn v-if="workspace.flashLogEvents.some(event => event.id === workspace.selectedEvent?.id)" text color="primary" @click="workspace.recordedLog(workspace.selectedEvent)"><v-icon small left>{{ workspace.icons.log }}</v-icon>View log</v-btn></section>
        <p class="log-operation-state"><span class="status-dot" />{{ workspace.busy ? 'Operation in progress' : 'No operation running' }}</p>
      </aside>
      <v-alert v-else-if="workspace.route.id && !workspace.historyLoading" dense text type="warning">This record is not available in the retained log. No action has been replayed.</v-alert>
    </div>
  </section>
</template>
<script lang="ts">
import { Component, Prop, Vue } from 'vue-property-decorator'
import WorkspaceStore from '../stores/WorkspaceStore'
@Component
export default class HistoryView extends Vue {
  @Prop({ required: true }) readonly workspace!: InstanceType<typeof WorkspaceStore>
  operations = [{ text: 'All operations', value: '' }, { text: 'Firmware updates', value: 'firmware' }, { text: 'Firmware builds', value: 'build' }, { text: 'Host source', value: 'switch_firmware_ref' }, { text: 'Connection checks', value: 'verify' }]
  periods = [{ text: 'All time', value: 'all' }, { text: 'Last 30 days', value: '30' }, { text: 'Last 7 days', value: '7' }]
  results = [{ text: 'All results', value: '' }, { text: 'Successful', value: 'ok' }, { text: 'Failed / interrupted', value: 'failed' }]
  mounted() { void this.workspace.loadHistory() }
}
</script>
