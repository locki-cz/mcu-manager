<template>
<section><div data-workflow-body><copy-log :text="workspace.logText === 'Loading…' ? '' : workspace.logText" /><pre class="log-output">{{ workspace.logText }}</pre></div></section>
</template>
<script lang="ts">
import { Component, Prop, Vue } from 'vue-property-decorator'
import WorkspaceStore from '../stores/WorkspaceStore'
import CopyLog from '../CopyLog.vue'
@Component({ components: { CopyLog } })
export default class DeviceLogsView extends Vue {
  @Prop({ required: true }) readonly workspace!: InstanceType<typeof WorkspaceStore>
}
</script>
