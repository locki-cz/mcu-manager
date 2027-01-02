import { afterEach, describe, expect, it, vi } from 'vitest'
import { connection } from '../connection'
import WorkspaceStore from './WorkspaceStore'

const originalState = { ...connection.state }
const originalDemo = connection.demo
afterEach(() => { Object.assign(connection.state, originalState); connection.demo = originalDemo })

describe('printer write blocking', () => {
  it('keeps stale and unknown printer states blocked without showing the stale-state banner', () => {
    connection.demo = false
    Object.assign(connection.state, { connected: true, protocol: 2, worker: true, printState: 'unknown', lastStateAt: 0 })
    const workspace = new WorkspaceStore()
    expect(workspace.blocked).toBe(true)
    expect(workspace.writeBlockReason).toContain('unknown or stale')
    expect(workspace.showWriteBlockReason).toBe(false)
    expect(workspace.bulkBlockedReason).toBe('')
    connection.state.printState = 'standby'
    expect(workspace.blocked).toBe(true)
    expect(workspace.showWriteBlockReason).toBe(false)
    connection.state.printState = 'printing'
    expect(workspace.blocked).toBe(true)
    expect(workspace.showWriteBlockReason).toBe(true)
    vi.spyOn(workspace.router, 'stop').mockImplementation(() => {})
    workspace.$destroy()
  })
})
