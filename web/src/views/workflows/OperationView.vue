<template>
<section><div data-workflow-body>
                <dl v-if="!inline && core.latestJob?.job_id && core.latestJob.job_id === core.operationJobId" class="details"><dt>Operation ID</dt><dd>{{ core.latestJob.job_id }}</dd><dt>Action</dt><dd>{{ core.latestJob.action || 'Unknown' }}</dd><dt>Started</dt><dd>{{ core.latestJob.started_at || 'Not recorded' }}</dd><dt>Status</dt><dd>{{ core.latestJob.status || 'Unknown' }}</dd></dl>
                <div v-if="!inline && (core.operationDevice || core.operationPhase)" class="mb-2">{{ [core.operationDevice, core.operationPhase].filter(Boolean).join(' · ') }}</div>
                <p v-if="core.operationKind === 'aldis' && core.aldisRunId">Aldis run: {{ core.aldisRunId }}</p>
                <div v-if="core.operationRunning && currentStep" role="status">{{ currentStep }}</div>
                <v-progress-linear v-if="core.operationRunning" indeterminate color="primary" class="mb-3" />
                <v-alert v-if="core.operationError" dense text type="error">{{ core.operationError }}</v-alert>
                <v-alert v-if="core.operationWarning" dense text type="warning">{{ core.operationWarning }}</v-alert>
                <v-alert v-if="core.operationRecoveryRequired" dense text type="warning">The previous operation was interrupted. Inspect the log and recover this device before acknowledging recovery. Acknowledgement does not retry the flash.</v-alert>
                <ol v-if="core.operationSteps.length" class="operation-steps">
                  <li v-for="(step, index) in core.operationSteps" :key="step.id || index" :class="'operation-step-' + (step.status || 'pending')" :data-state="step.status || 'pending'">
                    <v-icon small class="operation-step-icon" :color="stepColor(step.status)" aria-hidden="true">{{ stepIcon(step.status) }}</v-icon>
                    <span><strong>{{ step.label || step.id }}</strong> · {{ step.status || 'Not reported' }}</span>
                  </li>
                </ol>
                <section v-if="core.operationResults.length"><h3>Device results</h3><dl class="details"><template v-for="(result, index) in core.operationResults"><dt :key="index + '-name'">{{ result.name }}</dt><dd :key="index + '-result'">{{ result.status }}<p v-if="result.message">{{ result.message }}</p></dd></template></dl></section>
                <v-btn small text :aria-pressed="showDetailedLog ? 'true' : 'false'" @click="showDetailedLog = !showDetailedLog">{{ showDetailedLog ? 'Show concise log' : 'Show detailed log' }}</v-btn>
                <copy-log :text="[core.operationError, core.operationWarning, displayedLog].filter(Boolean).join('\n')" />
                <pre ref="operationLog" class="mcu-manager-log-tail" style="white-space: pre-wrap; overflow: auto; max-height: 48vh" @scroll="core.onOperationLogScroll">{{ displayedLog || 'Waiting for output...' }}</pre>
            </div>
<v-divider v-if="!inline" />
<footer v-if="!inline" data-workflow-actions><v-spacer /><v-btn v-if="core.operationRecoveryRequired" color="warning" text @click="core.acknowledgeRecovery">Acknowledge recovery</v-btn><v-btn v-if="core.wizardKatapultFlashed && core.operationJobId === core.wizardKatapultJobId && !core.operationRunning" color="primary" text @click="core.continueWizardAfterKatapult">Continue setup</v-btn><v-btn text @click="core.operationOpen = false">{{ core.operationRunning ? 'Hide' : 'Close' }}</v-btn></footer></section>
</template>
<script lang="ts">
import { Component, Prop, Vue, Watch } from 'vue-property-decorator'
import FirmwareController from '../../services/FirmwareController'
import CopyLog from '../../CopyLog.vue'
import { mdiAlertCircle, mdiCheckCircle, mdiClockOutline, mdiProgressClock } from '@mdi/js'
import { conciseOperationLog } from '../../operation-log'
@Component({ components: { CopyLog } })
export default class OperationView extends Vue {
  showDetailedLog = false
  get displayedLog() { return this.showDetailedLog ? this.core.operationText : conciseOperationLog(this.core.operationText) }
  stepColor(status?: string) {
    if (['done', 'ok', 'success', 'completed'].includes(status || '')) return 'success'
    if (['running', 'active', 'in_progress'].includes(status || '')) return 'warning'
    if (['failed', 'error', 'blocked', 'interrupted'].includes(status || '')) return 'error'
    return 'grey'
  }
  stepIcon(status?: string) {
    if (['done', 'ok', 'success', 'completed'].includes(status || '')) return mdiCheckCircle
    if (['running', 'active', 'in_progress'].includes(status || '')) return mdiProgressClock
    if (['failed', 'error', 'blocked', 'interrupted'].includes(status || '')) return mdiAlertCircle
    return mdiClockOutline
  }
  get currentStep() {
    return this.core.operationSteps.find(step => step.status === 'running')?.label
  }
  @Prop({ default: false }) readonly inline!: boolean
  @Prop({ required: true }) readonly core!: InstanceType<typeof FirmwareController>
  mounted() { this.follow() }
  @Watch('core.operationText') follow() {
    this.$nextTick(() => { const log = this.$refs.operationLog as HTMLElement | undefined; if (log && this.core.operationLogFollow) log.scrollTop = log.scrollHeight })
  }
  @Watch('showDetailedLog') onLogModeChanged() { this.follow() }
}
</script>
