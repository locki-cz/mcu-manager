<template>
  <section v-if="core && state" class="device-detail-section conversion-setup" aria-label="Cartographer CAN to USB setup">
    <header class="conversion-header">
      <p class="conversion-eyebrow">Connection change</p>
      <h2>Cartographer · CAN → USB</h2>
      <p class="conversion-subtitle">CAN UUID <code>{{ state.canbus_uuid }}</code> · USB firmware {{ state.firmware_version }} ({{ state.flavour }})</p>
    </header>

    <div v-if="workspace.firmwareActive" class="conversion-notice" role="status">
      <strong>Operation in progress</strong>
      <p>Wait for the operation to finish. Do not disconnect the probe during programming.</p>
    </div>
    <template v-else>
      <div class="conversion-step">
        <span class="conversion-number" aria-hidden="true">1</span>
        <div>
          <h3>Connect the probe by USB</h3>
          <p>After the USB bootloader write completes successfully, switch off power, disconnect CAN and connect the probe to this host by USB.</p>
        </div>
      </div>
      <div class="conversion-step">
        <span class="conversion-number" aria-hidden="true">2</span>
        <div class="conversion-step-body">
          <h3>Select and confirm the probe</h3>
          <p v-if="!candidates.length" role="status">Waiting for a Cartographer V4 USB Katapult. The scan repeats automatically.</p>
          <template v-else>
            <p>Select the USB Katapult belonging to the probe you reconnected.</p>
            <v-select v-model="serial" :items="candidates" label="USB Katapult device" outlined dense hide-details :disabled="workspace.busy || workspace.blocked" />
            <v-checkbox v-model="confirmed" label="I confirm this USB device is the Cartographer probe I reconnected." :disabled="workspace.busy || workspace.blocked" />
            <v-btn outlined color="primary" :disabled="workspace.blocked || workspace.busy || !serial || !confirmed" @click="flash">Review and flash USB firmware</v-btn>
          </template>
        </div>
      </div>
    </template>
    <footer class="conversion-actions">
      <v-btn text :disabled="workspace.busy || workspace.firmwareActive || core.scanning" @click="workspace.scan()">Scan now</v-btn>
      <v-btn text color="error" :disabled="workspace.busy || workspace.firmwareActive || workspace.blocked" @click="core.cancelCartographerConversion('can_to_usb', state.conversion_id)">Cancel conversion</v-btn>
    </footer>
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

<style>
.conversion-setup { padding: 22px; margin-bottom: 24px; border: 1px solid var(--line); border-radius: 8px; background: var(--raised); }
.conversion-header { margin-bottom: 20px; }
.conversion-eyebrow { margin: 0 0 4px; color: var(--muted); font-size: 12px; font-weight: 600; letter-spacing: .04em; text-transform: uppercase; }
.conversion-subtitle { margin: 6px 0 0; color: var(--muted); overflow-wrap: anywhere; }
.conversion-step { display: flex; align-items: flex-start; gap: 14px; padding: 14px 0; border-top: 1px solid var(--line); }
.conversion-number { display: grid; flex: 0 0 28px; height: 28px; place-items: center; border: 1px solid var(--line); border-radius: 50%; font-weight: 600; }
.conversion-step h3 { margin: 2px 0 6px; font-size: 16px; }
.conversion-step p, .conversion-notice p { margin: 0; line-height: 1.5; }
.conversion-step-body { min-width: 0; width: min(100%, 560px); }
.conversion-step-body .v-select { margin-top: 14px; }
.conversion-notice { padding: 16px 0; border-top: 1px solid var(--line); }
.conversion-actions { display: flex; flex-wrap: wrap; gap: 4px 12px; margin-top: 8px; border-top: 1px solid var(--line); padding-top: 12px; }
.conversion-inline-panel { padding: 22px; margin-bottom: 24px; border: 1px solid var(--line); border-radius: 8px; background: var(--raised); }
@media (max-width: 480px) { .conversion-setup { padding: 16px; } .conversion-step { gap: 10px; } }
</style>
