import type { McuUpdateManagerStatus } from './types/firmware'

export type CatalogProfile = NonNullable<McuUpdateManagerStatus['profile_catalog']>[number]

export function profileCategory(profile: CatalogProfile): string {
  return profile.category || (profile.family === 'adapter' ? 'adapter' : profile.vendor === 'Cartographer' ? 'vendor' : 'mcu')
}

export function filterProfiles(profiles: CatalogProfile[], vendor: string, category: string, search: string): CatalogProfile[] {
  const query = search.trim().toLowerCase()
  const ids = new Set(profiles.map(profile => profile.id))
  return profiles.filter(profile => (!profile.alias_of || !ids.has(profile.alias_of)) && (!vendor || (profile.vendor || 'Other') === vendor) &&
    (!category || profileCategory(profile) === category) &&
    [profile.name, profile.id, profile.vendor, profile.settings?.klipper?.processor, profile.reference?.settings?.processor,
      ...(profile.aliases || []).flatMap(alias => [alias.name, alias.id])]
      .join(' ').toLowerCase().includes(query))
    .sort((a, b) => (a.vendor || '').localeCompare(b.vendor || '') || (a.name || a.id).localeCompare(b.name || b.id))
}

export function profileStatus(profile: CatalogProfile): string {
  if (profileCategory(profile) === 'adapter') return 'Adapter firmware · Separate update'
  if (profileCategory(profile) === 'vendor') return 'Vendor firmware · Separate update'
  return profile.verification?.ready ? 'Build settings available' : 'Reference · Build settings required'
}
