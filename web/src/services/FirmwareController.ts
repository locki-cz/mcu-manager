import type { FirmwareVersionOption, McuManagerArtifact, McuManagerProfileMatch, McuManagerArtifactHistory, McuManagerOperation, McuManagerDevice, McuManagerStatus, CustomProfileFields, CustomProcessorOptions, McuManagerCachedJob, McuManagerOperationStatus } from '../types/firmware'
import { Component, Mixins, Watch } from 'vue-property-decorator'
import FirmwareTransport from './FirmwareTransport'
import WizardState from '../stores/WizardState'
import OperationState from '../stores/OperationState'
import ReviewState from '../stores/ReviewState'
import DeviceState from '../stores/DeviceState'
import { verifiedKatapultResult } from './setup-resume'
import { connection } from '../connection'
interface BulkUpdateTarget { id: string; engine: string; version: string; target_version: string; allow_downgrade?: boolean }

import { isRecord } from '../utils/firmware'
import {
    mdiCheck,
    mdiCloseThick,
    mdiProgressUpload,
    mdiProgressQuestion,
    mdiAlertCircleOutline,
    mdiCheckCircle,
    mdiCheckboxBlankCircleOutline,
    mdiChevronDown,
    mdiChevronUp,
    mdiChip,
    mdiContentCopy,
    mdiFileDocumentOutline,
    mdiDownload,
    mdiFlash,
    mdiHammerWrench,
    mdiHistory,
    mdiProgressClock,
    mdiPlus,
    mdiPencil,
    mdiRadar,
    mdiShieldCheck,
    mdiSourceBranch,
    mdiSwapHorizontal,
    mdiUsb,
} from '@mdi/js'

class McuManagerApiError extends Error {
    constructor(
        message: string,
        readonly status: number
    ) {
        super(message)
    }
}

function emptyCustomProfile(): CustomProfileFields {
    return {
        name: '', vendor: '', family: 'toolhead', chip: '', transport: 'can', architecture: 'stm32',
        processor: '', clock_reference: '8MHz crystal', bootloader_offset: '8KiB', communication: 'canbus',
        can_rx_pin: '', can_tx_pin: '', usb_pins: 'PA11/PA12', flash_method: 'can_katapult',
        use_katapult: true, application_start_offset: '8KiB', bootloader_communication: 'canbus',
        bootloader_clock_reference: '8MHz crystal', bootloader_can_rx_pin: '', bootloader_can_tx_pin: '',
        bootloader_usb_pins: 'PA11/PA12', initial_flash_method: 'dfu_util', dfu_vid_pid: '0483:df11',
    }
}

@Component
export default class FirmwareController extends Mixins(FirmwareTransport, DeviceState, WizardState, OperationState, ReviewState) {
    lastDiscoveryAt = 0
    mdiCheck = mdiCheck
    mdiCloseThick = mdiCloseThick
    mdiProgressUpload = mdiProgressUpload
    mdiProgressQuestion = mdiProgressQuestion
    mdiAlertCircleOutline = mdiAlertCircleOutline
    mdiCheckCircle = mdiCheckCircle
    mdiCheckboxBlankCircleOutline = mdiCheckboxBlankCircleOutline
    mdiChevronDown = mdiChevronDown
    mdiChevronUp = mdiChevronUp
    mdiChip = mdiChip
    mdiContentCopy = mdiContentCopy
    mdiFileDocumentOutline = mdiFileDocumentOutline
    mdiDownload = mdiDownload
    mdiFlash = mdiFlash
    mdiHammerWrench = mdiHammerWrench
    mdiHistory = mdiHistory
    mdiProgressClock = mdiProgressClock
    mdiPlus = mdiPlus
    mdiPencil = mdiPencil
    mdiRadar = mdiRadar
    mdiShieldCheck = mdiShieldCheck
    mdiSourceBranch = mdiSourceBranch
    mdiSwapHorizontal = mdiSwapHorizontal
    mdiUsb = mdiUsb

    requestBusy = false
    serverJobActive = false
    get busy(): boolean { return this.requestBusy || this.serverJobActive }
    set busy(value: boolean) { this.requestBusy = value }
    legacyUpdatePhase = ''
    bulkReviewOpen = false
    updateReviewOpen = false
    singleUpdateConfirmed = false
    singleUpdateDeviceId = ''
    singleUpdateDeviceName = ''
    singleUpdateProfileId = ''
    singleUpdateProfileName = ''
    singleUpdateSettings: Array<{ label: string; value: string }> = []
    singleUpdateTarget = ''
    singleUpdatePlanToken = ''
    singleUpdateSourceCommit = ''
    singleUpdateKind: 'legacy' | 'aldis' | 'downgrade' = 'legacy'
    updateAllConfirmed = false
    pendingUpdateNames: string[] = []
    pendingUpdateIds: string[] = []
    bulkPlanToken = ''
    bulkPreparation: '' | 'checking' | 'starting' = ''
    bulkPlanRows: BulkUpdateTarget[] = []
    aldisConnected = false
    aldisHostVersion = ''
    busyAction = ''
    errorMessage = ''
    loaded = false
    loading = false
    scanning = false
    progressRefreshTimer: number | null = null
    operationRefreshPromise: Promise<void> | null = null
    refreshPromise: Promise<void> | null = null
    selectedFirmwareRef = 'current'
    profileEditorOpen = false
    aldisMessage = ''
    aldisMcus: Array<{ name: string; state: string; message?: string; actions?: string[] }> = []
    aldisRunning = false
    aldisBlocker = ''
    aldisTimer: number | null = null
    customProfileSaving = false
    customProfileError = ''
    customHardwareOptionsError = ''
    customHardwareOptionsLoading = false
    customProfileTemplateId = ''
    editingCustomProfileId = ''
    customProfileDeviceId = ''
    customProfileFields: CustomProfileFields = emptyCustomProfile()
    customHardwareOptions: Record<string, CustomProcessorOptions> = {}
    customProfileTemplateRequestId = 0
    scanPhaseIndex = 0
    scanPhaseTimer: number | null = null

    get wizardUsbCandidates(): string[] {
        return (this.status?.serial_devices ?? []).map(item => item.name || '').filter(name => /^usb-katapult_[a-z0-9_-]+$/i.test(name))
    }

    async flashUsbApplication() {
        const serial = this.wizardUsbSerial
        const profile = this.wizardProfile
        if (!this.wizardScanned || !profile?.verification?.ready || !this.wizardUsbCandidates.includes(serial) || this.busy || this.loading || this.printerIsPrinting) return
        const settings = profile.settings?.klipper
        if (profile.id !== this.wizardProfileId || serial !== this.wizardUsbSerial || !this.wizardUsbCandidates.includes(serial) || this.busy || this.printerIsPrinting) return
        this.cancelSetup()
        await this.runRequest('dfu_flash', { id: serial }, { profile_id: profile.id, firmware_kind: 'klipper', communication: settings?.communication, usb_bootloader: serial })
    }

    get wizardVendors(): string[] {
        return [...new Set((this.status?.profile_catalog ?? []).filter((profile) => !profile.alias_of && (!profile.category || profile.category === 'mcu') && (profile.supports_dfu || profile.initial_flash?.physical_steps?.length) && profile.vendor).map((profile) => profile.vendor as string))].sort()
    }

    get wizardProfileOptions(): Array<{ label: string; value: string }> {
        return (this.status?.profile_catalog ?? []).filter((profile) => !profile.alias_of && (!profile.category || profile.category === 'mcu') && (profile.supports_dfu || profile.initial_flash?.physical_steps?.length) && profile.vendor === this.wizardVendor)
            .sort((a, b) => (a.name || a.id).localeCompare(b.name || b.id, undefined, { numeric: true, sensitivity: 'base' }))
            .map((profile) => ({ label: this.hardwareProfileLabel(profile), value: profile.id }))
    }

    get wizardProfile() {
        return this.status?.profile_catalog?.find((profile) => profile.id === this.wizardProfileId)
    }

    get wizardProcessor(): string {
        const processor = this.wizardProfile?.settings?.klipper?.processor
        return typeof processor === 'string' ? processor.trim() : ''
    }

    get wizardSourceUrl(): string {
        const url = this.wizardProfile?.settings?.sources?.[0] || ''
        return /^https?:\/\//i.test(url) ? url : ''
    }

    get wizardDfuDevices(): Array<{ label: string; value: string }> {
        const expected = (this.wizardProfile?.initial_flash?.dfu_vid_pid || this.wizardProfile?.initial_flash?.boot_vid_pid)?.toLowerCase()
        if (!expected) return []
        return this.devices.filter((device) => this.isDfuDevice(device) && device.usb_device?.vid_pid?.toLowerCase() === expected)
            .map((device) => ({ label: device.display_id || device.id, value: device.id }))
    }

    get wizardTargets(): Array<{ label: string; value: string }> {
        return (this.wizardProfile?.targets ?? []).map((target) => ({ label: target.label, value: `${target.kind}:${target.communication}` }))
    }

    get wizardKatapultSettings(): Record<string, string | number | boolean> {
        return this.wizardSelectedTarget?.settings || { ...this.wizardProfile?.settings?.katapult, communication: this.wizardTarget.split(':')[1] || '' }
    }

    get wizardReconnectSteps(): string[] {
        if (!this.wizardTarget.startsWith('katapult:')) return []
        const transport = this.wizardTarget.split(':')[1]
        const steps = this.wizardProfile?.initial_flash?.after_katapult_steps
        if (steps?.length && transport === this.wizardProfile?.settings?.katapult?.communication) return steps
        return [
            'Disconnect USB and switch off separate board power before changing jumpers or cables.',
            'If you fitted a BOOT or BOOT0 jumper to enter DFU, remove it. If you used a BOOT or BOOTSEL button instead, release it.',
            'Set power and interface selection jumpers according to the guide for your board revision.',
            transport === 'usb' ? 'Reconnect USB, restore the required power and scan for USB Katapult.'
                : transport === 'canbus' ? 'Connect CAN, restore the required power and scan for CAN Katapult.'
                    : 'Reconnect the selected bootloader interface according to the board guide and restore power.',
        ]
    }

    get wizardSelectedTarget() {
        return this.wizardProfile?.targets?.find((target) => `${target.kind}:${target.communication}` === this.wizardTarget)
    }

    get wizardKlipperSettings(): Record<string, string | number | boolean> | undefined {
        return this.wizardSelectedTarget?.kind === 'klipper' ? this.wizardSelectedTarget.settings : this.wizardProfile?.settings?.klipper
    }

    get wizardKatapultNodes(): string[] {
        return (this.status?.can_nodes ?? []).filter((node) => ['katapult', 'canboot'].includes((node.application || '').toLowerCase()) && !!node.uuid)
            .map((node) => node.uuid as string)
    }

    get wizardCanCandidates(): Array<{ label: string; value: string }> {
        return this.devices.filter(device => device.transport === 'can' && !!device.canbus_uuid &&
            ['katapult', 'canboot'].includes((device.runtime_app || '').toLowerCase()) &&
            this.wizardKatapultNodes.includes(device.canbus_uuid))
            .map(device => ({ label: `${device.canbus_uuid} · ${device.can_interface || 'can0'}`, value: device.id }))
    }

    get detectedDfuCount(): number {
        return this.devices.filter((device) => this.isDfuDevice(device) && device.usb_device?.vid_pid?.toLowerCase() !== '2e8a:0003').length
    }

    get detectedBootselCount(): number {
        return this.devices.filter((device) => this.isDfuDevice(device) && device.usb_device?.vid_pid?.toLowerCase() === '2e8a:0003').length
    }

    get wizardCanFlash(): boolean {
        return !!this.wizardProfile?.supports_dfu && this.wizardProfile.verification?.ready === true && !!this.wizardProcessor &&
            this.wizardDfuDevices.some((device) => device.value === this.wizardDeviceId) &&
            this.wizardTargets.some((target) => target.value === this.wizardTarget) &&
            !this.busy && !this.loading && !this.printerIsPrinting
    }

    get wizardCanContinue(): boolean {
        if (this.wizardStage === 0) return !!this.wizardProfile && !!this.wizardProcessor
        if (this.wizardStage === 1) return this.wizardApplicationMode ? this.wizardUsbSupported : !!this.wizardSelectedTarget && this.wizardProfile?.verification?.ready === true && !!this.wizardProfile?.supports_dfu
        if (this.wizardStage === 2) return this.wizardApplicationMode ? this.wizardScanned && this.wizardUsbCandidates.includes(this.wizardUsbSerial) : !this.wizardKatapultFlashed && this.wizardScanned && this.wizardDfuDevices.some(item => item.value === this.wizardDeviceId)
        return false
    }

    get wizardUsbSupported(): boolean {
        return this.wizardProfile?.verification?.ready === true && this.wizardProfile.settings?.katapult?.communication === 'usb' && this.wizardProfile.settings?.klipper?.architecture === 'stm32'
    }

    nextWizardStage() { if (this.wizardCanContinue) { this.wizardConfirmed = false; this.wizardStage = Math.min(3, this.wizardStage + 1) } }

    get wizardReviewSignature(): string { return JSON.stringify([this.wizardProfileId, this.wizardProfile?.settings, this.wizardTarget, this.wizardApplicationMode, this.wizardUsbSerial, this.wizardDeviceId]) }
    @Watch('wizardReviewSignature') invalidateWizardReview() { this.wizardConfirmed = false }

    get updateReviewSignature(): string { const device = this.devices.find(item => item.id === this.singleUpdateDeviceId); return JSON.stringify([this.currentHostVersion, device?.confirmed_profile, device?.firmware_version, this.selectedCatalogProfile(device || { id: '' })?.settings, this.bulkUpdateCandidates.map(item => [item.id, item.firmware_version, item.confirmed_profile])]) }
    @Watch('updateReviewSignature') invalidateUpdateReview() { this.singleUpdateConfirmed = false; this.updateAllConfirmed = false }

