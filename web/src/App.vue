<template>
  <v-app>
    <button class="skip-link" type="button" @click="focusContent">Skip to content</button>
    <div v-if="workspace" class="workspace redesign">
      <aside class="navigation" aria-label="Main navigation">
        <div class="brand"><img class="mcu-icon brand-icon" :src="'./mcu-icon.png'" alt=""><span>MCU Manager</span></div>
        <nav><a v-for="item in navigation" :key="item.id" :href="'#/' + item.id" :class="{ active: workspace.view === item.id || (item.id === 'devices' && workspace.view === 'add-device') }"><v-icon small>{{ item.icon }}</v-icon>{{ item.label }}</a></nav>
        <a class="back-link" :href="workspace.printerUrl">Back to printer</a>
      </aside>
      <div class="workspace-main">
        <header class="topbar">
          <strong title="Printer hostname">{{ workspace.state.hostname || 'Printer' }}</strong>
          <span class="printer-status" :class="{ good: workspace.state.connected && !['unknown', 'error'].includes(workspace.state.printState) }"><span class="status-dot" />{{ workspace.state.connected ? workspace.state.printState.charAt(0).toUpperCase() + workspace.state.printState.slice(1) : 'Disconnected' }}</span>
          <a v-if="workspace.firmwareActive" :href="workspace.liveBulk ? '#/devices' : '#/devices/operation/current/progress'" @click="workspace.openLiveOperation($event)">Operation in progress</a>
          <span v-if="workspace.connection.demo">Read-only demo</span>
          <div class="topbar-tools"><span v-if="workspace.state.app" class="firmware-label" title="Host firmware project"><v-icon small>{{ workspace.icons.chip }}</v-icon>{{ workspace.state.app }}</span><span class="connection-label" title="Panel connection to Moonraker, not individual MCU connections" :class="{ good: workspace.state.connected }"><v-icon small :color="workspace.state.connected ? 'success' : 'warning'">{{ workspace.icons.link }}</v-icon>{{ workspace.state.connected ? 'Connected' : 'Disconnected' }}</span><v-btn icon aria-label="Toggle dark theme" :title="$vuetify.theme.dark ? 'Use light theme' : 'Use dark theme'" @click="workspace.setTheme(!$vuetify.theme.dark)"><v-icon>{{ $vuetify.theme.dark ? workspace.icons.sun : workspace.icons.moon }}</v-icon></v-btn></div>
        </header>
        <nav class="mobile-navigation" aria-label="Mobile navigation"><a href="#/devices">Devices</a><a href="#/history">History</a><button type="button" @click="workspace.mobileNav = !workspace.mobileNav">More</button></nav>
        <nav v-if="workspace.mobileNav" class="mobile-more"><a v-for="item in navigation" :key="item.id" :href="'#/' + item.id" @click="workspace.mobileNav = false">{{ item.label }}</a></nav>
        <main ref="content" tabindex="-1">
          <div v-if="workspace.view !== 'device' || !workspace.selectedDevice" class="page-heading"><h1>{{ workspace.pageTitle }}</h1><div class="page-tools"><template v-if="['history', 'logs'].includes(workspace.view)"><v-btn small outlined :loading="workspace.historyLoading" @click="workspace.loadHistory"><v-icon left small>{{ workspace.icons.refresh }}</v-icon>Refresh</v-btn><v-btn small outlined :disabled="!workspace.events.length" @click="workspace.exportHistory"><v-icon left small>{{ workspace.icons.download }}</v-icon>Export</v-btn></template><v-btn v-if="workspace.view === 'profiles' && workspace.core" small outlined color="primary" :disabled="workspace.blocked || workspace.busy" @click="workspace.core.openCustomProfile()">Custom profile</v-btn></div></div>
          <v-alert v-if="workspace.state.error && !workspace.state.needsLogin" dense text type="error">{{ workspace.state.error }}</v-alert>
          <v-alert v-if="workspace.core && workspace.core.errorMessage" dense text type="error">{{ workspace.core.errorMessage }}</v-alert>
          <v-alert v-if="workspace.state.notice" dense text type="info">{{ workspace.state.notice }}</v-alert>
          <v-alert v-if="workspace.showWriteBlockReason && !workspace.state.needsLogin" dense text type="info">{{ workspace.writeBlockReason }}</v-alert>
          <cartographer-conversion v-if="workspace.core && workspace.pendingCartographer && ['devices', 'device'].includes(workspace.view) && !workspace.state.needsLogin" :workspace="workspace" />
          <cartographer-can-usb v-if="workspace.core && workspace.pendingCartographerUsb && ['devices', 'device'].includes(workspace.view) && !workspace.state.needsLogin" :workspace="workspace" />
          <section v-if="workspace.core && workspace.inlineCartographerReview" ref="conversionReview" class="conversion-inline-panel" aria-label="Review Cartographer connection change" tabindex="-1"><confirmation-view :core="workspace.core" /></section>
          <section v-if="workspace.core && workspace.cartographerConversionOperation && workspace.core.operationOpen && !workspace.route.operationId && ['devices', 'device'].includes(workspace.view)" ref="conversionProgress" class="conversion-inline-panel" aria-label="Cartographer conversion progress" tabindex="-1"><h2>Conversion progress</h2><operation-view :core="workspace.core" inline @close="workspace.core.operationOpen = false" /></section>
          <section v-if="workspace.core && workspace.view === 'device' && !workspace.cartographerConversionOperation && workspace.core.operationRunning && workspace.core.dismissedOperationId !== workspace.core.activeOperationId" class="device-operation" aria-label="Firmware progress"><h2>Firmware update progress</h2><operation-view :core="workspace.core" inline @close="workspace.core.dismissedOperationId = workspace.core.activeOperationId" /></section>
          <login-view v-if="workspace.state.needsLogin || workspace.view === 'login'" :workspace="workspace" />
          <template v-else-if="workspace.core">
            <device-operation-view v-if="workspace.view === 'devices' && workspace.route.operationId" :workspace="workspace" />
            <devices-view v-else-if="workspace.view === 'devices' || workspace.view === 'add-device'" :workspace="workspace" />
            <device-detail-view v-else-if="workspace.view === 'device'" :workspace="workspace" />
            <host-versions v-else-if="workspace.view === 'klipper'" :engine="workspace.core" />
            <history-view v-else-if="workspace.view === 'history'" :workspace="workspace" />
            <log-view v-else-if="workspace.view === 'logs'" :workspace="workspace" />
            <profiles-view v-else-if="workspace.view === 'profiles'" :workspace="workspace" />
            <profile-editor-view v-else-if="workspace.view === 'profile-editor' && workspace.core.profileEditorOpen" :core="workspace.core" />
            <confirmation-view v-else-if="workspace.route.review === 'confirmation' && workspace.core.reviewOpen" :core="workspace.core" />
            <update-review-view v-else-if="workspace.route.review === 'update' && workspace.core.updateReviewOpen" :core="workspace.core" />
            <bulk-review-view v-else-if="workspace.route.review === 'bulk' && workspace.core.bulkReviewOpen" :core="workspace.core" />
            <section v-else><v-alert text type="info">This page or review is unavailable. No action has been started. Return to the device and prepare a new review.</v-alert><a href="#/devices">Devices</a></section>
          </template>
        </main>
      </div>
    </div>
  </v-app>
