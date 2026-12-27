<template>
  <section v-if="device && core" class="device-detail-section" aria-label="Cartographer USB to CAN setup">
    <h2>Cartographer · USB → CAN</h2>
    <p>1. CAN bootloader installed over USB.</p>
    <p>2. Switch off power, disconnect USB and connect the probe to the CAN bus. Restore power after wiring is complete.</p>
    <p v-if="!device.canbus_uuid" role="status">Waiting for a new Katapult device on {{ device.can_interface || 'can0' }}. The scan repeats automatically. If several new Katapult devices are present, disconnect the others and scan again.</p>
    <template v-else>
      <p role="status">3. CAN Katapult detected on {{ device.can_interface || 'can0' }}: <strong>{{ device.canbus_uuid }}</strong></p>
      <v-select :value="selectedKey" :items="core.cartographerVersionOptions(device)" item-text="label" item-value="value" label="CAN firmware" outlined dense :disabled="workspace.busy" @change="core.setCartographerFirmwareKey(device, $event)" />
      <v-checkbox v-model="confirmed" label="I confirm this UUID is the Cartographer probe I reconnected." :disabled="workspace.busy" />
      <v-btn outlined color="primary" :disabled="!confirmed || workspace.blocked || workspace.busy || !device.actions?.cartographer_usb_to_can_flash_ready || !core.selectedCartographerVersion(device)" @click="core.flashCartographerUsbToCanFirmware(device)">Review and flash CAN firmware</v-btn>
      <p v-if="device.vendor_firmware?.status !== 'ok'">{{ device.vendor_firmware?.message || 'CAN firmware is unavailable.' }}</p>
    </template>
    <v-btn text :disabled="workspace.busy || core.scanning" @click="workspace.scan()">Scan now</v-btn>
  </section>
</template>
<script lang="ts">
import { Component, Prop, Vue, Watch } from 'vue-property-decorator'
import WorkspaceStore from './stores/WorkspaceStore'
@Component
export default class CartographerConversion extends Vue {
  @Prop({ required: true }) readonly workspace!: WorkspaceStore
  confirmed = false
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
