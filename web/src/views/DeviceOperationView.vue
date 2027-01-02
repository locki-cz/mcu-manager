<template>
  <section v-if="workspace.core && (workspace.hasOperation || workspace.route.operationId)" class="device-operation" aria-label="Firmware operation">
    <template v-if="workspace.hasOperation && (workspace.operationMatchesRoute || workspace.firmwareActive)">
      <header class="device-operation-heading"><h2 ref="operation" tabindex="-1">Firmware update progress</h2><v-spacer /><v-btn v-if="!workspace.core.operationOpen" text color="primary" aria-controls="device-operation-output" aria-expanded="false" @click="workspace.core.operationOpen = true">Show details</v-btn></header>
      <v-progress-linear v-if="workspace.core.operationRunning && !workspace.core.operationOpen" indeterminate color="primary" height="3" />
      <v-alert v-if="!workspace.core.operationOpen && (workspace.core.operationError || workspace.core.operationRecoveryRequired)" dense text type="warning">{{ workspace.core.operationError || 'Recovery is required. Open the operation details before preparing another flash.' }}</v-alert>
      <operation-view v-if="workspace.core.operationOpen" id="device-operation-output" :core="workspace.core" @close="workspace.core.dismissedOperationId = workspace.core.activeOperationId; workspace.core.operationOpen = false; workspace.navigate('devices')" />
    </template>
    <a v-else :href="workspace.route.operationId && workspace.route.operationId !== 'current' ? '#/logs/' + encodeURIComponent(workspace.route.operationId) : '#/logs'">Open recorded log</a>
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
    if (this.workspace.core && (this.workspace.operationMatchesRoute || this.workspace.firmwareActive) && (this.workspace.core.operationRunning || this.workspace.route.operationId)) this.workspace.core.operationOpen = true
    this.reveal()
  }
  @Watch('workspace.firmwareActive') showActiveOperation(active: boolean) {
    if (active && this.workspace.core && !this.workspace.operationMatchesRoute) this.workspace.core.operationOpen = true
  }
  @Watch('workspace.core.operationOpen') reveal() {
    if (this.workspace.core?.operationOpen) this.$nextTick(() => (this.$refs.operation as HTMLElement | undefined)?.focus())
  }
}
</script>
