<template>
<div v-if="workspace.core" class="inventory">
            <div class="device-table" role="table" aria-label="MCU devices">
              <div class="device-table-head" role="row"><span>Device</span><span>Connection</span><span>Installed → Target</span><span /></div>
              <div v-for="device in workspace.devices.filter(item => item.workflow?.type !== 'cartographer_usb_to_can')" :key="device.id" class="device-row" :class="{ selected: device.id === workspace.selectedDevice?.id }" role="row" tabindex="0" @click="workspace.selectDevice(device.id)" @keydown.enter="workspace.selectDevice(device.id)">
                <div class="device-identity"><img class="mcu-icon" :src="'./mcu-icon.png'" alt=""><div><strong>{{ device.id }} <v-icon v-if="workspace.core.hardwareConfirmed(device)" small color="success" title="Hardware confirmed">{{ workspace.icons.shield }}</v-icon></strong><span>{{ workspace.core.basicHardwareName(device) }}</span><small :class="{ good: workspace.core.aldisSupported(device) }">{{ workspace.core.aldisSupportLabel(device) }}</small></div></div>
                <div class="device-connection">{{ workspace.connectionLabel(device) }}</div>
                <div class="device-version">{{ workspace.core.basicVersionText(device) }}</div>
                <div class="device-action" @click.stop>
                  <v-btn v-if="workspace.core.isCartographer(device) && !device.vendor_firmware?.hardware?.confirmed_revision" small text color="warning" @click="workspace.openSettings(device)">Review hardware</v-btn>
                  <v-btn v-else-if="device.vendor_firmware?.update_version" small outlined color="primary" @click="workspace.selectDevice(device.id)">Update available</v-btn>
                  <v-btn v-else-if="workspace.core.aldisCanDowngrade(device)" small outlined color="warning" :disabled="workspace.blocked || workspace.busy" @click="workspace.core.downgradeWithAldis(device)">Downgrade</v-btn>
                  <span v-else-if="workspace.core.aldisDevice(device)?.state === 'current' && !workspace.core.canUpdateLegacy(device)" class="current-status"><v-icon small color="success">{{ workspace.icons.check }}</v-icon>Up to date</span>
                  <v-btn v-else-if="workspace.isUpdate(device)" small outlined color="primary" :disabled="workspace.blocked || workspace.busy" @click="workspace.updateDevice(device)"><v-icon small left>{{ workspace.icons.update }}</v-icon>Update</v-btn>
                  <v-btn v-else-if="workspace.core.isDfuDevice(device)" small outlined color="primary" :disabled="workspace.busy" @click="workspace.core.openSetup(device.id)">Set up</v-btn>
                  <v-btn v-else-if="device.transport !== 'linux' && !device.confirmed_by_user" small text color="warning" @click="workspace.openSettings(device)">Review hardware</v-btn>
                  <span v-else class="muted">{{ device.firmware_version ? 'View details' : 'Not connected' }}</span>
                </div>
              </div>
              <div v-if="!workspace.devices.length" class="empty-state"><v-icon size="36">{{ workspace.icons.chip }}</v-icon><h2>{{ workspace.core && workspace.core.loading ? 'Loading devices' : 'No devices available' }}</h2><p>{{ workspace.state.connected ? 'No MCU inventory has been returned.' : 'Waiting for Moonraker.' }}</p></div>
            </div>
            <footer class="inventory-actions" role="group" aria-label="Device actions">
              <v-btn outlined color="primary" :aria-busy="workspace.core.scanning ? 'true' : 'false'" :disabled="workspace.busy || workspace.blocked || workspace.core.scanning" @click="workspace.scan"><v-icon left small :class="{ 'scan-spin': workspace.core.scanning }">{{ workspace.icons.scan }}</v-icon>Scan</v-btn>
              <v-btn outlined color="primary" :aria-expanded="workspace.view === 'add-device' ? 'true' : 'false'" aria-controls="device-setup" :disabled="workspace.busy || (workspace.blocked && !workspace.connection.demo)" @click="workspace.toggleSetup"><v-icon left small>{{ workspace.view === 'add-device' ? workspace.icons.close : workspace.icons.add }}</v-icon>{{ workspace.view === 'add-device' ? 'Close setup' : 'Add device' }}</v-btn>
              <v-btn outlined :color="workspace.core.bulkHasDowngrade ? 'warning' : 'primary'" :loading="workspace.core.bulkPreparation === 'checking'" :disabled="workspace.blocked || workspace.busy || !workspace.core.bulkUpdateCandidates.length" @click="workspace.core.openBulkReview()"><v-icon left small>{{ workspace.core.bulkHasDowngrade ? workspace.icons.rollback : workspace.icons.update }}</v-icon>{{ workspace.core.bulkActionLabel }}</v-btn>
            </footer>
            <discovery-progress v-if="workspace.view !== 'add-device' || workspace.core.wizardStage !== 2" :active="workspace.core.scanning || (workspace.core.loading && !workspace.core.loaded)" />
            <div v-if="workspace.core.bulkPreparation" role="status" aria-live="polite" class="mt-3">
              {{ workspace.core.bulkPreparation === 'checking' ? 'Checking devices and preparing the update…' : 'Verifying the plan and starting the update…' }}
              <v-progress-linear indeterminate color="primary" height="3" class="mt-2" />
            </div>
            <p v-else-if="workspace.bulkBlockedReason" role="status">{{ workspace.bulkBlockedReason }}</p>
            <section v-if="!workspace.cartographerConversionOperation && workspace.core.dismissedOperationId !== workspace.core.activeOperationId && (workspace.core.operationRunning || (workspace.core.operationKind === 'bulk' && workspace.core.operationJobId))" ref="progress" class="device-operation" aria-label="Firmware progress">
              <header class="device-operation-heading"><h2>Firmware update progress</h2></header>
              <operation-view :core="workspace.core" inline @close="workspace.core.dismissedOperationId = workspace.core.activeOperationId" />
            </section>
            <section v-if="workspace.view === 'add-device'" id="device-setup" ref="setup" class="inline-setup" aria-label="Add device setup" tabindex="-1"><h2>Add device</h2><setup-view :core="workspace.core" @continue-can="workspace.continueCanSetup()" /></section>
          </div>
</template>
<script lang="ts">
import { Component, Prop, Vue, Watch } from 'vue-property-decorator'
import WorkspaceStore from '../stores/WorkspaceStore'
import SetupView from './workflows/SetupView.vue'
import DiscoveryProgress from '../DiscoveryProgress.vue'
import OperationView from './workflows/OperationView.vue'
@Component({ components: { SetupView, DiscoveryProgress, OperationView } })
export default class DevicesView extends Vue {
  @Prop({ required: true }) readonly workspace!: InstanceType<typeof WorkspaceStore>
  mounted() { this.revealSetup(); this.revealProgress() }
  @Watch('workspace.core.operationRunning') revealProgress() {
    if (this.workspace.core?.operationRunning) this.$nextTick(() => (this.$refs.progress as HTMLElement | undefined)?.scrollIntoView({ block: 'nearest' }))
  }
  @Watch('workspace.view') revealSetup() {
    if (this.workspace.view === 'add-device') this.$nextTick(() => (this.$refs.setup as HTMLElement | undefined)?.focus())
  }
}
</script>
