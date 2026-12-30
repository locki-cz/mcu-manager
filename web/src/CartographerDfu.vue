<template>
  <section class="inspector-section">
    <h3>Cartographer DFU recovery</h3>
    <p>STM32 DFU does not identify the hardware. Select the exact connected probe and its revision. This flashes the combined Katapult and Cartographer firmware.</p>
    <v-select v-model="revision" :items="revisions" label="Cartographer revision" outlined dense />
    <v-select v-model="protocol" :items="['USB', 'CAN']" label="Target connection" outlined dense />
    <v-text-field v-model="version" label="Firmware version (for example 6.3.0)" outlined dense />
    <v-select v-model="flavour" :items="['full', 'lite']" label="Firmware variant" outlined dense />
    <p v-if="protocol === 'CAN'">The CAN firmware bitrate uses the MCU Manager CAN configuration.</p>
    <v-checkbox v-model="confirmed" label="I confirmed this DFU device is the selected Cartographer revision." />
    <v-btn outlined color="warning" :disabled="blocked || engine.busy || !confirmed || !revision || !/^\d+\.\d+\.\d+$/.test(version)" @click="flash">Review and flash Cartographer</v-btn>
  </section>
</template>
<script lang="ts">
import { Component, Prop, Vue, Watch } from 'vue-property-decorator'
import FirmwareController from './services/FirmwareController'
@Component
export default class CartographerDfu extends Vue {
  @Prop({ required: true }) readonly engine!: FirmwareController
  @Prop({ required: true }) readonly device!: FirmwareController['devices'][number]
  @Prop({ default: false }) readonly blocked!: boolean
  revision = ''
  protocol = 'USB'
  version = ''
  flavour = 'full'
  confirmed = false
  revisions = [{ value: 'v3', text: 'V3' }, { value: 'v4.0', text: 'V4 / V4.0' }, { value: 'v4.1', text: 'V4.1' }, { value: 'v4.2', text: 'V4.2' }, { value: 'c36', text: 'C36 toolhead' }]
  @Watch('revision') @Watch('protocol') @Watch('version') @Watch('flavour') @Watch('device.id') resetConfirmation() { this.confirmed = false }
  async flash() {
    await this.engine.runRequest('cartographer_dfu_flash', this.device, { firmware_version: this.version, target_protocol: this.protocol, probe_version: this.revision === 'c36' ? 'c36' : this.revision === 'v3' ? 'v3' : 'v4', hardware_revision: this.revision, flavour: this.flavour })
  }
}
</script>
