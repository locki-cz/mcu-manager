<template>
  <section v-if="device && core" class="device-page">
    <a href="#/devices">Back to devices</a>
    <h1 class="device-heading">{{ core.basicHardwareName(device) }}</h1>
    <dl class="details device-summary"><dt>Processor</dt><dd>{{ device.detected_chip || 'Unknown' }}</dd><dt>Connection</dt><dd>{{ workspace.connectionLabel(device) }}</dd><dt>Installed</dt><dd>{{ device.firmware_version || 'Unknown' }}</dd></dl>
    <section class="device-detail-section" data-device-section="firmware" tabindex="-1"><h3>Firmware</h3>
      <p class="device-updater-status" :class="{ good: core.aldisSupported(device) }"><v-icon small :color="core.aldisSupported(device) ? 'success' : undefined">{{ core.aldisSupported(device) ? workspace.icons.check : workspace.icons.chip }}</v-icon>{{ core.aldisSupportLabel(device) }}</p>
      <p v-if="!core.isCartographer(device) && updaterMessage">{{ updaterMessage }}</p>
      <v-btn v-if="workspace.isUpdate(device)" outlined color="primary" :disabled="workspace.blocked || workspace.busy" @click="workspace.updateDevice(device)">Review update</v-btn>
      <template v-if="device.transport === 'can' && ['katapult', 'canboot'].includes((device.runtime_app || '').toLowerCase()) && device.confirmed_by_user">
        <p>Katapult is running. Build Klipper / Kalico for the confirmed board, then review and flash it to this CAN UUID.</p>
        <v-btn outlined color="primary" :disabled="workspace.blocked || workspace.busy || !device.actions?.can_build" @click="core.runDeviceAction('build', device)">Build Klipper / Kalico</v-btn>
        <v-btn outlined color="warning" :disabled="workspace.blocked || workspace.busy || !device.actions?.can_flash || !device.firmware_state?.artifact_ready" @click="core.runDeviceAction('flash', device)">Review and flash Klipper / Kalico</v-btn>
      </template>
      <v-btn text @click="workspace.deviceHistory(device.id)">Device history</v-btn>
      <cartographer-dfu v-if="device.transport === 'dfu' && device.usb_device?.vid_pid === '0483:df11'" :engine="core" :device="device" :blocked="workspace.blocked" />
      <cartographer-controls v-if="core.isCartographer(device)" :engine="core" :device="device" />
      <template v-else-if="device.transport !== 'linux'"><h3>Saved firmware images</h3><v-select :value="core.selectedArtifactRef(device)" :items="core.artifactHistoryOptions(device)" item-text="text" item-value="value" label="Firmware image" outlined dense @change="core.setSelectedArtifactRef(device, $event)" /><p v-if="!device.artifact_history?.length">No retained image is available for this device.</p><v-btn outlined color="primary" :disabled="workspace.blocked || workspace.busy || !device.confirmed_by_user || !core.selectedArtifactRef(device)" @click="core.flashSelectedArtifact(device)">Review rollback</v-btn></template>
      <v-btn v-if="core.aldisCanDowngrade(device)" text color="warning" :disabled="workspace.blocked || workspace.busy" @click="core.downgradeWithAldis(device)">Review downgrade</v-btn>
    </section>
    <section v-if="device.transport !== 'linux'" class="device-detail-section" data-device-section="hardware" tabindex="-1"><header class="device-section-heading"><h3>Hardware profile <span class="hardware-confirmation" :class="confirmed ? 'good' : 'warning-text'" role="status">{{ confirmed ? 'confirmed' : 'needs confirmation' }}</span></h3><v-btn v-if="confirmed && workspace.route.tab !== 'hardware'" small text color="primary" @click="workspace.openSettings(device)">Edit hardware</v-btn></header>
      <device-hardware-view v-if="!confirmed || workspace.route.tab === 'hardware'" :workspace="workspace" />
      <template v-else><template v-for="section in core.isCartographer(device) ? [] : workspace.settingsSections"><h4 :key="section">{{ section === 'klipper' ? 'Klipper / Kalico' : 'Katapult' }}</h4><dl :key="section + '-settings'" class="details"><template v-for="row in core.profileSettingsRows(workspace.selectedProfile?.settings?.[section])"><dt :key="row.label">{{ row.label }}</dt><dd :key="row.label + '-value'">{{ row.value }}</dd></template></dl></template><p v-if="core.isCartographer(device)">Revision: {{ device.vendor_firmware?.hardware?.confirmed_revision }}</p></template>
    </section>
    <section class="device-detail-section" data-device-section="connection" tabindex="-1"><h3>Connection</h3><device-connection-view :workspace="workspace" /></section>
    <section class="device-detail-section" data-device-section="logs" tabindex="-1"><header class="device-section-heading"><h3>Log</h3><v-btn small text color="primary" aria-controls="device-log-output" :aria-expanded="logVisible ? 'true' : 'false'" @click="toggleLog">{{ logVisible ? 'Hide' : 'Show' }}</v-btn></header><div id="device-log-output" v-show="logVisible"><device-logs-view v-if="logVisible" :workspace="workspace" /></div></section>
  </section>
  <section v-else><v-alert dense text type="warning">This device is not in the current inventory. No other device has been selected in its place.</v-alert><a href="#/devices">Back to devices</a></section>
</template>
<script lang="ts">
import { Component, Prop, Vue, Watch } from 'vue-property-decorator'
import WorkspaceStore from '../stores/WorkspaceStore'
import CartographerControls from '../CartographerControls.vue'
import CartographerDfu from '../CartographerDfu.vue'
import DeviceHardwareView from './DeviceHardwareView.vue'
import DeviceConnectionView from './DeviceConnectionView.vue'
import DeviceLogsView from './DeviceLogsView.vue'
@Component({ components: { CartographerControls, CartographerDfu, DeviceHardwareView, DeviceConnectionView, DeviceLogsView } })
export default class DeviceDetailView extends Vue {
  @Prop({ required: true }) readonly workspace!: WorkspaceStore
  get device() { return this.workspace.selectedDevice }
  get core() { return this.workspace.core }
  get confirmed() { return !!this.device && !!this.core?.hardwareConfirmed(this.device) }
  logVisible = false
  get updaterMessage() { const message = this.device && this.core?.aldisDevice(this.device)?.message; return message?.trim().toLowerCase() === `running ${this.device?.firmware_version}`.toLowerCase() ? '' : message }
  async toggleLog() {
    if (this.logVisible) { this.logVisible = false; if (this.workspace.route.tab === 'logs') this.workspace.deviceTab('overview'); return }
    this.logVisible = true
    if (this.device) await this.workspace.loadDeviceLog(this.device)
  }
  mounted() { this.revealSection() }
  @Watch('workspace.route.path') revealSection() { this.logVisible = this.workspace.route.tab === 'logs'; this.$nextTick(() => { const section = this.workspace.route.tab; if (section && section !== 'overview') (this.$el.querySelector(`[data-device-section="${section}"]`) as HTMLElement | null)?.focus() }) }
}
</script>