    @Watch('wizardProfileId')
    onWizardProfileChanged() {
        this.wizardStage = 0
        this.wizardKatapultFlashed = false
        this.wizardDeviceId = this.wizardDfuDevices.some((device) => device.value === this.wizardPreferredDeviceId) ? this.wizardPreferredDeviceId : ''
        this.wizardConfirmed = false
        this.selectSingleWizardOptions()
    }

    @Watch('wizardVendors')
    @Watch('wizardProfileOptions')
    @Watch('wizardTargets')
    @Watch('wizardDfuDevices')
    @Watch('wizardUsbCandidates')
    selectSingleWizardOptions() {
        if (!this.setupOpen) return
        const choose = (current: string, values: string[]) =>
            values.includes(current) ? current : values.length === 1 ? values[0] : ''
        this.wizardVendor = choose(this.wizardVendor, this.wizardVendors)
        this.wizardProfileId = choose(this.wizardProfileId, this.wizardProfileOptions.map(item => item.value))
        this.wizardTarget = choose(this.wizardTarget, this.wizardTargets.map(item => item.value))
        this.wizardDeviceId = choose(this.wizardDeviceId, this.wizardDfuDevices.map(item => item.value))
        this.wizardUsbSerial = choose(this.wizardUsbSerial, this.wizardUsbCandidates)
    }

    @Watch('wizardTarget')
    @Watch('wizardDeviceId')
    onWizardSelectionChanged() {
        this.wizardConfirmed = false
    }

    openSetup(deviceId = '') {
        this.wizardStage = 0
        this.wizardApplicationMode = false
        this.wizardUsbSerial = ''
        this.wizardKatapultJobId = ''
        this.wizardKatapultFlashed = false
        this.wizardVendor = ''
        this.wizardProfileId = ''
        this.wizardPreferredDeviceId = deviceId
        this.wizardDeviceId = deviceId
        this.wizardTarget = ''
        this.wizardConfirmed = false
        this.wizardScanned = !!deviceId
        this.setupOpen = true
        this.selectSingleWizardOptions()
    }

    cancelSetup() {
        this.wizardConfirmed = false
        this.wizardResumeJobId = ''
        this.setupOpen = false
        this.wizardKatapultJobId = ''
        this.wizardKatapultFlashed = false
    }

    async scanForWizard() {
        if (this.scanning || this.busy || this.printerIsPrinting) return
        this.wizardUsbSerial = ''
        this.wizardCanDeviceId = ''
        this.wizardDeviceId = ''
        this.wizardPreferredDeviceId = ''
        this.wizardScanned = false
        await this.scanDevices()
        this.wizardScanned = !this.errorMessage
        this.selectSingleWizardOptions()
    }

    async scanDevices() {
        if (this.scanning || this.busy || this.printerIsPrinting) return
        this.scanning = true
        try {
            // A user scan must perform discovery even when a configured-only refresh is pending.
            if (this.refreshPromise) await this.refreshPromise
            await this.refresh(true)
        } finally {
            this.scanning = false
        }
    }

    async flashFromWizard() {
        if (!this.wizardCanFlash) return
        const device = this.devices.find((item) => item.id === this.wizardDeviceId)
        const profileId = this.wizardProfileId
        const target = this.wizardTarget.split(':')
        if (!device || target.length !== 2) return
        if (!this.wizardCanFlash || this.wizardProfileId !== profileId || this.wizardTarget !== target.join(':')) return
        this.wizardKatapultJobId = ''
        this.wizardKatapultFlashed = false
        this.setupOpen = false
        await this.runRequest('dfu_flash', device, { profile_id: profileId, firmware_kind: target[0], communication: target[1] })
    }

    continueWizardAfterKatapult() {
        if (!this.wizardKatapultFlashed) return
        this.operationOpen = false
        this.wizardScanned = false
        this.wizardConfirmed = false
        this.wizardStage = 2
        this.wizardApplicationMode = this.wizardTarget === 'katapult:usb'
        this.setupOpen = true
    }

    async restoreWizardResume() {
        if (!this.wizardResumeJobId) return
        const jobId = this.wizardResumeJobId
        await this.refreshOperation()
        if (jobId !== this.wizardResumeJobId) return
        if (verifiedKatapultResult(this.latestJob, { jobId, profileId: this.wizardProfileId, target: this.wizardTarget })) {
            this.wizardKatapultJobId = jobId
            this.wizardKatapultFlashed = true
            this.wizardStage = 2
            this.wizardApplicationMode = this.wizardTarget === 'katapult:usb'
            this.wizardScanned = false
            this.wizardConfirmed = false
            this.wizardResumeNotice = 'Previous Katapult installation matched the backend job, board profile and target. Reconnect and run a fresh scan before continuing.'
        } else {
            this.wizardResumeNotice = 'The previous bootloader installation cannot be verified from the retained backend job. Inspect Activity; no completion or device identity was restored.'
        }
    }

    start() {
        void this.refresh()
    }

    beforeDestroy() {
        this.resolveConfirmation(false)
        this.stopProgressRefresh()
        this.stopScanProgress()
        if (this.aldisTimer !== null) window.clearTimeout(this.aldisTimer)
    }

    get devices(): McuManagerDevice[] {
        return this.status?.devices ?? []
    }

