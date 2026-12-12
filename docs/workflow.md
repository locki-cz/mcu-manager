# Firmware workflows

## Architecture

```mermaid
flowchart TD
    UI[Standalone GUI linked from Mainsail / Fluidd] --> API[Moonraker component]
    API --> Agent[Aldis agent: supported running firmware]
    API --> Profiles[Confirmed hardware profile]
    Profiles --> Worker[Supervised operation worker]
    Worker --> Build[Klipper / Kalico / Katapult build]
    Build --> Tools[DFU or Katapult flashing]
    Tools --> Verify[Programming verification]
    Verify --> Config[User adds MCU connection to printer.cfg]
    Config --> Runtime[Klipper reconnects: runtime version and chip available]
```

The browser never directly accesses USB, CAN or system services. MCU Update
Manager does not modify Aldis or maintain a private firmware fork.

## Existing firmware

Update the host separately in Klipper or through Moonraker. Check devices, review host and
device versions, then update supported MCUs through Aldis. Older firmware that
does not expose its build configuration needs a user-confirmed hardware profile.
Update All does not automatically authorize downgrades.

## New board

Add Device expands below Devices with four reversible stages: hardware identification,
firmware target, connection/discovery, and configuration review. Build, flash and
verification continue below Devices. Collapsing the output never cancels programming.
Back clears the hardware acknowledgement. Refresh restores choices, not approval
or device discovery; a fresh scan is required before proceeding again.

Select the manufacturer, board revision and processor variant. A generic STM32
DFU identity does not identify a board. Review the build settings and board
documentation before confirming. Custom profiles use the supported hardware
choices rather than arbitrary pin combinations.

This is an intentional **human hardware-identification check**, not a claim that
discovery recognized the exact board. Confirm what is physically connected before
the first write: board/revision, MCU, clock, bootloader/application offset and
USB/CAN pins. A trustworthy source guide does not identify the user's hardware.
Once compatible running firmware exposes its build configuration, Aldis can use
that configuration for subsequent supported updates; do not approve a mismatched
initial profile just to get through the wizard.

After Katapult is written, the wizard shows reconnection instructions. Disconnect
power before moving jumpers; remove only a BOOT jumper installed for DFU. Do not
confuse it with a USB power or USB/CAN selection jumper. Boards using BOOTSEL
buttons do not require removing a boot jumper.

A session may retain a Katapult job ID as a lookup hint. Continuation is offered
only when the retained backend result reports success for that exact job, board
profile, firmware kind and transport. Missing or mismatched evidence does not
restore a completion claim. Even a matching result does not identify the board
currently connected: reconnect, scan and manually review its hardware again.

USB Katapult requires USB for the application write, even if the resulting
Klipper firmware is a USB-CAN bridge. A CAN Katapult build instead reconnects
through its configured CAN bus. Cancel between steps prevents further writes;
it does not undo a completed write. Do not disconnect during programming.

## Discovery and final connection

The Devices page shows the current inventory. A full Scan queries active
CAN interfaces, including can1, and exposes unconfigured Klipper/Kalico nodes.
The scan does not infer a board model from its UUID. Review and confirm the profile.

A second USB-CAN adapter can create a second CAN interface. Use the interface
actually reported by discovery, not an assumed can0. Add the connection block
to printer.cfg manually with a unique section name, restart Klipper while idle,
and verify the MCU's runtime state.

## Known limitations

- Supported discovery, build, flash and progress workflows run in the browser after
  installation. Installation, recovery and unsupported paths can still require SSH;
  physical BOOT/jumper/cable actions cannot be automated by the web UI.
- Mainsail/Fluidd integration opens the standalone GUI; it is not an upstream
  runtime plugin or a replacement for their own update panels.
- One Moonraker Git updater covers backend, hardware catalog and prebuilt `ui/`.
- Initial STM32 USB Katapult application continuation exists; CAN Katapult and
  RP2040 continuation in this wizard remain incomplete.
- A DFU leave error is accepted only after a complete download and detection of
  USB Katapult on the selected physical port. Otherwise reconnect and verify;
  do not immediately repeat a destructive DFU write.
- USB programming completion verifies the write, not the final CAN connection.
- Host versions, dependency versions and permissions must remain compatible.

## Review and recovery

Updates, bulk updates, host changes, vendor firmware, bootloader installs and
saved-image rollback use the same review layout. Targets, available settings and
server-plan details are shown before acknowledgement. Opening or refreshing a
review URL does not recreate a plan. Back invalidates pending review state.

The Devices operation panel reads the backend journal after reconnect. It displays only reported
steps and per-device outcomes, never fabricated progress percentages or success.
Interrupted jobs require physical inspection and recovery before acknowledgement.
Acknowledgement releases the old job; it does not retry or flash the device.
Unavailable historic jobs are linked to Log rather than replaced by another
device's job. Final runtime and CAN configuration still need verification on the
actual printer after a successful write.

## History and Log

History lists the retained MCU Manager and observed Aldis records, with device/result
filters, search, timestamps and per-device results. Its View log action opens the
matching build/flash output in the separate Log page at the bottom of navigation.
Selecting a record or refreshing its link is read-only. New MCU Manager records retain redacted log tails (up to four
16 KB tails from that device's own build directory); they do not read another MCU's
logs or expose worker command/settings objects. Earlier records without stored
output remain visible as summaries, with an explicit unavailable-output message.

## Host Channels and Rollback

Klipper offers Klipper/master, Kalico/main and Kalico/bleeding-edge-v2. Apply
prepares a commit comparison and a one-use confirmation; changing the selection
does not stop services. Execution checks the running source and Klipper service PID,
preserves untracked add-ons, backs up Git state and printer configuration, switches
the existing checkout, installs Python requirements in the existing host virtual
environment and restarts/verifies the host. Bleeding-edge-v2 is experimental.

Update returns from a pinned revision to its tracking branch and fast-forwards
only. Divergent branches and modified tracked files are not overwritten. New host
History records retain the exact previous channel/commit for Review host rollback;
old records without that information require choosing a revision in Klipper.
Known local host backups can also be selected when the upstream is unavailable.

This changes host source, not MCU firmware. Configurations, add-on compatibility,
system packages and Moonraker fork/updater policy are not automatically converted.
Review Moonraker updater status after changing project. Backups are retained in
the checkout's Git directory under `mcu-update-manager-backups`; there is no
automatic deletion. Source recovery is allowed with a fresh reported host error
or shutdown, but not during printing/paused states. An unidentifiable host/service
is blocked rather than restarted blindly. MCU flash idle checks are unchanged.

## Update All Without Aldis

The supervised worker updates the confirmed batch sequentially. Every device is
bound to its profile, identity, chip, transport, build settings and host revision.
An eligible Aldis action takes precedence; otherwise a complete confirmed profile
uses the native build/flash path, including older MCU firmware without embedded
configuration. Vendor-managed firmware such as Cartographer is never included.
CAN bridges run last. Missing identity/profile information blocks a new plan.

The batch survives closing the panel, stops on the first failure, records skipped
remaining devices and never switches engines after a failed flash. An interrupted
batch requires physical recovery acknowledgement, not automatic retry.