</template>
<script lang="ts">
import { Component, Vue, Watch } from 'vue-property-decorator'
import WorkspaceStore from './stores/WorkspaceStore'
import DevicesView from './views/DevicesView.vue'
import DeviceOperationView from './views/DeviceOperationView.vue'
import DeviceDetailView from './views/DeviceDetailView.vue'
import LogView from './views/LogView.vue'
import HistoryView from './views/HistoryView.vue'
import ProfilesView from './views/ProfilesView.vue'
import LoginView from './views/LoginView.vue'
import HostVersions from './HostVersions.vue'
import ConfirmationView from './views/workflows/ConfirmationView.vue'
import OperationView from './views/workflows/OperationView.vue'
import UpdateReviewView from './views/workflows/UpdateReviewView.vue'
import BulkReviewView from './views/workflows/BulkReviewView.vue'
import ProfileEditorView from './views/workflows/ProfileEditorView.vue'
import CartographerConversion from './CartographerConversion.vue'
import CartographerCanUsb from './CartographerCanUsb.vue'
@Component({ components: { DevicesView, DeviceOperationView, DeviceDetailView, HistoryView, LogView, ProfilesView, LoginView, HostVersions, ConfirmationView, OperationView, UpdateReviewView, BulkReviewView, ProfileEditorView, CartographerConversion, CartographerCanUsb } })
export default class App extends Vue {
  workspace: WorkspaceStore | null = null
  get navigation() { return this.workspace?.navigation || [] }
  mounted() { this.workspace = new WorkspaceStore({ parent: this }); this.workspace.start() }
  beforeDestroy() { this.workspace?.$destroy() }
  focusContent() { (this.$refs.content as HTMLElement | undefined)?.focus() }
  @Watch('workspace.inlineCartographerReview') onConversionReview(open: boolean) { if (open) this.$nextTick(() => (this.$refs.conversionReview as HTMLElement | undefined)?.focus()) }
  @Watch('workspace.core.operationOpen') onConversionProgress(open: boolean) { if (open && this.workspace?.cartographerConversionOperation) this.$nextTick(() => (this.$refs.conversionProgress as HTMLElement | undefined)?.focus()) }
}
</script>
