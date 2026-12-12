<template>
  <section v-if="workspace.core && (workspace.hasOperation || workspace.route.operationId)" class="device-operation" aria-label="Firmware operation">
    <template v-if="workspace.hasOperation && workspace.operationMatchesRoute">
      <header class="device-operation-heading"><h2 ref="operation" tabindex="-1"><v-icon small :color="workspace.core.operationError ? 'error' : 'primary'">{{ workspace.icons.update }}</v-icon>Firmware operation</h2><span role="status">{{ workspace.core.operationRunning ? 'In progress' : workspace.core.operationRecoveryRequired ? 'Recovery required' : 'Finished' }}</span><v-spacer /><v-btn v-if="!workspace.core.operationOpen" text color="primary" aria-controls="device-operation-output" aria-expanded="false" @click="workspace.core.operationOpen = true">Show details</v-btn><a href="#/logs">Log</a></header>
      <v-progress-linear v-if="workspace.core.operationRunning && !workspace.core.operationOpen" indeterminate color="primary" height="3" />
      <v-alert v-if="!workspace.core.operationOpen && (workspace.core.operationError || workspace.core.operationRecoveryRequired)" dense text type="warning">{{ workspace.core.operationError || 'Recovery is required. Open the operation details before preparing another flash.' }}</v-alert>
      <operation-view v-if="workspace.core.operationOpen" id="device-operation-output" :core="workspace.core" />
    </template>
    <v-alert v-else dense text type="info">{{ workspace.hasOperation ? 'The requested operation is not the current operation.' : 'No operation is in progress.' }} <a :href="workspace.hasOperation ? '#/' + workspace.operationPath : '#/logs'">{{ workspace.hasOperation ? 'Show current operation' : 'Open Log' }}</a> <a v-if="workspace.route.operationId && workspace.route.operationId !== 'current'" :href="'#/logs/' + encodeURIComponent(workspace.route.operationId)">Open recorded log</a></v-alert>
  </section>
</template>
<script lang="ts">
import { Component, Prop, Vue, Watch } from 'vue-property-decorator'
import WorkspaceStore from '../stores/WorkspaceStore'
import OperationView from './workflows/OperationView.vue'
@Component({ components: { OperationView } })
export default class DeviceOperationView extends Vue {
  @Prop({ required: true }) readonly workspace!: InstanceType<typeof WorkspaceStore>
  mounted() {
    if (this.workspace.core && this.workspace.operationMatchesRoute && (this.workspace.core.operationRunning || this.workspace.route.operationId)) this.workspace.core.operationOpen = true
    this.reveal()
  }
  @Watch('workspace.core.operationOpen') reveal() {
    if (this.workspace.core?.operationOpen) this.$nextTick(() => (this.$refs.operation as HTMLElement | undefined)?.focus())
  }
}
</script>
