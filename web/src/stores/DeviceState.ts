import { Component, Vue } from 'vue-property-decorator'
import type { McuManagerStatus } from '../types/firmware'

@Component
export default class DeviceState extends Vue {
  status: McuManagerStatus | null = null
  selectedCartographerFirmwareKeys: Record<string, string> = {}
  selectedDfuTargetKeys: Record<string, string> = {}
  selectedHardwareProfileIds: Record<string, string> = {}
  selectedCartographerRevisions: Record<string, string> = {}
  selectedArtifactRefs: Record<string, string> = {}
}
