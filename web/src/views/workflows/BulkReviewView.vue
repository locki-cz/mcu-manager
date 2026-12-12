<template><review-page v-model="core.updateAllConfirmed" title="Review bulk firmware update" :fields="fields" summary="Only the listed MCUs will be updated, one at a time. Aldis is preferred; confirmed hardware profiles are used when Aldis cannot manage a device. Cartographer is excluded. Klipper stops during flashing. The batch stops at the first failure." :blocked="blocked" action="Start update" @cancel="core.bulkReviewOpen = false" @proceed="core.updateAllWithAldis"><ul class="review-device-list"><li v-for="row in core.bulkPlanRows" :key="row.id"><strong>{{ row.id }}</strong> · {{ row.engine === 'aldis' ? 'Aldis' : 'Profile updater' }} · {{ row.version }} → {{ row.target_version }}</li></ul></review-page></template>
<script lang="ts">
import { Component, Prop, Vue } from 'vue-property-decorator'
import FirmwareController from '../../services/FirmwareController'
import ReviewPage from '../../components/firmware/ReviewPage.vue'
@Component({ components: { ReviewPage } })
export default class BulkReviewView extends Vue {
  @Prop({ required: true }) readonly core!: InstanceType<typeof FirmwareController>
  get fields() { return [{ label: 'Target', value: this.core.bulkPlanRows[0]?.target_version || this.core.currentHostVersion || 'Unknown' }, { label: 'Devices', value: String(this.core.pendingUpdateNames.length) }] }
  get blocked() { return this.core.busy || this.core.aldisRunning ? 'Another operation is in progress.' : this.core.printerIsPrinting ? 'A fresh idle printer state is required. Demo mode is read-only.' : '' }
}
</script>
