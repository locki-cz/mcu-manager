<template>
  <section v-if="workspace.view === 'profiles'" class="profiles-view">
    <div class="profile-toolbar">
      <v-select v-model="workspace.profileCategory" :items="workspace.categoryFilters" label="Hardware type" outlined dense hide-details />
      <v-select v-model="workspace.profileVendor" :items="workspace.vendorFilters" label="Manufacturer" outlined dense hide-details />
      <v-text-field v-model="workspace.profileSearch" label="Search hardware" :prepend-inner-icon="workspace.icons.search" outlined dense hide-details clearable />
    </div>
    <p class="catalog-count">{{ workspace.filteredProfiles.length }} / {{ workspace.catalogProfileCount }} profiles<span v-if="workspace.catalogProfileCount !== workspace.profiles.length"> · {{ workspace.profiles.length }} source records</span></p>
    <div class="profile-layout">
      <div class="profile-list">
        <template v-for="group in workspace.profileGroups">
        <h3 :key="'group-' + group.value" class="catalog-group">{{ group.text }} · {{ group.profiles.length }}</h3>
        <button v-for="profile in group.profiles" :key="profile.id" :class="{ selected: workspace.selectedProfileId === profile.id }" @click="workspace.selectedProfileId = profile.id">
          <v-icon small>{{ workspace.catalogCategory(profile) === 'adapter' ? workspace.icons.link : workspace.icons.chip }}</v-icon>
          <div><strong>{{ profile.name }}</strong><span>{{ profile.vendor }}{{ profile.settings?.klipper?.processor || profile.reference?.settings?.processor ? ' · ' + (profile.settings?.klipper?.processor || profile.reference?.settings?.processor) : '' }}</span><span>{{ workspace.catalogStatus(profile) }}</span></div>
          <span class="profile-mode">{{ workspace.modeLabel(profile.settings?.klipper?.communication) }}</span>
        </button>
        </template>
        <div v-if="!workspace.filteredProfiles.length" class="empty-state">No matching profiles</div>
      </div>
      <aside v-if="workspace.catalogSelection && workspace.core" class="inspector">
        <h2>{{ workspace.catalogSelection.name }}</h2>
        <p>{{ workspace.catalogSelection.vendor }}</p>
        <p v-if="workspace.catalogSelection.aliases?.length">Also catalogued as: {{ workspace.catalogSelection.aliases.map(alias => alias.name).join(', ') }}</p>
        <div class="hardware-status" :class="{ good: workspace.catalogSelection.verification?.ready }">
          <v-icon :color="workspace.catalogSelection.verification?.ready ? 'success' : 'info'">{{ workspace.catalogSelection.verification?.ready ? workspace.icons.check : workspace.icons.log }}</v-icon>
          {{ workspace.catalogStatus(workspace.catalogSelection) }}
        </div>
        <template v-if="workspace.catalogCategory(workspace.catalogSelection) === 'mcu'">
          <h3 class="mt-5">Klipper / Kalico</h3>
          <dl class="details"><template v-for="row in workspace.core.profileSettingsRows(workspace.catalogSelection.settings?.klipper)"><dt :key="row.label">{{ row.label }}</dt><dd :key="row.label + '-value'">{{ row.value }}</dd></template></dl>
          <p v-if="workspace.catalogSelection.missing_settings?.length">Missing build settings: {{ workspace.catalogSelection.missing_settings.join(', ') }}</p>
          <template v-if="workspace.catalogSelection.reference?.settings">
            <h3 class="mt-5">EZFlash reference</h3>
            <p>{{ workspace.catalogSelection.reference.variant }}</p>
            <dl class="details"><template v-for="row in workspace.core.profileSettingsRows(workspace.catalogSelection.reference.settings)"><dt :key="row.label">{{ row.label }}</dt><dd :key="row.label + '-value'">{{ row.value }}</dd></template></dl>
            <p>{{ workspace.catalogSelection.reference.notes }}</p>
            <p v-if="workspace.catalogSelection.reference.instructions?.bootrom_entry">{{ workspace.catalogSelection.reference.instructions.bootrom_entry }}</p>
          </template>
        </template>
        <p v-else class="mt-5">Uses its own firmware. Not included in Klipper / Kalico Update all.</p>
        <div v-if="workspace.catalogSelection.initial_flash?.physical_steps?.length" class="inspector-section">
          <h3>Bootloader / DFU entry</h3>
          <ol><li v-for="(step, index) in workspace.catalogSelection.initial_flash.physical_steps" :key="index">{{ step }}</li></ol>
        </div>
        <div class="inspector-section"><h3>Board documentation</h3><a v-for="url in workspace.safeSources(workspace.catalogSelection)" :key="url" :href="url" target="_blank" rel="noopener noreferrer" class="source-link">{{ workspace.sourceTitle(url) }}<v-icon small>{{ workspace.icons.external }}</v-icon></a></div>
        <v-btn v-if="workspace.catalogCategory(workspace.catalogSelection) === 'mcu'" small outlined color="primary" :disabled="workspace.blocked || workspace.busy || !workspace.catalogSelection.custom_template" @click="workspace.core.openCustomProfile(workspace.catalogSelection.id, false)">Customize profile</v-btn>
        <v-btn small text class="mt-3" :href="workspace.issueLink(workspace.catalogSelection)" target="_blank" rel="noopener noreferrer"><v-icon small left>{{ workspace.icons.flag }}</v-icon>Report profile issue</v-btn>
      </aside>
    </div>
  </section>
</template>
<script lang="ts">
import { Component, Prop, Vue } from 'vue-property-decorator'
import WorkspaceStore from '../stores/WorkspaceStore'
@Component
export default class ProfilesView extends Vue {
  @Prop({ required: true }) readonly workspace!: InstanceType<typeof WorkspaceStore>
}
</script>
