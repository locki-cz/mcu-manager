<template>
  <section v-if="device && core" class="device-page">
    <a href="#/devices">Back to devices</a><h2 class="mt-4">{{ device.id }}</h2><p>{{ core.basicHardwareName(device) }}</p>
    <v-alert dense text :type="confirmed ? 'success' : 'warning'"><v-icon left :color="confirmed ? 'success' : 'warning'">{{ confirmed ? workspace.icons.shield : workspace.icons.warning }}</v-icon>{{ confirmed ? 'Hardware confirmed' : 'Hardware confirmation required' }}<span v-if="confirmed"> · {{ workspace.selectedProfile?.name || device.confirmed_profile }}</span></v-alert>
    <p :class="{ good: core.aldisSupported(device) }"><v-icon small :color="core.aldisSupported(device) ? 'success' : undefined">{{ core.aldisSupported(device) ? workspace.icons.check : workspace.icons.chip }}</v-icon>{{ core.aldisSupportLabel(device) }}</p>
    <section class="device-detail-section">
      <dl class="details"><dt>Processor</dt><dd>{{ device.detected_chip || 'Unknown' }}</dd><dt>Connection</dt><dd>{{ workspace.connectionLabel(device) }}</dd><dt>Installed</dt><dd>{{ device.firmware_version || 'Unknown' }}</dd><dt>Hardware profile</dt><dd>{{ workspace.selectedProfile?.name || 'Not selected' }}</dd></dl>
      <p v-if="core.aldisDevice(device)?.message">{{ core.aldisDevice(device)?.message }}</p>
      <v-btn v-if="workspace.isUpdate(device)" outlined color="primary" :disabled="workspace.blocked || workspace.busy" @click="workspace.updateDevice(device)">Review update</v-btn>
      <v-btn text @click="workspace.deviceHistory(device.id)">Device history</v-btn>
    </section>
    <section class="device-detail-section" data-device-section="firmware" tabindex="-1"><h3>Firmware</h3>
      <cartographer-controls v-if="core.isCartographer(device)" :engine="core" :device="device" />
      <template v-else><h3>Saved firmware images</h3><v-select :value="core.selectedArtifactRef(device)" :items="core.artifactHistoryOptions(device)" item-text="text" item-value="value" label="Firmware image" outlined dense @change="core.setSelectedArtifactRef(device, $event)" /><p v-if="!device.artifact_history?.length">No retained image is available for this device.</p><v-btn outlined color="primary" :disabled="workspace.blocked || workspace.busy || !device.confirmed_by_user || !core.selectedArtifactRef(device)" @click="core.flashSelectedArtifact(device)">Review rollback</v-btn></template>
    </section>
    <section class="device-detail-section" data-device-section="hardware" tabindex="-1"><header class="device-section-heading"><h3>Hardware profile</h3><v-btn v-if="confirmed && workspace.route.tab !== 'hardware'" small text color="primary" @click="workspace.openSettings(device)">Edit hardware</v-btn></header>
      <device-hardware-view v-if="!confirmed || workspace.route.tab === 'hardware'" :workspace="workspace" />
      <template v-else><v-checkbox :input-value="true" label="Hardware confirmed" readonly hide-details color="success" class="confirmed-hardware" /><template v-for="section in core.isCartographer(device) ? [] : workspace.settingsSections"><h4 :key="section">{{ section === 'klipper' ? 'Klipper / Kalico' : 'Katapult' }}</h4><dl :key="section + '-settings'" class="details"><template v-for="row in core.profileSettingsRows(workspace.selectedProfile?.settings?.[section])"><dt :key="row.label">{{ row.label }}</dt><dd :key="row.label + '-value'">{{ row.value }}</dd></template></dl></template><p v-if="core.isCartographer(device)">Revision: {{ device.vendor_firmware?.hardware?.confirmed_revision }}</p></template>
    </section>
    <section class="device-detail-section" data-device-section="connection" tabindex="-1"><h3>Connection</h3><device-connection-view :workspace="workspace" inline /></section>
    <section class="device-detail-section" data-device-section="advanced" tabindex="-1"><h3>Firmware actions</h3><div class="device-inline-actions"><v-btn outlined small :disabled="workspace.blocked || workspace.busy || !device.actions?.can_verify" @click="core.runDeviceAction('verify', device)">Verify connection</v-btn><v-btn outlined small :disabled="workspace.blocked || workspace.busy || !device.actions?.can_build" @click="core.runDeviceAction('build', device)">Build</v-btn><v-btn outlined small color="warning" :disabled="workspace.blocked || workspace.busy || !core.canFlashDevice(device)" @click="core.flashDevice(device)">Review flash</v-btn><v-btn v-if="core.aldisCanDowngrade(device)" outlined small color="warning" :disabled="workspace.blocked || workspace.busy" @click="core.downgradeWithAldis(device)">Review downgrade</v-btn></div></section>
    <section class="device-detail-section" data-device-section="logs" tabindex="-1"><h3>Device log</h3><v-btn v-if="workspace.route.tab !== 'logs'" small text color="primary" @click="workspace.openLog(device)">Load device log</v-btn><device-logs-view v-else :workspace="workspace" /></section>
  </section>
  <section v-else><v-alert dense text type="warning">This device is not in the current inventory. No other device has been selected in its place.</v-alert><a href="#/devices">Back to devices</a></section>
</template>
<script lang="ts">
import { Component, Prop, Vue, Watch } from 'vue-property-decorator'
import WorkspaceStore from '../stores/WorkspaceStore'
import CartographerControls from '../CartographerControls.vue'
import DeviceHardwareView from './DeviceHardwareView.vue'
import DeviceConnectionView from './DeviceConnectionView.vue'
import DeviceLogsView from './DeviceLogsView.vue'
@Component({ components: { CartographerControls, DeviceHardwareView, DeviceConnectionView, DeviceLogsView } })
export default class DeviceDetailView extends Vue {
  @Prop({ required: true }) readonly workspace!: WorkspaceStore
  get device() { return this.workspace.selectedDevice }
  get core() { return this.workspace.core }
  get confirmed() { return !!this.device && !!this.core?.hardwareConfirmed(this.device) }
  mounted() { this.revealSection() }
  @Watch('workspace.route.tab') revealSection() { this.$nextTick(() => { const section = this.workspace.route.tab; if (section && section !== 'overview') (this.$el.querySelector(`[data-device-section="${section}"]`) as HTMLElement | null)?.focus() }) }
}
</script>
