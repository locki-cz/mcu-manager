<template>
<section v-if="workspace.selectedDevice">
  <header class="device-section-heading"><span role="status" :class="workspace.selectedDevice.config_source ? 'good' : 'warning-text'">{{ workspace.selectedDevice.config_source ? 'In printer.cfg' : 'Not in printer.cfg' }}</span><v-tooltip bottom><template #activator="{ on, attrs }"><v-btn icon color="primary" aria-label="Copy connection" v-bind="attrs" v-on="on" @click="workspace.copyConnection"><v-icon>{{ workspace.icons.copy }}</v-icon></v-btn></template><span>Copy connection</span></v-tooltip></header>
  <pre class="connection-snippet">{{ workspace.selectedDevice.printer_cfg_snippet || workspace.connectionSnippet(workspace.selectedDevice) }}</pre>
</section>
</template>
<script lang="ts">
import { Component, Prop, Vue } from 'vue-property-decorator'
import WorkspaceStore from '../stores/WorkspaceStore'
@Component
export default class DeviceConnectionView extends Vue {
  @Prop({ required: true }) readonly workspace!: InstanceType<typeof WorkspaceStore>
}
</script>
