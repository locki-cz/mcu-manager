<template>
  <section v-if="core && state" class="device-detail-section" aria-label="Cartographer CAN to USB setup">
    <h2>Cartographer · CAN → USB</h2>
    <p>USB bootloader installation was started for CAN UUID {{ state.canbus_uuid }}. After it completes, switch off power, disconnect CAN and connect the probe to this host by USB.</p>
    <p v-if="!candidates.length" role="status">Waiting for a Cartographer V4 USB Katapult. The scan repeats automatically.</p>
    <template v-else>
      <v-select v-model="serial" :items="candidates" label="USB Katapult device" outlined dense />
      <v-checkbox v-model="confirmed" label="I confirm this USB device is the Cartographer probe I reconnected." />
      <p>USB firmware {{ state.firmware_version }} ({{ state.flavour }})</p>
      <v-btn outlined color="primary" :disabled="workspace.blocked || workspace.busy || !serial || !confirmed" @click="flash">Review and flash USB firmware</v-btn>
    </template>
    <v-btn text :disabled="workspace.busy || core.scanning" @click="workspace.scan()">Scan now</v-btn>
  </section>
</template>
<script lang="ts">
import { Component, Prop, Vue, Watch } from 'vue-property-decorator'
import WorkspaceStore from './stores/WorkspaceStore'
@Component
export default class CartographerCanUsb extends Vue {
  @Prop({ required: true }) readonly workspace!: WorkspaceStore
  serial = ''
  confirmed = false
  get core() { return this.workspace.core }
  get state() { return this.workspace.pendingCartographerUsb }
  get candidates() { return (this.core?.status?.serial_devices || []).map(item => item.name || '').filter(name => /^usb-katapult_stm32g431xx_[a-z0-9]+-if00$/i.test(name)) }
  @Watch('serial') reset() { this.confirmed = false }
  async flash() {
    if (!this.core || !this.state || !this.candidates.includes(this.serial) || !this.confirmed) return
    await this.core.runRequest('cartographer_usb_to_can', { id: 'cartographer_can_to_usb_pending', name: 'Cartographer CAN → USB' }, { phase: 'flash_usb', conversion_id: this.state.conversion_id, device_serial: '/dev/serial/by-id/' + this.serial, firmware_version: this.state.firmware_version, flavour: this.state.flavour })
  }
}
</script>
