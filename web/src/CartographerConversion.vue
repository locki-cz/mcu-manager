<template>
  <section v-if="device && core" class="device-detail-section conversion-setup" aria-label="Cartographer USB to CAN setup">
    <header class="conversion-header">
      <p class="conversion-eyebrow">Connection change</p>
      <h2>Cartographer · USB → CAN</h2>
      <p class="conversion-subtitle">CAN interface <code>{{ device.can_interface || 'can0' }}</code></p>
    </header>
    <div v-if="workspace.firmwareActive" class="conversion-notice" role="status">
      <strong>Operation in progress</strong>
      <p>Wait for the operation to finish. Do not disconnect the probe during programming.</p>
    </div>
    <template v-else>
      <template v-if="device.workflow?.usb_recovery_pending">
        <v-alert type="warning" text dense>The CAN bootloader write was not confirmed. The probe may still be in USB Katapult, or the CAN bootloader may already be installed. Keep the probe on its original USB port when retrying. If the saved USB Katapult is missing, inspect the probe and follow the <a href="https://docs.cartographer3d.com/cartographer-probe/firmware/switching-protocols/" target="_blank" rel="noopener noreferrer">Cartographer recovery guide</a> before proceeding.</v-alert>
        <template v-if="device.workflow.usb_recovery_available">
          <v-checkbox v-model="confirmedRecovery" label="I confirm the probe is still connected to its original USB port." :disabled="workspace.busy || workspace.blocked" />
          <v-btn outlined color="primary" :disabled="!confirmedRecovery || workspace.blocked || workspace.busy" @click="core.resumeCartographerUsbDeployer(device)">Review and retry USB deployer</v-btn>
        </template>
      </template>
      <div v-if="!device.workflow?.usb_recovery_pending || device.canbus_uuid" class="conversion-step">
        <span class="conversion-number" aria-hidden="true">1</span>
        <div>
          <h3>Connect the probe to CAN</h3>
          <p>Switch off power, disconnect USB and connect the probe to the CAN bus. Restore power after wiring is complete.</p>
        </div>
      </div>
      <div v-if="!device.workflow?.usb_recovery_pending || device.canbus_uuid" class="conversion-step">
        <span class="conversion-number" aria-hidden="true">2</span>
        <div class="conversion-step-body">
          <h3>Select and confirm the probe</h3>
          <p v-if="!device.canbus_uuid && !device.workflow?.usb_recovery_pending" role="status">Waiting for a new Katapult device on {{ device.can_interface || 'can0' }}. The scan repeats automatically. If several new Katapult devices are present, disconnect the others and scan again.</p>
          <template v-if="device.canbus_uuid">
            <p role="status">CAN Katapult detected on {{ device.can_interface || 'can0' }}: <strong>{{ device.canbus_uuid }}</strong></p>
            <v-select :value="selectedKey" :items="core.cartographerVersionOptions(device)" item-text="label" item-value="value" label="CAN firmware" outlined dense :disabled="workspace.busy || workspace.blocked" @change="core.setCartographerFirmwareKey(device, $event)" />
            <v-checkbox v-model="confirmed" label="I confirm this UUID is the Cartographer probe I reconnected." :disabled="workspace.busy || workspace.blocked" />
            <v-btn outlined color="primary" :disabled="!confirmed || workspace.blocked || workspace.busy || !device.actions?.cartographer_usb_to_can_flash_ready || !core.selectedCartographerVersion(device)" @click="core.flashCartographerUsbToCanFirmware(device)">Review and flash CAN firmware</v-btn>
            <p v-if="device.vendor_firmware?.status !== 'ok'">{{ device.vendor_firmware?.message || 'CAN firmware is unavailable.' }}</p>
          </template>
        </div>
      </div>
    </template>
    <footer class="conversion-actions">
      <v-btn text :disabled="workspace.busy || workspace.firmwareActive || core.scanning" @click="workspace.scan()">Scan now</v-btn>
      <v-btn v-if="device.workflow?.conversion_id" text color="error" :disabled="workspace.busy || workspace.firmwareActive || workspace.blocked" @click="core.cancelCartographerConversion('usb_to_can', device.workflow.conversion_id)">Cancel conversion</v-btn>
    </footer>
  </section>
</template>
<script lang="ts">
import { Component, Prop, Vue, Watch } from 'vue-property-decorator'
import WorkspaceStore from './stores/WorkspaceStore'
@Component
export default class CartographerConversion extends Vue {
  @Prop({ required: true }) readonly workspace!: WorkspaceStore
  confirmed = false
  confirmedRecovery = false
  get device() { return this.workspace.pendingCartographer }
  get core() { return this.workspace.core }
  get selectedKey(): string {
    if (!this.core || !this.device) return ''
    const selected = this.core.selectedCartographerFirmware(this.device)
    return selected.version ? this.core.cartographerFirmwareKey(selected.version, selected.flavour) : ''
  }
  @Watch('device.canbus_uuid') resetConfirmation() { this.confirmed = false }
}
</script>
