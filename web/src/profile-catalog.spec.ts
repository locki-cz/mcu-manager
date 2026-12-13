import { describe, expect, it } from 'vitest'
import { filterProfiles, profileCategory, profileStatus, type CatalogProfile } from './profile-catalog'

describe('complete hardware catalog', () => {
  const profiles: CatalogProfile[] = [
    { id: 'mcu', vendor: 'BigTreeTech', category: 'mcu', verification: { ready: true, reasons: [] } },
    { id: 'ref', vendor: 'Replimat Labs', category: 'mcu', reference: { settings: { processor: 'STM32H723' } }, verification: { ready: false, reasons: [] } },
    { id: 'u2c', vendor: 'BigTreeTech', category: 'adapter' },
    { id: 'cartographer', vendor: 'Cartographer', category: 'vendor' },
    { id: 'unknown' },
  ]
  it('shows every reference, adapter and vendor record by default', () => {
    expect(filterProfiles(profiles, '', '', '')).toHaveLength(profiles.length)
    for (const vendor of new Set(profiles.map(profile => profile.vendor || 'Other'))) {
      expect(filterProfiles(profiles, vendor, '', '').length).toBeGreaterThan(0)
    }
    expect(filterProfiles(profiles, 'Other', '', '')[0].id).toBe('unknown')
  })
  it('separates adapters without hiding references from search', () => {
    expect(filterProfiles(profiles, '', 'adapter', '').map(p => p.id)).toEqual(['u2c'])
    expect(filterProfiles(profiles, '', '', 'stm32h723').map(p => p.id)).toEqual(['ref'])
    expect(profileCategory({ id: 'old', family: 'adapter' })).toBe('adapter')
    expect(profileStatus(profiles[2])).toContain('Separate update')
  })
  it('displays imported aliases once while keeping them searchable', () => {
    const records: CatalogProfile[] = [
      { id: 'mmb', name: 'MMB CAN V2.0', aliases: [{ id: 'old', name: 'MMB v2.0' }] },
      { id: 'old', name: 'MMB v2.0', alias_of: 'mmb' },
    ]
    expect(filterProfiles(records, '', '', '').map(p => p.id)).toEqual(['mmb'])
    expect(filterProfiles(records, '', '', 'old').map(p => p.id)).toEqual(['mmb'])
    expect(filterProfiles([records[1]], '', '', '')).toHaveLength(1)
  })
})