    async acknowledgeRecovery() {
        if (!await this.confirmAction('Confirm that you inspected and recovered the interrupted device. This cancels the old job; it does not retry flashing.')) return
        try {
            await this.fetchApi('/machine/mcu-manager/acknowledge_recovery', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ job_id: this.recoveryJobId, device_checked: true }),
            })
            this.operationRecoveryRequired = false
            await this.refreshOperation()
        } catch (error) {
            this.operationError = this.formatError(error)
        }
    }

    onOperationLogScroll(event: Event) {
        const log = event.target as HTMLElement
        this.operationLogFollow = log.scrollHeight - log.scrollTop - log.clientHeight < 32
    }

    openOperation(device: string, kind: string) {
        this.operationDevice = device
        this.operationKind = kind
        this.operationPhase = 'Preparing'
        this.operationError = ''
        this.operationWarning = ''
        this.operationBuildLog = ''
        this.operationFlashLog = ''
        this.operationJobId = ''
        this.operationLogFollow = true
        this.operationRunning = true
        this.operationOpen = kind !== 'bulk'
    }

    get customProfileTemplates(): Array<{ label: string; value: string }> {
        return (this.status?.profile_catalog ?? []).filter((profile) => profile.custom_template).map((profile) => ({
            label: `${profile.custom ? 'Custom | ' : ''}${profile.name ?? profile.id}${profile.supports_klipper ? '' : ' (needs hardware settings)'}`,
            value: profile.id,
        }))
    }

    get customProcessorOptions(): string[] {
        return Object.keys(this.customHardwareOptions).filter((name) =>
            this.customHardwareOptions[name].architecture === this.customProfileFields.architecture)
    }

    get customProcessor(): CustomProcessorOptions | null {
        return this.customHardwareOptions[this.customProfileFields.processor] ?? null
    }

    get customCanPinOptions(): string[] {
        return this.customProfileFields.communication === 'usb_to_canbus_bridge'
            ? this.customProcessor?.bridge_can ?? [] : this.customProcessor?.can ?? []
    }

    get customCanPinChoices(): Array<{ label: string; value: string }> {
        return this.customCanPinOptions.map((pair) => ({ label: `CAN bus (on ${pair})`, value: pair }))
    }

    get customCommunicationChoices(): Array<{ label: string; value: string }> {
        const options = this.customProcessor
        if (!options) return []
        const rp2040 = options.architecture === 'rp2040'
        return [
            ...(options.communications.includes('usb') ? [{ label: rp2040 ? 'USB' : 'USB (on PA11/PA12)', value: 'usb' }] : []),
            ...(options.communications.includes('canbus') ? options.can.map((pair) => ({
                label: `CAN bus (on ${pair})`, value: `canbus:${pair}`,
            })) : []),
            ...(options.communications.includes('usb_to_canbus_bridge') ? [{
                label: rp2040 ? 'USB to CAN bus bridge' : 'USB to CAN bus bridge (USB on PA11/PA12)',
                value: 'usb_to_canbus_bridge',
            }] : []),
        ]
    }

    get customCommunicationChoice(): string {
        return this.customProfileFields.communication === 'canbus'
            ? (this.customCanPins ? `canbus:${this.customCanPins}` : '')
            : this.customProfileFields.communication
    }

    set customCommunicationChoice(value: string) {
        const pair = value.startsWith('canbus:') ? value.slice('canbus:'.length) : ''
        const communication = pair ? 'canbus' : value
        if (this.customProfileFields.communication !== communication) {
            this.customProfileFields.communication = communication
            this.customCommunicationChanged()
        }
        if (pair) this.customCanPins = pair
    }

    get customKatapultCommunicationChoices(): Array<{ label: string; value: string }> {
        const options = this.customProcessor
        if (!options) return []
        if (options.architecture === 'rp2040') return [{ label: 'USB', value: 'usb' }]
        return [
            { label: 'USB (on PA11/PA12)', value: 'usb' },
            ...options.katapult_can.map((pair) => ({ label: `CAN bus (on ${pair})`, value: `canbus:${pair}` })),
        ]
    }

    get customKatapultCommunicationChoice(): string {
        return this.customProfileFields.bootloader_communication === 'canbus'
            ? (this.customKatapultCanPins ? `canbus:${this.customKatapultCanPins}` : '')
            : this.customProfileFields.bootloader_communication
    }

    set customKatapultCommunicationChoice(value: string) {
        const pair = value.startsWith('canbus:') ? value.slice('canbus:'.length) : ''
        const communication = pair ? 'canbus' : value
        if (this.customProfileFields.bootloader_communication !== communication) {
            this.customProfileFields.bootloader_communication = communication
            this.customKatapultCommunicationChanged()
        }
        if (pair) this.customKatapultCanPins = pair
    }

    get customBootloaderOffsets(): string[] {
        return this.customProfileFields.use_katapult
            ? this.customProcessor?.katapult_offsets ?? [] : this.customProcessor?.offsets ?? []
    }

    get customCanPins(): string {
        return this.customProfileFields.can_rx_pin && this.customProfileFields.can_tx_pin
            ? `${this.customProfileFields.can_rx_pin}/${this.customProfileFields.can_tx_pin}` : ''
    }

    set customCanPins(value: string) {
        const [rx, tx] = value ? value.split('/') : ['', '']
        this.customProfileFields.can_rx_pin = rx
        this.customProfileFields.can_tx_pin = tx
    }

    get customKatapultCanPins(): string {
        return this.customProfileFields.bootloader_can_rx_pin && this.customProfileFields.bootloader_can_tx_pin
            ? `${this.customProfileFields.bootloader_can_rx_pin}/${this.customProfileFields.bootloader_can_tx_pin}` : ''
    }

    set customKatapultCanPins(value: string) {
        const [rx, tx] = value ? value.split('/') : ['', '']
        this.customProfileFields.bootloader_can_rx_pin = rx
        this.customProfileFields.bootloader_can_tx_pin = tx
    }

    get customFlashMethods(): string[] {
        return this.customProfileFields.transport === 'usb'
            ? ['klipper_make_flash_usb', 'usb_make_flash', 'pending_verified_profile']
            : ['can_katapult', 'usb_katapult_or_make_flash', 'pending_verified_profile']
    }

    customArchitectureChanged() {
        this.customProfileFields.processor = ''
        this.customProfileFields.chip = ''
        this.customProfileFields.clock_reference = ''
        this.customProfileFields.bootloader_clock_reference = ''
        this.customProfileFields.bootloader_offset = ''
        this.customProfileFields.communication = 'usb'
        this.customProfileFields.bootloader_communication = 'usb'
        this.customProfileFields.usb_pins = this.customProfileFields.architecture === 'stm32' ? 'PA11/PA12' : ''
        this.customProfileFields.bootloader_usb_pins = this.customProfileFields.usb_pins
        this.customCommunicationChanged()
        this.customProfileFields.initial_flash_method = this.customProfileFields.architecture === 'rp2040'
            ? 'rp2040_bootsel_make_flash' : 'dfu_util'
    }

    customProcessorChanged() {
        const options = this.customProcessor
        if (!options) return
        this.customProfileFields.chip = options.chip
        if (!this.customBootloaderOffsets.includes(this.customProfileFields.bootloader_offset))
            this.customProfileFields.bootloader_offset = this.customBootloaderOffsets[0] ?? ''
        if (!options.clock_references.includes(this.customProfileFields.clock_reference))
            this.customProfileFields.clock_reference = options.clock_references[0] ?? ''
        if (!options.clock_references.includes(this.customProfileFields.bootloader_clock_reference))
            this.customProfileFields.bootloader_clock_reference = options.clock_references[0] ?? ''
        if (!options.communications.includes(this.customProfileFields.communication))
            this.customProfileFields.communication = options.communications[0]
        if (options.architecture === 'rp2040') this.customProfileFields.bootloader_communication = 'usb'
        if (!options.katapult_can.includes(this.customKatapultCanPins)) this.customKatapultCanPins = ''
        this.customCommunicationChanged()
        this.customOffsetChanged()
    }

    customCommunicationChanged() {
        const fields = this.customProfileFields
        fields.transport = fields.communication === 'usb' ? 'usb' : 'can'
        fields.flash_method = fields.transport === 'usb' ? 'klipper_make_flash_usb' : 'can_katapult'
        if (!this.customCanPinOptions.includes(this.customCanPins)) this.customCanPins = ''
        if (fields.communication !== 'canbus') fields.usb_pins = fields.architecture === 'stm32' ? 'PA11/PA12' : ''
    }

    customOffsetChanged() {
        this.customProfileFields.application_start_offset = this.customProfileFields.bootloader_offset
        if (this.customProfileFields.bootloader_offset === 'No bootloader')
            this.customProfileFields.use_katapult = false
    }

    customKatapultChanged() {
        if (!this.customBootloaderOffsets.includes(this.customProfileFields.bootloader_offset))
            this.customProfileFields.bootloader_offset = this.customBootloaderOffsets[0] ?? ''
        this.customOffsetChanged()
    }

    customKatapultCommunicationChanged() {
        if (this.customProfileFields.bootloader_communication === 'usb')
            this.customProfileFields.bootloader_usb_pins = 'PA11/PA12'
        else if (!this.customProcessor?.katapult_can.includes(this.customKatapultCanPins)) this.customKatapultCanPins = ''
    }

    get versionOptions(): FirmwareVersionOption[] {
        return (this.status?.firmware_source?.repositories?.version_options ?? []).filter((option) => {
            return option.available !== false || option.value !== 'previous_artifact'
        })
    }

    get groupedVersionOptions(): Array<FirmwareVersionOption | { header: string }> {
        const groups: Array<FirmwareVersionOption | { header: string }> = []
        for (const [kinds, title] of [
            [['current', 'branch'], 'Current and branch'],
            [['commit'], 'Recent changes'],
            [['tag'], 'Release versions'],
        ] as Array<[string[], string]>) {
            const options = this.versionOptions.filter((option) => kinds.includes(option.kind))
            if (options.length) groups.push({ header: title }, ...options)
        }
        return groups
    }

    get updateAvailable(): boolean {
        return this.status?.firmware_source?.repositories?.update_available ?? false
    }

    get firmwareSummary(): string {
        if (!this.versionOptions.length) return this.$t('Machine.McuManagerPanel.NoVersions').toString()
        if (this.updateAvailable) return this.$t('Machine.McuManagerPanel.UpdateAvailable').toString()

        return this.$t('Machine.McuManagerPanel.UpToDate').toString()
    }

    get lastScanText(): string {
        const value = this.status?.discovery?.scanned_at
        if (!value) return this.$t('Machine.McuManagerPanel.NeverScanned').toString()
        return this.$t('Machine.McuManagerPanel.LastScan', {
            time: new Date(value).toLocaleString(),
        }).toString()
    }

    get scanPhaseLabel(): string {
        const keys = ['ScanPrinterCfg', 'ScanUsb', 'ScanDfu', 'ScanCan', 'ScanRuntime']
        return this.$t(
            `Machine.McuManagerPanel.${keys[Math.min(this.scanPhaseIndex, keys.length - 1)]}`
        ).toString()
    }

    get canSwitchFirmwareRef(): boolean {
        return !!this.selectedFirmwareRef && !['current', 'previous_artifact'].includes(this.selectedFirmwareRef)
    }

    transportColor(transport?: string): string {
        if ((transport ?? '').toLowerCase() === 'can') return 'primary'
        if ((transport ?? '').toLowerCase() === 'usb') return 'info'
        if ((transport ?? '').toLowerCase() === 'dfu') return 'warning'

        return 'grey'
    }

    confirmationLabel(device: McuManagerDevice): string {
        if (device.confirmation_status === 'confirmed')
            return this.$t('Machine.McuManagerPanel.Confirmed').toString()

        return this.$t('Machine.McuManagerPanel.NeedsConfirmation').toString()
    }

    deviceProfileName(device: McuManagerDevice): string {
        if (device.confirmed_profile) return device.confirmed_profile
        if (this.isDfuDevice(device)) return ''

        return this.recommendedProfile(device)?.name ?? this.recommendedProfile(device)?.id ?? ''
    }

    recommendedProfile(device: McuManagerDevice): McuManagerProfileMatch | null {
        if (this.isDfuDevice(device)) return null
        return device.likely_profiles?.find((match) => {
            const profile = this.status?.profile_catalog?.find((item) => item.id === match.id)
            return !!profile && (this.isCartographer(device) ? this.isCartographerProfile(profile) :
                !this.isCartographerProfile(profile) && profile.verification?.ready !== false)
        }) ?? null
    }

    profileConfidence(device: McuManagerDevice): { color: string; label: string } | null {
        const profile = this.recommendedProfile(device)
        if (!profile?.score) return null
        if (profile.score >= 90)
            return { color: 'success', label: this.$t('Machine.McuManagerPanel.ConfidenceHigh').toString() }
        if (profile.score >= 60)
            return { color: 'warning', label: this.$t('Machine.McuManagerPanel.ConfidenceMedium').toString() }
        return { color: 'error', label: this.$t('Machine.McuManagerPanel.ConfidenceLow').toString() }
    }

    profileReasonLabel(reason: string): string {
        const keys: Record<string, string> = {
            chip: 'ReasonChip',
            transport: 'ReasonTransport',
            mcu_name_hint: 'ReasonName',
            printer_cfg_pins: 'ReasonPins',
            custom_fallback: 'ReasonFallback',
            user_selection_required: 'ReasonManual',
        }
        return this.$t(`Machine.McuManagerPanel.${keys[reason] ?? 'ReasonOther'}`).toString()
    }

    artifactHistoryOptions(device: McuManagerDevice): Array<{ disabled: boolean; text: string; value: string }> {
        const artifacts = device.artifact_history ?? []
        const labels = artifacts.map(artifact => `${artifact.kind === 'last_good' ? this.$t('Machine.McuManagerPanel.LastKnownGood') : artifact.label}${artifact.created_at ? ` - ${new Date(artifact.created_at).toLocaleString()}` : ''}`)
        return artifacts.map((artifact, index) => ({
            disabled: artifact.exists === false || !artifact.ref,
            text: labels[index] + (labels.filter(label => label === labels[index]).length > 1 ? ` · ${artifact.sha256?.slice(0, 8) || artifact.ref}${artifact.profile?.digest ? ' / ' + artifact.profile.digest.slice(0, 8) : ''}` : ''),
            value: artifact.ref ?? '',
        }))
    }

    selectedArtifactRef(device: McuManagerDevice): string {
        const selected = this.selectedArtifactRefs[device.id] ?? ''
        return device.artifact_history?.some(artifact => artifact.ref === selected && artifact.exists !== false) ? selected : ''
    }

    setSelectedArtifactRef(device: McuManagerDevice, value: string) {
        this.$set(this.selectedArtifactRefs, device.id, value)
    }

    async flashSelectedArtifact(device: McuManagerDevice) {
        const firmwareRef = this.selectedArtifactRef(device)
        if (!firmwareRef) return
        await this.runRequest('flash', device, { firmware_ref: firmwareRef })
    }

    flashConfirmationText(device: McuManagerDevice, firmwareRef = this.selectedFirmwareRef): string {
        const artifact = (device.artifact_history ?? []).find((item) => item.ref === firmwareRef)
        return this.$t('Machine.McuManagerPanel.FlashSummary', {
            artifact: artifact?.label ?? device.firmware_state?.artifact_version ?? firmwareRef,
            current: device.firmware_version ?? this.$t('Machine.McuManagerPanel.UnknownVersion'),
            identity: device.canbus_uuid ?? device.serial ?? device.display_id ?? '-',
            name: device.name ?? device.id,
            profile: device.confirmed_profile ?? this.$t('Machine.McuManagerPanel.UnknownProfile'),
            transport: (device.transport ?? 'unknown').toUpperCase(),
        }).toString()
    }

    async copyPrinterCfg(device: McuManagerDevice) {
        if (!device.printer_cfg_snippet) return
        if (navigator.clipboard && window.isSecureContext) {
            await navigator.clipboard.writeText(device.printer_cfg_snippet)
        } else {
            const textarea = document.createElement('textarea')
            textarea.value = device.printer_cfg_snippet
            textarea.style.position = 'fixed'
            textarea.style.opacity = '0'
            document.body.appendChild(textarea)
            textarea.select()
            document.execCommand('copy')
            textarea.remove()
        }
        this.mcuToast('success', this.$t('Machine.McuManagerPanel.ConfigCopied').toString())
    }

    async downloadDeviceLog(device: McuManagerDevice) {
        try {
            const query = new URLSearchParams({ device_id: device.id })
            const result = await this.fetchApi<{ content: string; filename: string }>(
                `/machine/mcu-manager/log?${query.toString()}`
            )
            const url = URL.createObjectURL(new Blob([result.content], { type: 'text/plain;charset=utf-8' }))
            const link = document.createElement('a')
            link.href = url
            link.download = `${device.id}-${result.filename}`
            link.click()
            URL.revokeObjectURL(url)
        } catch (error) {
            this.errorMessage = error instanceof Error ? error.message : String(error)
        }
    }

    retryRecovery(device: McuManagerDevice) {
        if (device.artifact?.exists && device.actions?.can_flash) return this.flashDevice(device)
        return this.runDeviceAction('build', device)
    }

    recoveryText(device: McuManagerDevice): string {
        const key =
            device.recovery?.mode === 'dfu'
                ? 'RecoveryDfu'
                : device.recovery?.mode === 'usb'
                  ? 'RecoveryUsb'
                  : 'RecoveryCan'
        return this.$t(`Machine.McuManagerPanel.${key}`).toString()
    }

    dfuGuideSteps(device: McuManagerDevice): Array<{ key: string; label: string; state: string }> {
        const profileSelected = !!this.selectedHardwareProfile(device)
        const profileConfirmed = profileSelected && this.selectedHardwareProfile(device) === device.confirmed_profile
        const targetSelected = !!this.selectedDfuTarget(device)
        return [
            {
                key: 'detect',
                label: this.$t('Machine.McuManagerPanel.DfuStepDetected').toString(),
                state: 'done',
            },
            {
                key: 'profile',
                label: this.$t('Machine.McuManagerPanel.DfuStepProfile').toString(),
                state: profileConfirmed ? 'done' : profileSelected ? 'active' : 'pending',
            },
            {
                key: 'target',
                label: this.$t('Machine.McuManagerPanel.DfuStepTarget').toString(),
                state: targetSelected ? 'done' : profileConfirmed ? 'active' : 'pending',
            },
            {
                key: 'flash',
                label: this.$t('Machine.McuManagerPanel.DfuStepFlash').toString(),
                state: busyKey(this.busyAction, device.id, 'dfu_flash')
                    ? 'running'
                    : targetSelected
                      ? 'active'
                      : 'pending',
            },
        ]
    }

    canSelectHardwareProfile(device: McuManagerDevice): boolean {
        return !this.isCartographer(device) && this.hardwareProfileOptions(device).length > 0
    }

    hardwareProfileOptions(device: McuManagerDevice): Array<{ label: string; value: string }> {
        return (this.status?.profile_catalog ?? [])
            .filter((profile) => !profile.alias_of || profile.id === device.confirmed_profile)
            .filter((profile) => profile.category !== 'adapter' && (profile.category !== 'vendor' || this.isCartographerProfile(profile)))
            .filter((profile) => this.isCartographer(device) ? this.isCartographerProfile(profile) :
                !this.isCartographerProfile(profile) || this.isUnidentifiedCanNode(device))
            // Source-only catalog records are not build profiles. Keep a saved selection visible for repair.
            .filter((profile) => this.isCartographerProfile(profile) || profile.verification?.ready !== false ||
                !!(profile.settings?.klipper?.architecture && profile.settings.klipper.processor && profile.settings.klipper.communication) ||
                profile.id === device.confirmed_profile || profile.id === this.selectedHardwareProfileIds[device.id])
            .filter((profile) => !this.isDfuDevice(device) || profile.supports_dfu)
            .filter((profile) => !device.detected_chip || !profile.chips?.length ||
                profile.chips.some((chip) => chip.toLowerCase() === device.detected_chip?.toLowerCase()))
            .filter((profile) => this.isDfuDevice(device) || !device.transport || !profile.transports?.length ||
                profile.transports.includes(device.transport))
            .sort((a, b) => (a.name || a.id).localeCompare(b.name || b.id, undefined, { numeric: true, sensitivity: 'base' }))
            .map((profile) => ({
                label: this.hardwareProfileLabel(profile),
                value: profile.id,
            }))
    }

    isUnidentifiedCanNode(device: McuManagerDevice): boolean {
        return device.transport === 'can' && !device.detected_chip && !device.mcu_section
    }

    usesCartographerFirmware(device: McuManagerDevice): boolean {
        const profile = this.selectedCatalogProfile(device)
        return this.isCartographer(device) || (!!profile && this.isCartographerProfile(profile))
    }

    hardwareProfileLabel(profile: NonNullable<McuManagerStatus['profile_catalog']>[number]): string {
        const name = profile.name || profile.id
        const settings = profile.settings?.klipper
        const processor = typeof settings?.processor === 'string' ? settings.processor : ''
        const modes: Record<string, string> = { usb: 'USB', canbus: 'CAN', usb_to_canbus_bridge: 'USB-CAN bridge' }
        const communication = typeof settings?.communication === 'string' ? settings.communication : ''
        const mode = modes[communication] || communication
        const details = [processor, mode].filter((value) => value && !name.toLowerCase().includes(value.toLowerCase()))
        return `${profile.custom ? 'Custom | ' : ''}${name}${details.length ? ` · ${details.join(' · ')}` : ''}${this.isCartographerProfile(profile) ? ' · Vendor firmware' : profile.verification?.ready === false ? ' (needs build settings)' : ''}`
    }

    isCartographerProfile(profile: NonNullable<McuManagerStatus['profile_catalog']>[number]): boolean {
        return profile.settings?.update_method === 'cartographer_prebuilt_bin'
    }

    canConfirmHardwareProfile(device: McuManagerDevice): boolean {
        const profile = this.selectedCatalogProfile(device)
        return !this.isDfuDevice(device) && !!profile &&
            this.hardwareProfileOptions(device).some((option) => option.value === profile.id) &&
            (this.usesCartographerFirmware(device) ? this.isCartographerProfile(profile) && ['v2', 'v3', 'v4.0', 'v4.1', 'v4.2', 'c36'].includes(this.cartographerRevision(device)) : profile.verification?.ready === true)
    }

    cartographerRevision(device: McuManagerDevice): string {
        return this.selectedCartographerRevisions[device.id] ?? device.vendor_firmware?.hardware?.confirmed_revision ?? ''
    }

    setCartographerRevision(device: McuManagerDevice, revision: string) {
        this.$set(this.selectedCartographerRevisions, device.id, revision)
    }

    selectedCatalogProfile(device: McuManagerDevice) {
        return this.status?.profile_catalog?.find((item) => item.id === this.selectedHardwareProfile(device))
    }

    profileSettingsRows(config?: Record<string, string | number | boolean>): Array<{ label: string; value: string }> {
        const fields: Array<[string, string]> = [
            ['architecture', 'Architecture'], ['processor', 'Processor'],
            ['clock_reference', 'Clock reference'], ['bootloader_offset', 'Bootloader offset'],
            ['application_start_offset', 'Application offset'], ['communication', 'Communication'],
            ['usb_pins', 'USB pins'], ['can_bitrate', 'CAN bitrate (build setting)'],
            ['flash_chip', 'Flash chip'],
            ['gpio_pins_on_startup', 'Startup GPIO'], ['status_led_pin', 'Status LED'],
            ['support_double_click_reset', 'Double-click reset'],
        ]
        if (!config || !Object.keys(config).length) return [{ label: 'Configuration', value: 'Not specified' }]
        const rows = fields.filter(([key]) => config[key] !== undefined && config[key] !== '')
            .map(([key, label]) => ({ label, value: key === 'can_bitrate' && String(config[key]).includes('{{') ? 'Unknown' : String(config[key]) }))
        const rx = config.can_rx_pin ?? config.can_rx_gpio
        const tx = config.can_tx_pin ?? config.can_tx_gpio
        if (rx && tx) {
            const index = rows.findIndex((row) => row.label === 'USB pins')
            rows.splice(index < 0 ? rows.length : index, 0, {
                label: 'CAN bus interface (RX/TX)', value: `${rx}/${tx}`,
            })
        }
        return rows
    }

    selectedProfileIsCustom(device: McuManagerDevice): boolean {
        return !!this.status?.profile_catalog?.find(
            (item) => item.id === this.selectedHardwareProfile(device)
        )?.custom
    }

    async openCustomProfile(profileId = '', edit = false, deviceId = '') {
        this.profileEditorOpen = true
        this.customProfileError = ''
        this.customProfileDeviceId = deviceId
        this.editingCustomProfileId = edit ? profileId : ''
        this.customProfileTemplateId = edit ? '' : profileId
        this.customProfileFields = emptyCustomProfile()
        this.customHardwareOptions = {}
        await this.loadCustomHardwareOptions()
    }

    async loadCustomHardwareOptions() {
        this.customHardwareOptionsLoading = true
        this.customHardwareOptionsError = ''
        try {
            const options = await this.fetchApi<{ processors: Record<string, CustomProcessorOptions> }>(
                '/machine/mcu-manager/profile/options'
            )
            if (!options?.processors || !Object.keys(options.processors).length)
                throw new Error('The backend returned no processor options.')
            this.customHardwareOptions = options.processors
            const profileId = this.editingCustomProfileId || this.customProfileTemplateId
            if (profileId && !this.customProfileFields.processor)
                await this.loadCustomProfileTemplate(profileId)
        } catch (error) {
            this.customHardwareOptions = {}
            this.customHardwareOptionsError = this.formatError(error)
        } finally {
            this.customHardwareOptionsLoading = false
        }
    }

    async loadCustomProfileTemplate(profileId: string) {
        const requestId = ++this.customProfileTemplateRequestId
        if (!profileId) {
            this.customProfileFields = emptyCustomProfile()
            return
        }
        try {
            const detail = await this.fetchApi<{ fields: Partial<CustomProfileFields> }>(
                `/machine/mcu-manager/profile?profile_id=${encodeURIComponent(profileId)}`
            )
            if (requestId !== this.customProfileTemplateRequestId) return
            this.customProfileFields = {
                ...emptyCustomProfile(), ...detail.fields,
                name: this.editingCustomProfileId ? detail.fields.name ?? '' : `${detail.fields.name ?? profileId} Custom`,
            }
            this.customProfileError = ''
        } catch (error) {
            this.customProfileError = this.formatError(error)
            this.customProfileFields = emptyCustomProfile()
        }
    }

    async saveCustomProfile() {
        this.customProfileSaving = true
        this.customProfileError = ''
        try {
            const result = await this.fetchApi<{ profile: { id: string } }>(
                '/machine/mcu-manager/profile/save', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        fields_json: JSON.stringify(this.customProfileFields),
                        template_id: this.customProfileTemplateId,
                        profile_id: this.editingCustomProfileId,
                    }),
                }
            )
            this.profileEditorOpen = false
            await this.refresh()
            if (this.customProfileDeviceId) {
                this.$set(this.selectedHardwareProfileIds, this.customProfileDeviceId, result.profile.id)
            } else if (this.setupOpen) {
                const profile = this.status?.profile_catalog?.find((item) => item.id === result.profile.id)
                this.wizardVendor = profile?.vendor || ''
                this.wizardProfileId = result.profile.id
                this.wizardTarget = ''
                this.wizardScanned = false
            }
        } catch (error) {
            this.customProfileError = this.formatError(error)
        } finally {
            this.customProfileSaving = false
        }
    }

    selectedHardwareProfile(device: McuManagerDevice): string {
        return this.selectedHardwareProfileIds[device.id] ??
            (device.confirmed_by_user ? device.confirmed_profile ?? '' : '')
    }

    setSelectedHardwareProfile(device: McuManagerDevice, profileId: string) {
        this.$set(this.selectedHardwareProfileIds, device.id, profileId)
        if (this.isDfuDevice(device)) this.$delete(this.selectedDfuTargetKeys, device.id)
    }

    dfuTargetOptions(device: McuManagerDevice): Array<{ label: string; value: string }> {
        const profileId = this.selectedHardwareProfile(device)
        const profile = this.status?.profile_catalog?.find((item) => item.id === profileId)
        return (profile?.targets ?? []).map((target) => ({
            label: target.label,
            value: `${target.kind}:${target.communication}`,
        }))
    }

    selectedDfuTargetKey(device: McuManagerDevice): string {
        const selected = this.selectedDfuTargetKeys[device.id]
        if (selected) return selected

        const options = this.dfuTargetOptions(device)
        return options.length === 1 ? options[0].value : ''
    }

    setDfuTarget(device: McuManagerDevice, value: string) {
        this.$set(this.selectedDfuTargetKeys, device.id, value)
    }

    selectedDfuTarget(device: McuManagerDevice): { communication: string; kind: 'katapult' | 'klipper' } | null {
        const value = this.selectedDfuTargetKey(device)
        if (!value) return null
        const [kind, communication] = value.split(':')
        if (!communication || !['katapult', 'klipper'].includes(kind)) return null
        return { communication, kind: kind as 'katapult' | 'klipper' }
    }

    canFlashDfu(device: McuManagerDevice): boolean {
        return (
            !!device.confirmed_profile &&
            device.confirmed_profile === this.selectedHardwareProfile(device) &&
            !!this.selectedDfuTarget(device)
        )
    }

    async flashDfu(device: McuManagerDevice) {
        const target = this.selectedDfuTarget(device)
        if (!target || !device.confirmed_profile) return
        await this.runRequest('dfu_flash', device, {
            communication: target.communication,
            firmware_kind: target.kind,
            profile_id: device.confirmed_profile,
        })
    }

    recommendationText(device: McuManagerDevice): string {
        const profile = this.recommendedProfile(device)
        const profileName = profile?.name ?? profile?.id ?? this.$t('Machine.McuManagerPanel.UnknownProfile')

        return this.$t('Machine.McuManagerPanel.RecommendProfile', { profile: profileName }).toString()
    }

    artifactText(device: McuManagerDevice): string {
        const artifact = device.artifact
        const profile =
            artifact?.profile?.name ?? artifact?.profile?.id ?? this.$t('Machine.McuManagerPanel.UnknownProfile')
        const size = artifact?.size
            ? `${Math.round(artifact.size / 1024)} KiB`
            : this.$t('Machine.McuManagerPanel.UnknownSize')

        return this.$t('Machine.McuManagerPanel.ArtifactReady', { profile, size }).toString()
    }

    firmwareStateAlertType(device: McuManagerDevice): string {
        if (device.firmware_state?.already_matching) return 'success'
        if (device.firmware_state?.needs_build) return 'warning'
        if (device.firmware_state?.needs_flash) return 'info'

        return 'info'
    }

    firmwareStateText(device: McuManagerDevice): string {
        const state = device.firmware_state
        if (!state) return ''
        if (state.already_matching) {
            return this.$t('Machine.McuManagerPanel.FirmwareAlreadyMatching', {
                version: state.runtime_version ?? this.$t('Machine.McuManagerPanel.UnknownVersion'),
            }).toString()
        }
        if (state.needs_build) return this.$t('Machine.McuManagerPanel.FirmwareNeedsBuild').toString()
        if (state.needs_flash) {
            return this.$t('Machine.McuManagerPanel.FirmwareNeedsFlash', {
                runtime: state.runtime_version ?? this.$t('Machine.McuManagerPanel.UnknownVersion'),
                artifact: state.artifact_version ?? this.$t('Machine.McuManagerPanel.UnknownVersion'),
            }).toString()
        }
        if (state.artifact_ready) return this.$t('Machine.McuManagerPanel.FirmwareArtifactReady').toString()

        return this.$t('Machine.McuManagerPanel.FirmwareStateUnknown').toString()
    }

    isCartographer(device: McuManagerDevice): boolean {
        return device.vendor_firmware?.manager === 'cartographer'
    }

    isDfuDevice(device: McuManagerDevice): boolean {
        return (device.transport ?? '').toLowerCase() === 'dfu'
    }

    isCartographerUsb(device: McuManagerDevice): boolean {
        return this.isCartographer(device) && (device.transport ?? '').toLowerCase() === 'usb'
    }

    isCartographerCan(device: McuManagerDevice): boolean {
        return this.isCartographer(device) && (device.transport ?? '').toLowerCase() === 'can'
    }

    isCartographerPendingCan(device: McuManagerDevice): boolean {
        return this.isCartographer(device) && (device.transport ?? '').toLowerCase() === 'pending_can'
    }

    isCartographerDfu(device: McuManagerDevice): boolean {
        return this.isCartographer(device) && (device.transport ?? '').toLowerCase() === 'dfu'
    }

    isCartographerFlashing(device: McuManagerDevice): boolean {
        return (
            busyKey(this.busyAction, device.id, 'cartographer_usb_to_can') ||
            busyKey(this.busyAction, device.id, 'cartographer_flash') ||
            busyKey(this.busyAction, device.id, 'cartographer_dfu_flash')
        )
    }

    activeCartographerWorkflowSteps(
        device: McuManagerDevice
    ): Array<{ key: string; label: string; state: string }> {
        if (busyKey(this.busyAction, device.id, 'cartographer_usb_to_can') && this.isCartographerCan(device)) {
            return [{ key: 'usb_bootloader', label: 'Installing USB bootloader over CAN', state: 'running' }]
        }
        if (busyKey(this.busyAction, device.id, 'cartographer_usb_to_can') || this.isCartographerPendingCan(device)) {
            return this.cartographerWorkflowSteps(device)
        }
        if (busyKey(this.busyAction, device.id, 'cartographer_flash')) {
            return [{ key: 'flash', label: this.isCartographerUsb(device) ? 'Updating USB firmware' : 'Updating CAN firmware', state: 'running' }]
        }
        if (busyKey(this.busyAction, device.id, 'cartographer_dfu_flash')) {
            return [{ key: 'flash_dfu', label: 'Flashing firmware over DFU', state: 'running' }]
        }
        return []
    }

    activeStandardWorkflowSteps(device: McuManagerDevice): Array<{ key: string; label: string; state: string }> {
        if (busyKey(this.busyAction, device.id, 'build'))
            return this.operationWorkflowSteps(device) || this.standardBuildWorkflowSteps()
        if (busyKey(this.busyAction, device.id, 'flash'))
            return this.operationWorkflowSteps(device) || this.standardFlashWorkflowSteps(device)
        if (busyKey(this.busyAction, device.id, 'verify')) return this.standardVerifyWorkflowSteps()

        return []
    }

    operationWorkflowSteps(
        device: McuManagerDevice
    ): Array<{ key: string; label: string; state: string }> | null {
        const steps = device.last_operation?.steps ?? []
        if (!steps.length) return null

        return steps.map((step) => ({
            key: step.id ?? step.label ?? 'step',
            label: step.label ?? step.id ?? 'Step',
            state: this.operationStepState(step.status),
        }))
    }

    operationStepState(status?: string): string {
        if (status === 'done') return 'done'
        if (status === 'running') return 'running'
        if (status === 'failed') return 'failed'

        return 'pending'
    }

    standardBuildWorkflowSteps(): Array<{ key: string; label: string; state: string }> {
        return [
            {
                key: 'prepare',
                label: this.$t('Machine.McuManagerPanel.StepBuildPrepare').toString(),
                state: 'running',
            },
            {
                key: 'checkout',
                label: this.$t('Machine.McuManagerPanel.StepBuildCheckout').toString(),
                state: 'pending',
            },
            {
                key: 'config',
                label: this.$t('Machine.McuManagerPanel.StepBuildConfig').toString(),
                state: 'pending',
            },
            {
                key: 'compile',
                label: this.$t('Machine.McuManagerPanel.StepBuildCompile').toString(),
                state: 'pending',
            },
            {
                key: 'artifact',
                label: this.$t('Machine.McuManagerPanel.StepBuildArtifact').toString(),
                state: 'pending',
            },
        ]
    }

    standardFlashWorkflowSteps(device: McuManagerDevice): Array<{ key: string; label: string; state: string }> {
        if (this.isUsbCanBridgeProfile(device)) {
            return [
                {
                    key: 'stop_klipper',
                    label: this.$t('Machine.McuManagerPanel.StepFlashStopKlipper').toString(),
                    state: 'running',
                },
                {
                    key: 'enter_katapult',
                    label: this.$t('Machine.McuManagerPanel.StepFlashEnterKatapult').toString(),
                    state: 'pending',
                },
                {
                    key: 'wait_usb_katapult',
                    label: this.$t('Machine.McuManagerPanel.StepFlashWaitUsbKatapult').toString(),
                    state: 'pending',
                },
                {
                    key: 'flash_firmware',
                    label: this.$t('Machine.McuManagerPanel.StepFlashUsbKatapultFirmware').toString(),
                    state: 'pending',
                },
                {
                    key: 'verify_klipper',
                    label: this.$t('Machine.McuManagerPanel.StepFlashVerifyCanUuid').toString(),
                    state: 'pending',
                },
                {
                    key: 'start_klipper',
                    label: this.$t('Machine.McuManagerPanel.StepFlashStartKlipper').toString(),
                    state: 'pending',
                },
            ]
        }

        return [
            {
                key: 'stop_klipper',
                label: this.$t('Machine.McuManagerPanel.StepFlashStopKlipper').toString(),
                state: 'running',
            },
            {
                key: 'enter_katapult',
                label: this.$t('Machine.McuManagerPanel.StepFlashEnterKatapult').toString(),
                state: 'pending',
            },
            {
                key: 'verify_katapult',
                label: this.$t('Machine.McuManagerPanel.StepFlashVerifyKatapult').toString(),
                state: 'pending',
            },
            {
                key: 'flash_firmware',
                label: this.$t('Machine.McuManagerPanel.StepFlashFirmware').toString(),
                state: 'pending',
            },
            {
                key: 'verify_klipper',
                label: this.$t('Machine.McuManagerPanel.StepFlashVerifyKlipper').toString(),
                state: 'pending',
            },
            {
                key: 'start_klipper',
                label: this.$t('Machine.McuManagerPanel.StepFlashStartKlipper').toString(),
                state: 'pending',
            },
        ]
    }

    isUsbCanBridgeProfile(device: McuManagerDevice): boolean {
        return (
            (device.confirmed_profile ?? '').includes('usb_can_bridge') ||
            (device.confirmed_profile ?? '').includes('stm32h723_can')
        )
    }

    standardVerifyWorkflowSteps(): Array<{ key: string; label: string; state: string }> {
        return [
            {
                key: 'query',
                label: this.$t('Machine.McuManagerPanel.StepVerifyQuery').toString(),
                state: 'running',
            },
            {
                key: 'compare',
                label: this.$t('Machine.McuManagerPanel.StepVerifyCompare').toString(),
                state: 'pending',
            },
        ]
    }

    cartographerWorkflowSteps(device: McuManagerDevice): Array<{ key: string; label: string; state: string }> {
        const usb = this.isCartographerUsb(device)
        const can = this.isCartographerCan(device)
        const pendingCan = this.isCartographerPendingCan(device)
        const runningUsb = busyKey(this.busyAction, device.id, 'cartographer_usb_to_can')
        const runningFlash = busyKey(this.busyAction, device.id, 'cartographer_flash')

        return [
            {
                key: 'usb_deployer',
                label: this.$t('Machine.McuManagerPanel.CartographerStepUsbDeployer').toString(),
                state: can || pendingCan ? 'done' : runningUsb ? 'running' : usb ? 'active' : 'pending',
            },
            {
                key: 'reconnect_can',
                label: this.$t('Machine.McuManagerPanel.CartographerStepReconnectCan').toString(),
                state:
                    can || (pendingCan && device.canbus_uuid)
                        ? 'done'
                        : pendingCan
                          ? 'active'
                          : usb
                            ? 'pending'
                            : 'active',
            },
            {
                key: 'confirm_can',
                label: device.workflow?.matched_can_uuid || (can && device.confirmation_status === 'confirmed')
                    ? 'CAN UUID matched' : this.$t('Machine.McuManagerPanel.CartographerStepConfirmCan').toString(),
                state:
                    can && device.confirmation_status === 'confirmed'
                        ? 'done'
                        : pendingCan && device.canbus_uuid
                          ? 'done'
                          : can
                            ? 'active'
                            : 'pending',
            },
            {
                key: 'flash_can',
                label: this.$t('Machine.McuManagerPanel.CartographerStepFlashCan').toString(),
                state:
                    runningFlash || runningUsb
                        ? 'running'
                        : pendingCan && device.canbus_uuid
                          ? 'active'
                          : can && device.confirmation_status === 'confirmed'
                            ? 'active'
                            : 'pending',
            },
        ]
    }

    workflowStepIcon(state: string): string {
        if (state === 'done') return this.mdiCheckCircle
        if (state === 'running') return this.mdiProgressClock

        return this.mdiCheckboxBlankCircleOutline
    }

    workflowStepColor(state: string): string {
        if (state === 'done') return 'green'
        if (state === 'failed') return 'error'
        if (state === 'running' || state === 'active') return 'warning'

        return 'grey'
    }

    cartographerVersionOptions(device: McuManagerDevice): FirmwareVersionOption[] {
        return (device.vendor_firmware?.available_versions ?? []).flatMap((option) => {
            const version = option.version ?? ''
            const firmware = option.firmware ?? {}
            const variants: Array<'full' | 'lite'> = []
            if (firmware.full) variants.push('full')
            if (firmware.lite) variants.push('lite')

            return variants.map((flavour) => ({
                flavour,
                kind: 'cartographer',
                label:
                    flavour === 'lite'
                        ? this.$t('Machine.McuManagerPanel.CartographerFirmwareLiteLabel', { version }).toString()
                        : (option.label ?? `Cartographer ${version}`),
                value: this.cartographerFirmwareKey(version, flavour),
            }))
        })
    }

    cartographerFirmwareKey(version: string, flavour: 'full' | 'lite' = 'full'): string {
        return `${version}:${flavour}`
    }

    parseCartographerFirmwareKey(value: string): { version: string; flavour: 'full' | 'lite' } {
        const [version, rawFlavour] = value.split(':')

        return { version, flavour: rawFlavour === 'lite' ? 'lite' : 'full' }
    }

    setCartographerFirmwareKey(device: McuManagerDevice, value: string) {
        this.$set(this.selectedCartographerFirmwareKeys, device.id, value)
    }

    selectedCartographerVersion(device: McuManagerDevice): string {
        return this.selectedCartographerFirmware(device).version
    }

    selectedCartographerFlavour(device: McuManagerDevice): 'full' | 'lite' {
        return this.selectedCartographerFirmware(device).flavour
    }

    selectedCartographerFirmware(device: McuManagerDevice): { version: string; flavour: 'full' | 'lite' } {
        const selectedKey = this.selectedCartographerFirmwareKeys[device.id]
        if (selectedKey) return this.parseCartographerFirmwareKey(selectedKey)

        const version = device.vendor_firmware?.selected?.version ?? ''
        const flavour = this.cartographerOptionHasFlavour(device, version, 'full') ? 'full' : 'lite'

        return { version, flavour }
    }

    cartographerOptionHasFlavour(device: McuManagerDevice, version: string, flavour: 'full' | 'lite'): boolean {
        const option = device.vendor_firmware?.available_versions?.find((item) => item.version === version)

        return !!option?.firmware?.[flavour]
    }

    canFlashDevice(device: McuManagerDevice): boolean {
        if (this.isCartographer(device)) {
            if (this.isCartographerUsb(device)) return false

            return !!device.actions?.vendor_flash_ready && !!this.selectedCartographerVersion(device)
        }

        return !!device.actions?.can_flash
    }

    async flashDevice(device: McuManagerDevice) {
        if (this.isCartographer(device)) {
            await this.runRequest('cartographer_flash', device, {
                firmware_version: this.selectedCartographerVersion(device),
                flavour: this.selectedCartographerFlavour(device),
            })
            return
        }

        await this.runDeviceAction('flash', device)
    }

    async updateCartographerUsbFirmware(device: McuManagerDevice) {
        await this.runRequest('cartographer_flash', device, {
            firmware_version: this.selectedCartographerVersion(device),
            flavour: this.selectedCartographerFlavour(device),
        })
    }

    async switchCartographerUsbToCan(device: McuManagerDevice) {
        await this.runRequest('cartographer_usb_to_can', device, {
            phase: 'deploy_katapult',
            device_serial: device.serial,
        })
    }

    async resumeCartographerUsbDeployer(device: McuManagerDevice) {
        if (!device.workflow?.conversion_id || !device.workflow.usb_recovery_available) return
        await this.runRequest('cartographer_usb_to_can', device, {
            phase: 'resume_deployer', conversion_id: device.workflow.conversion_id,
        })
    }

    async flashCartographerUsbToCanFirmware(device: McuManagerDevice) {
        if (!device.workflow?.conversion_id || !device.canbus_uuid) return
        await this.runRequest('cartographer_usb_to_can', device, {
            phase: 'flash_can',
            conversion_id: device.workflow.conversion_id,
            canbus_uuid: device.canbus_uuid,
            firmware_version: this.selectedCartographerVersion(device),
            flavour: this.selectedCartographerFlavour(device),
        })
    }

    cartographerDfuVersion(device: McuManagerDevice, targetProtocol: 'USB' | 'CAN'): string {
        return device.vendor_firmware?.dfu_available_versions?.[targetProtocol]?.[0]?.version ?? ''
    }

    cartographerCanToUsbVersion(device: McuManagerDevice): string {
        const available = device.vendor_firmware?.can_to_usb?.available_versions ?? []
        const selected = this.selectedCartographerVersion(device)
        const exact = available.find((option) => option.version === selected)

        return exact?.version ?? available[0]?.version ?? ''
    }

    async flashCartographerCanToUsb(device: McuManagerDevice) {
        const version = this.cartographerCanToUsbVersion(device)
        await this.runRequest('cartographer_usb_to_can', device, {
            firmware_version: version,
            flavour: 'full',
            phase: 'deploy_usb',
            canbus_uuid: device.canbus_uuid,
        })
    }

    async flashCartographerDfu(device: McuManagerDevice, targetProtocol: 'USB' | 'CAN') {
        const version = this.cartographerDfuVersion(device, targetProtocol)
        const revision = this.cartographerRevision(device)
        if (!version || !['v2', 'v3', 'v4.0', 'v4.1', 'v4.2', 'c36'].includes(revision)) {
            this.errorMessage = 'Select the exact Cartographer revision and firmware before flashing.'
            return
        }
        await this.runRequest('cartographer_dfu_flash', device, {
            firmware_version: version,
            target_protocol: targetProtocol,
            probe_version: revision === 'c36' ? 'c36' : ['v2', 'v3'].includes(revision) ? 'v3' : 'v4',
            hardware_revision: revision,
            flavour: 'full',
        })
    }

    refresh(checkUpdates = false): Promise<void> {
        if (this.refreshPromise) return this.refreshPromise

        this.refreshPromise = this.performRefresh(checkUpdates)
        return this.refreshPromise
    }

    async performRefresh(checkUpdates = false) {
        this.loading = true
        this.startScanProgress()

        try {
            const path = '/machine/mcu-manager/status' + (checkUpdates ? '?refresh_repositories=true' : '')
            const status = await this.fetchApi<McuManagerStatus>(path)
            this.lastDiscoveryAt = Date.now()
            if (!checkUpdates) this.wizardScanned = false
            this.status = status
            await this.refreshAldisStatus()
            this.errorMessage = ''
            this.selectedFirmwareRef = status.firmware_source?.ref ?? this.selectedFirmwareRef
            this.syncSelectedCartographerVersions()
            // A refresh triggered by a completed operation must not await its own poll.
            if (!this.operationRefreshPromise) await this.restoreCachedOperation()
        } catch (error) {
            this.errorMessage = this.formatError(error)
        } finally {
            this.loading = false
            this.loaded = true
            this.refreshPromise = null
            this.stopScanProgress()
        }
    }

    async refreshAldisStatus() {
        try {
            const extensions = await this.mcuListAgents()
            if (!extensions.agents.some((agent) => agent.name === 'aldis')) {
                this.aldisConnected = false
                this.aldisMcus = []
                this.aldisHostVersion = ''
                this.aldisMessage = 'Aldis agent is not connected.'
                this.aldisBlocker = this.aldisMessage
                if (this.aldisRunning) this.aldisTimer = window.setTimeout(() => this.refreshAldisStatus(), 5000)
                return
            }
            const result = await this.mcuAgentRequest({
                agent: 'aldis', method: 'status', arguments: null,
            }) as { api_version?: number; host?: { software_version?: string }; mcus?: Array<{ name: string; state: string; message?: string; actions?: string[] }>; blocker?: { message?: string } | null; run?: { run_id?: string; state?: string; messages?: Array<{ message?: string; mcu?: string | null; phase?: string }>; result?: Record<string, unknown> | null } | null }
            if (result.api_version !== 1 || !Array.isArray(result.mcus)) {
                this.aldisConnected = false
                this.aldisMcus = []
                this.aldisHostVersion = ''
                this.aldisMessage = 'Aldis returned an unsupported API version or invalid status.'
                this.aldisBlocker = this.aldisMessage
                return
            }
            const reportedMcus = result.mcus.filter((mcu) => mcu && typeof mcu.name === 'string' && typeof mcu.state === 'string')
            this.aldisConnected = true
            if (reportedMcus.length || result.run?.state !== 'running') this.aldisMcus = reportedMcus
            this.aldisHostVersion = result.host?.software_version || ''
            this.aldisBlocker = result.blocker?.message || ''
            this.aldisRunning = result.run?.state === 'running'
            const previousRunId = this.aldisRunId
            this.aldisRunId = result.run?.run_id || ''
            if (previousRunId !== this.aldisRunId) this.aldisDetailedLog = ''
            this.aldisRunResult = result.run?.result || null
            this.aldisRunEvents = result.run?.messages || []
            this.aldisRunMessages = (result.run?.messages || []).map((item) => `${item.mcu ? `${item.mcu}: ` : ''}${item.message || ''}`)
            const runId = this.aldisRunId
            if (/^\d{1,20}$/.test(runId)) {
                try {
                    const log = await connection.json<{ content: string }>(`/machine/mcu-manager/aldis_log?run_id=${runId}`)
                    if (this.aldisRunId === runId && log.content) this.aldisDetailedLog = log.content
                } catch (_error) { /* The log can be unavailable while the run starts. */ }
            }
            if (this.aldisRunning && !['aldis', 'bulk'].includes(this.operationKind)) this.openOperation('Aldis', 'aldis')
            if (this.operationKind === 'aldis' && result.run) {
                this.operationRunning = this.aldisRunning
                this.operationPhase = this.aldisRunning ? 'Updating' : 'Finished'
                this.operationError = result.run.result?.outcome === 'failed' ? 'Aldis reported a failed update. See the per-device results and log.' : ''
            }
            this.aldisMessage = this.aldisBlocker
            if (this.aldisTimer !== null) window.clearTimeout(this.aldisTimer)
            this.aldisTimer = this.aldisRunning ? window.setTimeout(() => this.refreshAldisStatus(), 2000) : null
        } catch (error) {
            this.aldisConnected = false
            this.aldisMcus = []
            this.aldisHostVersion = ''
            this.aldisMessage = `Aldis status unavailable: ${this.formatError(error)}`
            this.aldisBlocker = this.aldisMessage
            if (this.aldisRunning) this.aldisTimer = window.setTimeout(() => this.refreshAldisStatus(), 5000)
        }
    }

    aldisDevice(device: McuManagerDevice) {
        const normalize = (value: string) => value.trim().toLowerCase().replace(/^mcu\s+/, '')
        const name = normalize(String(device.name || device.id))
        return this.aldisMcus.find((mcu) => normalize(mcu.name) === name)
    }

    aldisCanUpdate(device: McuManagerDevice): boolean {
        if (device.transport === 'linux' && !this.aldisConnected) return false
        const mcu = this.aldisDevice(device)
        return !device.actions?.manual_flash_only && !this.hasSeparateFirmware(device) && !this.isCartographer(device) && !device.actions?.vendor_managed && !this.aldisBlocker && mcu?.state === 'update_available' && Array.isArray(mcu.actions) && mcu.actions.includes('update')
    }

    aldisFirmwareNewer(device: McuManagerDevice): boolean {
        if (device.transport === 'linux' && !this.aldisConnected) return false
        const mcu = this.aldisDevice(device)
        return !device.actions?.manual_flash_only && !this.hasSeparateFirmware(device) && !this.isCartographer(device) && !device.actions?.vendor_managed && mcu?.state === 'current' &&
            typeof mcu.message === 'string' && mcu.message.includes('newer than')
    }

    aldisCanDowngrade(device: McuManagerDevice): boolean {
        return this.aldisFirmwareNewer(device) && !!this.aldisHostVersion && !this.aldisBlocker
    }

    async downgradeWithAldis(device: McuManagerDevice) {
        if (this.busy || this.aldisRunning || this.printerIsPrinting || !this.aldisCanDowngrade(device)) return
        const mcu = this.aldisDevice(device)
        if (!mcu) return
        this.singleUpdateKind = 'downgrade'
        this.singleUpdateDeviceId = device.id
        this.singleUpdateDeviceName = mcu.name
        this.singleUpdateProfileId = ''
        this.singleUpdateProfileName = ''
        this.singleUpdateSettings = []
        this.singleUpdateTarget = this.aldisHostVersion
        this.singleUpdateConfirmed = false
        this.updateReviewOpen = true
    }

    get currentHostVersion(): string { return this.aldisHostVersion || connection.state.hostVersion }
    hasSeparateFirmware(device: McuManagerDevice): boolean {
        const profile = this.status?.profile_catalog?.find(item => item.id === device.confirmed_profile)
        return !!device.actions?.separate_firmware || profile?.category === 'adapter' || profile?.category === 'vendor'
    }
    canUpdateLegacy(device: McuManagerDevice): boolean {
        if (device.transport === 'linux') return false
        const target = this.currentHostVersion
        return !device.actions?.manual_flash_only && !this.hasSeparateFirmware(device) && this.hardwareConfirmed(device) && !!device.firmware_version && !!target && device.firmware_version !== target &&
            (this.aldisDevice(device)?.state !== 'current' || this.aldisFirmwareNewer(device)) &&
            !!device.actions?.can_build && !!device.actions?.can_flash && !device.actions?.vendor_managed && !this.isCartographer(device) && !this.isDfuDevice(device)
    }

    aldisSupportLabel(device: McuManagerDevice): string {
        if (device.transport === 'linux') {
            if (!this.aldisConnected) return 'Linux MCU update requires Aldis'
            return this.aldisSupported(device) ? 'Aldis supported' : this.aldisDevice(device)?.message || 'Linux MCU not identified by Aldis'
        }
        if (this.isCartographer(device)) return 'Vendor firmware · Cartographer'
        if (this.hasSeparateFirmware(device)) return 'Separate firmware · Not included in Update all'
        if (device.actions?.manual_flash_only) return 'Manual flashing required · See board documentation'
        if (!this.aldisConnected) return 'Aldis unavailable · Profile updater'
        const mcu = this.aldisDevice(device)
        return mcu && ['current', 'update_available'].includes(mcu.state) ? 'Aldis supported' : 'Aldis unsupported · Profile updater'
    }
    aldisSupported(device: McuManagerDevice): boolean { return this.aldisConnected && !device.actions?.manual_flash_only && !this.isCartographer(device) && ['current', 'update_available'].includes(this.aldisDevice(device)?.state || '') }
    hardwareConfirmed(device: McuManagerDevice): boolean { return device.confirmed_by_user === true && !!device.confirmed_profile && this.selectedHardwareProfile(device) === device.confirmed_profile && (!this.isCartographer(device) || (!!device.vendor_firmware?.hardware?.confirmed_revision && this.cartographerRevision(device) === device.vendor_firmware.hardware.confirmed_revision)) }
    firmwareDirection(current: string, target: string): number {
        const parse = (value: string) => /^v?(\d+)\.(\d+)\.(\d+)(?:-(\d+))?(?:-g[a-f0-9]+)?(?:-dirty)?$/i.exec(value)
        const a = parse(current), b = parse(target)
        if (!a || !b) return 0
        for (let i = 1; i <= 4; i++) { const delta = Number(b[i] || 0) - Number(a[i] || 0); if (delta) return Math.sign(delta) }
        return 0
    }
    deviceNeedsDowngrade(device: McuManagerDevice): boolean { return this.aldisFirmwareNewer(device) || this.firmwareDirection(device.firmware_version || '', this.currentHostVersion) < 0 }
    get bulkUpdateCandidates(): McuManagerDevice[] {
        return this.devices.filter(device => {
            const aldis = this.aldisCanUpdate(device) || this.aldisCanDowngrade(device)
            if (device.transport === 'linux') return device.serial === '/tmp/klipper_host_mcu' && aldis
            return this.hardwareConfirmed(device) && (aldis || this.canUpdateLegacy(device))
        })
    }
    get bulkActionLabel(): string {
        const rows = this.bulkUpdateCandidates
        const downgrades = rows.filter(device => this.deviceNeedsDowngrade(device)).length
        return rows.length && downgrades === rows.length ? 'Downgrade all eligible MCU' : downgrades ? 'Update / downgrade eligible MCU' : 'Update all eligible MCU'
    }
    get bulkHasDowngrade(): boolean { return this.bulkUpdateCandidates.some(device => this.deviceNeedsDowngrade(device)) }
    get bulkReviewDowngrade(): boolean { return this.bulkPlanRows.some(row => row.allow_downgrade || this.firmwareDirection(row.version, row.target_version) < 0) }

    async updateLegacy(device: McuManagerDevice) {
        if (this.busy || this.aldisRunning || this.printerIsPrinting || !this.canUpdateLegacy(device)) return
        const profile = this.status?.profile_catalog?.find((item) => item.id === device.confirmed_profile)
        if (!profile) return
        this.singleUpdatePlanToken = ''
        this.singleUpdateSourceCommit = ''
        const target = this.currentHostVersion || 'current host version'
        this.busy = true
        this.errorMessage = ''
        try {
            // Obtain the immutable server plan before the user's single review.
            const plan = await this.fetchApi<{ status?: string; confirmation_token?: string; source_commit?: string }>(
                '/machine/mcu-manager/update_legacy', {
                    method: 'POST', headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ device_id: device.id, firmware_ref: 'current' }),
                }, true)
            if (plan.status !== 'confirmation_required' || !plan.confirmation_token || !/^[a-f0-9]{40}$/i.test(plan.source_commit || ''))
                throw new Error('A matching backend flash plan is required. Update the backend and review again.')
            const current = this.devices.find((item) => item.id === device.id)
            const currentProfile = current && this.selectedCatalogProfile(current)
            if (!current || !this.canUpdateLegacy(current) || current.confirmed_profile !== profile.id ||
                (this.currentHostVersion || 'current host version') !== target ||
                JSON.stringify(currentProfile?.settings) !== JSON.stringify(profile.settings))
                throw new Error('Device or update settings changed. Review the update again.')
            this.singleUpdateKind = 'legacy'
            this.singleUpdateDeviceId = device.id
            this.singleUpdateDeviceName = device.name || device.id
            this.singleUpdateProfileId = device.confirmed_profile || ''
            this.singleUpdateProfileName = profile.name || this.singleUpdateProfileId
            this.singleUpdateSettings = this.profileSettingsRows(profile.settings?.klipper)
            this.singleUpdateTarget = target
            this.singleUpdatePlanToken = plan.confirmation_token
            this.singleUpdateSourceCommit = plan.source_commit || ''
            this.singleUpdateConfirmed = false
            this.updateReviewOpen = true
        } catch (error) {
            this.errorMessage = this.formatError(error)
        } finally { this.busy = false }
    }

    basicHardwareName(device: McuManagerDevice): string {
        if (device.transport === 'linux') return ['Linux host MCU', ...(device.host_accelerometers || [])].join(' · ')
        if (this.isDfuDevice(device)) return device.name || 'DFU device'
        if (!device.confirmed_by_user || !device.confirmed_profile) {
            return this.isCartographer(device) ? 'Cartographer · Select correct hardware' : 'Select correct hardware'
        }
        return this.status?.profile_catalog?.find(profile => profile.id === device.confirmed_profile)?.name || device.confirmed_profile
    }

    basicVersionText(device: McuManagerDevice): string {
        const current = device.firmware_version || 'Unknown version'
        if (this.isCartographer(device) || /^cartographer\b/i.test(current)) {
            const target = device.vendor_firmware?.update_version
            return target ? `${current} → ${target}` : current
        }
        const mcu = this.aldisDevice(device)
        if ((mcu?.state === 'update_available' || this.canUpdateLegacy(device)) && this.currentHostVersion && current !== this.currentHostVersion) return `${current} → ${this.currentHostVersion}`
        if (this.aldisFirmwareNewer(device) && this.aldisHostVersion) return `${current} → ${this.aldisHostVersion}`
        return current
    }

    get aldisUpdateCandidates(): McuManagerDevice[] {
        return this.devices.filter((device) => this.aldisCanUpdate(device))
    }

    async openBulkReview() {
        if (this.busy || this.aldisRunning || this.printerIsPrinting || !this.bulkUpdateCandidates.length) return
        this.busy = true
        this.bulkPreparation = 'checking'
        this.bulkPlanToken = ''
        try {
            const ids = this.bulkUpdateCandidates.map(device => device.id)
            const plan = await this.fetchApi<{ status: string; confirmation_token?: string; devices?: BulkUpdateTarget[] }>('/machine/mcu-manager/update_all', {
                method: 'POST', body: JSON.stringify({ devices_json: JSON.stringify(ids) }),
            }, true)
            if (plan.status !== 'confirmation_required' || !plan.confirmation_token || !plan.devices?.length) throw new Error('A confirmed bulk update plan is required. Refresh devices and review again.')
            this.bulkPlanToken = plan.confirmation_token
            this.bulkPlanRows = plan.devices
            this.pendingUpdateIds = ids
            this.pendingUpdateNames = plan.devices.map(row => row.id)
            this.updateAllConfirmed = false
            this.bulkReviewOpen = true
        } catch (error) { this.errorMessage = this.formatError(error) }
        finally { this.busy = false; this.bulkPreparation = '' }
    }

    async updateAllWithAldis() {
        if (!this.bulkReviewOpen || !this.updateAllConfirmed || this.busy || this.aldisRunning || this.printerIsPrinting) return
        const allowed = new Set(this.bulkUpdateCandidates.map(device => device.id))
        const ids = this.pendingUpdateIds.slice()
        if (!this.bulkPlanToken || !ids.length || ids.some(id => !allowed.has(id))) {
            this.bulkReviewOpen = false
            this.aldisMessage = 'Device eligibility changed. Check devices again before updating.'
            return
        }
        const token = this.bulkPlanToken
        this.bulkPlanToken = ''
        this.bulkReviewOpen = false
        this.busy = true
        this.bulkPreparation = 'starting'
        try {
            const result = await this.fetchApi<{ job_id?: string }>('/machine/mcu-manager/update_all', {
                method: 'POST', body: JSON.stringify({ devices_json: JSON.stringify(ids), confirmation_token: token }),
            })
            this.bulkPlanToken = ''
            if (!result.job_id) throw new Error('The bulk update was not queued')
            this.openOperation(ids.join(', '), 'bulk')
            this.operationJobId = result.job_id
            this.serverJobActive = true
            this.busy = false
            this.bulkPreparation = ''
            this.startProgressRefresh()
            await this.refreshOperation()
        } catch (error) {
            this.busy = false
            this.bulkPreparation = ''
            this.errorMessage = `Bulk update failed: ${this.formatError(error)}`
            this.operationRunning = false
            this.operationError = this.errorMessage
        }
    }

    async updateWithAldis(device: McuManagerDevice) {
        if (this.busy || this.aldisRunning || this.printerIsPrinting || !this.aldisCanUpdate(device)) return
        const mcu = this.aldisDevice(device)
        if (!mcu) return
        this.singleUpdateKind = 'aldis'
        this.singleUpdateDeviceId = device.id
        this.singleUpdateDeviceName = mcu.name
        this.singleUpdateProfileId = ''
        this.singleUpdateProfileName = ''
        this.singleUpdateSettings = []
        this.singleUpdateTarget = this.currentHostVersion || 'current host version'
        this.singleUpdateConfirmed = false
        this.updateReviewOpen = true
    }

    async confirmSingleUpdate() {
        if (!this.updateReviewOpen || !this.singleUpdateConfirmed || this.busy || this.aldisRunning || this.printerIsPrinting) return
        if (this.singleUpdateKind === 'downgrade') {
            this.busy = true
            try { await this.refreshAldisStatus() } finally { this.busy = false }
            if (!this.updateReviewOpen || !this.singleUpdateConfirmed || this.aldisRunning || this.printerIsPrinting) return
        }
        const device = this.devices.find((item) => item.id === this.singleUpdateDeviceId)
        if (!device || (this.singleUpdateKind === 'legacy' && (!this.canUpdateLegacy(device) || device.confirmed_profile !== this.singleUpdateProfileId)) ||
            (this.singleUpdateKind === 'aldis' && !this.aldisCanUpdate(device)) ||
            (this.singleUpdateKind === 'downgrade' && !this.aldisCanDowngrade(device)) ||
            (this.currentHostVersion || 'current host version') !== this.singleUpdateTarget) {
            this.updateReviewOpen = false
            this.errorMessage = 'Device or update settings changed. Check devices again before updating.'
            return
        }
        if (this.singleUpdateKind === 'legacy') {
            const profile = this.status?.profile_catalog?.find((item) => item.id === this.singleUpdateProfileId)
            if (!this.singleUpdatePlanToken || !profile || JSON.stringify(this.profileSettingsRows(profile.settings?.klipper)) !== JSON.stringify(this.singleUpdateSettings)) {
                this.updateReviewOpen = false
                this.errorMessage = 'Profile settings changed. Review the update again.'
                return
            }
            this.updateReviewOpen = false
            const token = this.singleUpdatePlanToken
            this.singleUpdatePlanToken = ''
            await this.runRequest('update_legacy', device, { firmware_ref: 'current', confirmation_token: token })
            return
        }
        const mcu = this.aldisDevice(device)
        if (!mcu || mcu.name !== this.singleUpdateDeviceName) return
        this.updateReviewOpen = false
        this.aldisRunning = true
        this.aldisRunMessages = []
        this.aldisRunEvents = []
        this.openOperation(mcu.name, 'aldis')
        try {
            await this.mcuAgentRequest({
                agent: 'aldis', method: 'update', arguments: this.singleUpdateKind === 'downgrade' ? { mcus: [mcu.name], allow_downgrade: true } : { mcus: [mcu.name] },
            })
            await this.refreshAldisStatus()
        } catch (error) {
            this.aldisRunning = false
            this.aldisMessage = `Aldis update failed: ${this.formatError(error)}`
            this.operationRunning = false
            this.operationError = this.aldisMessage
        }
    }

    startScanProgress() {
        this.stopScanProgress()
        this.scanPhaseIndex = 0
        this.scanPhaseTimer = window.setInterval(() => {
            if (this.scanPhaseIndex < 4) this.scanPhaseIndex += 1
        }, 650)
    }

    stopScanProgress() {
        if (this.scanPhaseTimer !== null) window.clearInterval(this.scanPhaseTimer)
        this.scanPhaseTimer = null
    }

    async confirmDevice(device: McuManagerDevice) {
        const profileId = this.selectedHardwareProfile(device)
        if (!profileId) return

        if (!this.canConfirmHardwareProfile(device)) return
        await this.runRequest('confirm', device, { profile_id: profileId,
            ...(this.usesCartographerFirmware(device) ? { cartographer_revision: this.cartographerRevision(device) } : {}) })
    }

    async switchFirmwareRef() {
        if (connection.hostBlocked || this.busy || this.aldisRunning) return
        const targetRef = this.selectedFirmwareRef
        const option = this.versionOptions.find((item) => item.value === targetRef)
        const channels: Record<string, string> = { klipper: 'Klipper (master)', kalico: 'Kalico (main)', 'kalico-bleeding-edge-v2': 'Kalico bleeding-edge-v2 (experimental)' }
        const label = targetRef.startsWith('channel:') ? channels[targetRef.slice(8)] || targetRef : targetRef === 'latest' ? 'Latest version of the tracking branch' : option?.label ?? targetRef
        let comparisonText: string
        let expectedCurrent: string
        let expectedSelected: string
        let confirmationToken: string
        let hostDowngrade = false
        try {
            const preview = await this.fetchApi<{ status?: string; message?: string; confirmation_token?: string; comparison?: { current: string; selected: string; removed: { count: number; commits: string[] }; added: { count: number; commits: string[] } } }>(
                '/machine/mcu-manager/compare_firmware_ref',
                { body: JSON.stringify({ firmware_ref: targetRef }), headers: { 'Content-Type': 'application/json' }, method: 'POST', signal: AbortSignal.timeout(120000) }
            )
            if (!preview.comparison || preview.status === 'blocked' || !preview.confirmation_token) throw new Error(preview.message || 'Could not prepare a confirmed host version plan.')
            expectedCurrent = preview.comparison.current
            expectedSelected = preview.comparison.selected
            confirmationToken = preview.confirmation_token
            hostDowngrade = preview.comparison.removed.count > 0 && preview.comparison.added.count === 0
            const describeChanges = (title: string, changes: { count: number; commits: string[] }) =>
                `${title} (${changes.count}):\n${changes.commits.join('\n') || 'None'}${changes.count > changes.commits.length ? '\n… additional commits not shown' : ''}`
            comparisonText = `${describeChanges('Changes removed', preview.comparison.removed)}\n\n${describeChanges('Changes added', preview.comparison.added)}`
        } catch (error) {
            this.errorMessage = this.formatError(error)
            return
        }
        const confirmed = await this.confirmAction(
            `${hostDowngrade ? 'Downgrade' : 'Switch'} the Klipper/Kalico host to ${label}?\n\n${comparisonText}\n\nKlipper will stop and restart. The previous Git revision is backed up. This changes the host source only: MCU firmware is not flashed. After the host restarts, review Downgrade all in Devices to align newer MCU firmware. Configuration changes or matching MCU firmware may be required. Local untracked add-ons are preserved, but compatibility is not guaranteed. Conflicting source changes block this operation.\n\n${targetRef.startsWith('channel:') || targetRef.startsWith('host-commit:') ? 'Official project/branch selection also changes origin and installs host Python requirements. Printer configuration is backed up but is not automatically converted. Check Moonraker updater status after changing project. Bleeding-edge-v2 is experimental.' : targetRef === 'latest' ? 'The tracking branch is updated by fast-forward only; divergent local changes are never overwritten.' : 'On a supported tracking branch, Update can advance this revision again. History keeps the previous revision for rollback.'}`,
            { title: hostDowngrade ? 'Confirm host downgrade' : 'Review host version change', fields: [{ label: 'Current commit', value: expectedCurrent }, { label: 'Target', value: label }, { label: 'Target commit', value: expectedSelected }] }
        )
        if (!confirmed || connection.hostBlocked || this.busy || this.aldisRunning) return

        this.openOperation('Klipper / Kalico host', 'host')
        this.busy = true
        this.busyAction = 'firmware:switch'
        this.errorMessage = ''
        let backgroundJobStarted = false

        try {
            const result = await this.fetchApi<{ job_id?: string; status?: string; message?: string }>(
                '/machine/mcu-manager/switch_firmware_ref',
                {
                    body: JSON.stringify({
                        firmware_ref: targetRef,
                        expected_current: expectedCurrent,
                        expected_selected: expectedSelected,
                        confirmation_token: confirmationToken,
                    }),
                    headers: { 'Content-Type': 'application/json' },
                    method: 'POST',
                }
            )
            if (result.status === 'blocked')
                throw new Error(result.message || this.$t('Machine.McuManagerPanel.RequestFailed').toString())
            if (result.job_id) {
                backgroundJobStarted = true
                this.operationJobId = result.job_id
                this.serverJobActive = true
                this.busy = false
                this.startProgressRefresh()
                await this.refreshOperation()
                return
            }

            this.mcuToast('success',
                this.$t('Machine.McuManagerPanel.FirmwareVersionSwitched', { version: escapeToast(label) }).toString()
            )
            await this.refresh()
        } catch (error) {
            this.errorMessage = this.formatError(error)
            this.operationError = this.errorMessage
            this.operationRunning = false
        } finally {
            if (!backgroundJobStarted) {
                this.busy = false
                this.busyAction = ''
            }
        }
    }

    async cancelCartographerConversion(direction: 'usb_to_can' | 'can_to_usb', conversionId: string) {
        const warning = 'Cancel this conversion? Only the saved state will be deleted. The probe bootloader may already have changed. To continue, identify the probe and its current bootloader, then use the appropriate recovery or initial installation workflow; do not assume the previous firmware is still installed.'
        if (!window.confirm(warning)) return
        this.busy = true
        try {
            await this.fetchApi('/machine/mcu-manager/cartographer_cancel_conversion', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ direction, conversion_id: conversionId }),
            })
            await this.refresh()
            window.alert('Saved conversion removed. The bootloader may have changed. Identify the probe and its current bootloader before using the appropriate recovery or initial installation workflow.')
        } catch (error) {
            this.errorMessage = this.formatError(error)
        } finally { this.busy = false }
    }

    async runDeviceAction(action: 'build' | 'flash' | 'verify', device: McuManagerDevice) {
        await this.runRequest(action, device, { firmware_ref: this.selectedFirmwareRef })
    }

    async runRequest(
        action:
            | 'confirm'
            | 'build'
            | 'flash'
            | 'update_legacy'
            | 'verify'
            | 'cartographer_flash'
            | 'cartographer_usb_to_can'
            | 'cartographer_dfu_flash'
            | 'dfu_flash',
        device: McuManagerDevice,
        extra: Record<string, unknown> = {}
    ) {
        let backgroundJobStarted = false
        const tracksOperation = ['build', 'flash', 'update_legacy', 'dfu_flash', 'cartographer_flash', 'cartographer_dfu_flash', 'cartographer_usb_to_can'].includes(action)
        this.busy = true
        this.busyAction = `${device.id}:${action}`
        this.errorMessage = ''

        try {
            const result = await this.fetchApi<{
                build?: { build_log?: string; error?: string; status?: string }
                flash?: { error?: string; flash_log?: string; status?: string }
                job_id?: string
                status?: string
            }>(`/machine/mcu-manager/${action}`, {
                body: JSON.stringify({
                    device_id: device.id,
                    ...extra,
                }),
                headers: { 'Content-Type': 'application/json' },
                method: 'POST',
            })
            if (result.status === 'cancelled') return
            if (result.job_id) {
                if (tracksOperation) this.openOperation(device.name || device.id, 'manager')
                backgroundJobStarted = true
                if (action === 'dfu_flash' && extra.firmware_kind === 'katapult' && this.wizardProfileId === extra.profile_id) {
                    this.wizardKatapultJobId = result.job_id
                    this.wizardResumeJobId = result.job_id
                }
                this.operationJobId = result.job_id
                this.serverJobActive = true
                this.busy = false
                this.startProgressRefresh()
                await this.refreshOperation()
                return
            }

            const operation = result.flash ?? result.build
            const operationStatus = operation?.status ?? result.status
            if (operationStatus === 'failed') {
                const logPath = result.flash?.flash_log ?? result.build?.build_log
                const log = logPath ? ` ${this.$t('Machine.McuManagerPanel.LogFile').toString()}: ${logPath}` : ''
                await this.refresh()
                throw new Error(
                    `${operation?.error ?? this.$t('Machine.McuManagerPanel.RequestFailed').toString()}.${log}`
                )
            }
            if (action === 'cartographer_usb_to_can' && result.status === 'awaiting_can_reconnect') {
                this.mcuToast('info', this.$t('Machine.McuManagerPanel.CartographerReconnectCan').toString())
            }
            await this.refresh()
        } catch (error) {
            const message = this.formatError(error)
            await this.refresh()
            this.errorMessage = message
            if (tracksOperation) this.operationError = message
        } finally {
            if (!backgroundJobStarted) {
                this.busy = false
                if (!this.serverJobActive) {
                    this.busyAction = ''
                    this.stopProgressRefresh()
                }
            }
        }
    }

    startProgressRefresh() {
        this.stopProgressRefresh()
        this.progressRefreshTimer = window.setInterval(() => {
            this.refreshOperation()
        }, 2000)
    }

    async restoreCachedOperation() {
        const initialRestore = !this.initialOperationRestored
        this.restoringOperation = true
        try { await this.refreshOperation() } finally { this.restoringOperation = false }
        if (initialRestore && !this.operationRunning && !this.operationRecoveryRequired) {
            this.dismissedOperationId = this.activeOperationId
            this.operationOpen = false
        }
        this.initialOperationRestored = true
        if (this.serverJobActive) this.startProgressRefresh()
    }

    refreshOperation(): Promise<void> {
        if (this.operationRefreshPromise) return this.operationRefreshPromise
        this.operationRefreshPromise = this.performOperationRefresh()
        return this.operationRefreshPromise
    }

    async performOperationRefresh() {
        const requestedJob = this.operationJobId
        try {
            const snapshot = await this.fetchApi<McuManagerOperationStatus>(
                '/machine/mcu-manager/operation'
            )
            if (requestedJob !== this.operationJobId && this.serverJobActive) return
            const job = snapshot.job
            this.latestJob = job || null
            this.latestOperation = snapshot.operation || null
            if (!job && !this.operationKind && this.aldisRunId && this.aldisRunResult) {
                this.openOperation('Aldis', 'aldis')
                this.operationRunning = this.aldisRunning
                this.operationPhase = this.aldisRunning ? 'Updating' : 'Finished'
                this.operationError = this.aldisRunResult.outcome === 'failed' ? 'Aldis reported a failed update. See the per-device results and log.' : ''
            }
            this.operationRecoveryRequired = job?.status === 'interrupted'
            this.recoveryJobId = this.operationRecoveryRequired ? (job?.job_id || '') : ''
            const active = ['queued', 'running'].includes(job?.status ?? '')
            if (verifiedKatapultResult(job, { jobId: this.wizardKatapultJobId, profileId: this.wizardProfileId, target: this.wizardTarget }) && !this.wizardKatapultFlashed) {
                this.wizardKatapultFlashed = true
                this.continueWizardAfterKatapult()
            }

            if (job && (active || this.operationKind !== 'aldis') && ['switch_firmware_ref', 'bulk_update', 'legacy_update', 'build', 'flash', 'dfu_flash', 'cartographer_flash', 'cartographer_dfu_flash', 'cartographer_usb_to_can'].includes(job.action || '') && (active || !this.operationJobId || this.operationJobId === job.job_id)) {
                if (this.operationJobId !== job.job_id) {
                    this.openOperation(job.device_id || (job.action === 'bulk_update' ? 'Update All' : 'Klipper / Kalico host'), job.action === 'bulk_update' ? 'bulk' : 'manager')
                    this.operationJobId = job.job_id || ''
                }
                this.operationRunning = active
                this.operationPhase = job.phase || job.status || 'Preparing'
                this.operationError = job.error || ''
                if (job.action === 'bulk_update' && job.bulk_log) this.operationFlashLog = job.bulk_log
                if (job.action === 'switch_firmware_ref' && !active && isRecord(job.result)) {
                    const host = job.result.host
                    if (isRecord(host)) {
                        this.operationBuildLog = `Host version: ${host.version || 'unknown'}\nPrinter state: ${host.state || 'unknown'}\n${host.message || ''}`
                        if (host.state !== 'ready') this.operationWarning = 'Host version was verified, but the printer is not ready. Check the printer state before continuing.'
                    }
                }
                const op = snapshot.operation
                const isCurrent = !!op?.started_at && !!job.started_at && Date.parse(op.started_at) >= Date.parse(job.started_at)
                if (isCurrent && op?.log_tail) {
                    if (op.action === 'build_firmware') this.operationBuildLog = op.log_tail
                    else this.operationFlashLog = op.log_tail
                }
                if (isCurrent && op?.warning) this.operationWarning = op.warning
            }

            if (job?.device_id && snapshot.operation) {
                const device = this.devices.find((item) => item.id === job.device_id)
                if (device) this.$set(device, 'last_operation', snapshot.operation)
            }

            if (active && job) {
                this.serverJobActive = true
                this.busyAction = this.cachedBusyAction(job)
                const phases: Record<string, string> = { checking: 'Checking device', building: 'Compiling firmware', flashing: 'Flashing and verifying' }
                this.legacyUpdatePhase = job.action === 'legacy_update' ? (phases[job.phase || ''] || 'Preparing update') : ''
                return
            }

            if (this.serverJobActive && !job && snapshot.status === 'idle') {
                this.serverJobActive = false
                this.operationRunning = false
                this.busyAction = ''
                this.stopProgressRefresh()
            }
            if (job && this.serverJobActive &&
                (job.completed_at || ['ok', 'failed', 'blocked', 'interrupted', 'cancelled'].includes(job.status || ''))) {
                this.serverJobActive = false
                this.operationRunning = false
                this.busyAction = ''
                this.stopProgressRefresh()
                if (job.action === 'switch_firmware_ref' && job.status === 'ok' && job.result?.updater_refreshed !== true) {
                    try { await this.mcuRefreshSoftwareVersions() }
                    catch { this.operationWarning = 'Host changed. Refresh Klipper in Moonraker Update Manager to check its status.' }
                }
                if (!this.refreshPromise) await this.refresh()
                if (job.status === 'failed' || job.status === 'interrupted' || job.status === 'blocked') {
                    this.errorMessage = job.error || this.$t('Machine.McuManagerPanel.RequestFailed').toString()
                } else if (isRecord(job.result) && typeof job.result.detected_serial === 'string') {
                    this.mcuToast('success',
                        this.$t('Machine.McuManagerPanel.UsbSerialDetected', {
                            serial: escapeToast(job.result.detected_serial),
                        }).toString()
                    )
                }
            }
        } catch (error) {
            // Older backends may not expose saved operations. Never hide a lost active job.
            if (!this.busy && error instanceof McuManagerApiError && error.status === 404) return
            this.errorMessage = this.formatError(error)
        } finally {
            this.operationRefreshPromise = null
        }
    }

    stopProgressRefresh() {
        if (this.progressRefreshTimer === null) return
        window.clearInterval(this.progressRefreshTimer)
        this.progressRefreshTimer = null
    }

    cachedBusyAction(job: McuManagerCachedJob): string {
        if (job.action === 'switch_firmware_ref') return 'firmware:switch'
        return job.device_id ? `${job.device_id}:${job.action ?? ''}` : `firmware:${job.action ?? ''}`
    }

    actionKey(action: string) {
        if (action === 'build') return 'Build'
        if (action === 'flash' || action === 'cartographer_flash' || action === 'update_legacy') return 'Flash'
        if (action === 'cartographer_usb_to_can') return 'CartographerUsbToCan'
        if (action === 'cartographer_dfu_flash') return 'CartographerDfuFlash'
        if (action === 'dfu_flash') return 'DfuFlash'
        if (action === 'confirm') return 'ConfirmProfile'

        return 'Verify'
    }

    async fetchApi<T>(path: string, init?: RequestInit, previewOnly = false): Promise<T> {
        if (init?.method?.toUpperCase() === 'POST') {
            const protocol = await this.fetchApi<{ api_version?: number }>('/machine/mcu-manager/protocol')
            if (protocol.api_version !== 2) throw new Error('Install matching mcu-manager UI and backend before making changes.')
            const body: unknown = JSON.parse(String(init.body || '{}'))
            if (!isRecord(body)) throw new Error('Invalid MCU request body.')
            init = { ...init, body: JSON.stringify({ ...body, protocol_version: 2 }) }
        }
        const response = await this.mcuFetch(path, init)
        const text = await response.text()
        let payload: unknown
        try {
            payload = text ? JSON.parse(text) : null
        } catch (error) {
            if (!response.ok) throw new McuManagerApiError(text || response.statusText, response.status)
            throw error
        }
        if (!response.ok) {
            const errorPayload = isRecord(payload) && isRecord(payload.error) ? payload.error : null
            const message = errorPayload?.message ?? (isRecord(payload) ? payload.message : null) ?? response.statusText
            const detail = !message || message === 'Unknown' ? JSON.stringify(payload) : message
            throw new McuManagerApiError(String(detail), response.status)
        }

        const result = isRecord(payload) && 'result' in payload ? payload.result : payload
        if (init?.method?.toUpperCase() === 'POST' && isRecord(result) && result.status === 'confirmation_required') {
            if (typeof result.confirmation_token !== 'string' || typeof result.summary !== 'string') {
                throw new Error('Backend returned an invalid flash confirmation plan.')
            }
            const body: unknown = JSON.parse(String(init.body || '{}'))
            if (!isRecord(body)) throw new Error('Invalid MCU request body.')
            if (body.confirmation_token) throw new Error('Backend did not accept the confirmed flash plan.')
            if (previewOnly) return result as T
            if (!await this.confirmAction(result.summary, this.requestReview(path, body))) return { status: 'cancelled' } as T
            return await this.fetchApi<T>(path, { ...init, body: JSON.stringify({ ...body, confirmation_token: result.confirmation_token }) })
        }
        return result as T
    }

    requestReview(path: string, body: Record<string, unknown>) {
        const action = path.split('/').pop() || 'operation'
        const device = this.devices.find(item => item.id === body.device_id)
        const titles: Record<string, string> = { dfu_flash: body.firmware_kind === 'katapult' ? 'Review bootloader installation' : 'Review initial application flash', flash: device?.artifact_history?.some(item => item.ref === body.firmware_ref) ? 'Review saved-image rollback' : 'Review firmware flash', cartographer_flash: 'Review Cartographer firmware', cartographer_dfu_flash: 'Review Cartographer DFU installation', cartographer_usb_to_can: 'Review Cartographer connection change', update_legacy: 'Review legacy firmware update' }
        const fields: Array<{ label: string; value: string }> = [{ label: 'Operation', value: action.replaceAll('_', ' ') }]
        const labels: Record<string, string> = { device_id: 'Device', profile_id: 'Hardware profile', firmware_kind: 'Firmware kind', firmware_ref: 'Firmware revision', firmware_version: 'Target version', communication: 'Connection', target_protocol: 'Target connection', probe_version: 'Probe generation', hardware_revision: 'Hardware revision', phase: 'Phase', device_serial: 'USB serial', usb_bootloader: 'USB Katapult serial', flavour: 'Firmware variant', canbus_uuid: 'CAN UUID' }
        for (const [key, label] of Object.entries(labels)) if (typeof body[key] === 'string') fields.push({ label, value: body[key] as string })
        if (device) fields.push({ label: 'Installed firmware', value: device.firmware_version || 'Unknown' })
        if (action === 'cartographer_usb_to_can' && body.phase === 'resume_deployer') fields.push({ label: 'USB recovery', value: 'Confirm the same probe remains on its original USB port. The saved Katapult identity and processor are verified before writing.' })
        if (action === 'cartographer_usb_to_can' && body.phase === 'flash_can') fields.push({ label: 'Physical device', value: 'Confirm this is the probe you reconnected. A new CAN UUID alone cannot identify a Cartographer.' })
        if (action === 'cartographer_usb_to_can' && body.phase === 'deploy_katapult') fields.push({ label: 'Next step', value: 'After installing the Katapult deployer, reconnect the probe to CAN and confirm the detected UUID before installing CAN firmware.' })
        if (action === 'cartographer_usb_to_can' && body.phase === 'deploy_usb') fields.push({ label: 'Next step', value: 'After installing the USB deployer, power off, connect the probe to USB and confirm its USB Katapult before installing firmware.' })
        if (action === 'cartographer_usb_to_can' && body.phase === 'flash_usb') fields.push({ label: 'Physical device', value: 'Confirm the selected USB Katapult is the Cartographer probe you reconnected.' })
        if (body.firmware_kind === 'katapult' || body.firmware_kind === 'klipper') {
            const profile = this.status?.profile_catalog?.find(item => item.id === body.profile_id)
            const target = profile?.targets?.find(item => item.kind === body.firmware_kind && item.communication === body.communication)
            fields.push(...this.profileSettingsRows(target?.settings || profile?.settings?.[body.firmware_kind]))
        }
        fields.push({ label: 'Preflight', value: 'Review the server plan below. Identity, idle state, source and image checks are revalidated by the backend before execution.' })
        return { title: titles[action] || 'Review operation', fields }
    }

    formatError(error: unknown): string {
        if (typeof error === 'object' && error && 'message' in error) return String(error.message)
        if (typeof error === 'string') return error

        return this.$t('Machine.McuManagerPanel.RequestFailed').toString()
    }

    syncSelectedCartographerVersions() {
        for (const device of this.devices) {
            if (!this.isCartographer(device)) continue
            if (this.selectedCartographerFirmwareKeys[device.id]) continue

            const version =
                device.vendor_firmware?.selected?.version ?? device.vendor_firmware?.available_versions?.[0]?.version
            if (version) {
                const flavour = this.cartographerOptionHasFlavour(device, version, 'full') ? 'full' : 'lite'
                this.$set(
                    this.selectedCartographerFirmwareKeys,
                    device.id,
                    this.cartographerFirmwareKey(version, flavour)
                )
            }
        }
    }
}

function busyKey(value: string, deviceId: string, action: string): boolean {
    return value === `${deviceId}:${action}`
}

function escapeToast(value: string): string {
    const entities: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }
    return value.replace(/[&<>"']/g, (character) => entities[character])
}
