# MCU Manager

![MCU Manager](docs/project-banner.png)

**Flash and update your Klipper / Kalico boards from Mainsail or Fluidd:
from a blank board in DFU/BOOTSEL to later firmware updates.**

Pick your board's hardware profile and MCU Manager applies the build settings
for you, builds the firmware and flashes it. No manual `menuconfig` for
supported, complete profiles.

- **New board:** flash Katapult or Klipper/Kalico from STM32 DFU or RP2040 BOOTSEL.
- **Updates:** update supported MCUs over USB or CAN.
- **Discovery:** find USB, CAN, DFU and BOOTSEL devices, including unconfigured ones.
- **Guided setup:** step-by-step wizard with BOOT button and reconnection instructions.
- **Cartographer:** vendor firmware updates and recovery for supported revisions.

**1. Connect** the board → **2. Select** its profile → **3. Flash** → **4. Copy** the connection into `printer.cfg`

> **Beta.** Not every board or step is covered
> ([supported hardware](docs/hardware.md),
> [known limitations](docs/workflow.md#known-limitations)).
> A DFU ID does not identify the board, so check the model and settings
> before flashing and keep a recovery method ready.

## Quick start

Run over SSH on an **idle printer**, as your normal user:

```bash
curl -fsSL https://raw.githubusercontent.com/locki-cz/mcu-manager/main/install.sh | bash
```

Requires a standard Linux Klipper/Moonraker installation and nginx. The installer
checks the idle state, installs missing Aldis/backend prerequisites on a fresh
installation, checks used Cartographer dependencies, backs up changes and adds
the navigation and Moonraker updater. It refuses to overwrite a dirty/manual
checkout or an unowned service. It never flashes firmware or restarts Klipper.

Refresh with **Ctrl+F5**, then open **MCU Manager** in Mainsail or
the chip icon at the bottom of Fluidd's sidebar. For existing installations,
update the project and run `python3 ~/mcu-manager/scripts/install-panel.py`
once while idle. The standard `fluidd` nginx site uses `http_sub_module` to
load the link without modifying Fluidd files. If unavailable, open
`/server/mcu-manager/` on the same host and port. The old Machine/Settings panel
is removed when migrating a detected patched Mainsail 2.19.0 / Fluidd 1.38.1.
`config.json` is preserved, and the complete old UI is backed up.

After the one-time installation, **Machine > Update Manager > mcu-manager**
updates the backend, hardware profiles and standalone GUI together. No Node.js,
compilation or patched Mainsail/Fluidd build is needed on the printer. Other
frontend versions/custom nginx layouts need a reviewed migration.

## Uninstall

```bash
bash ~/mcu-manager/uninstall.sh            # preview
bash ~/mcu-manager/uninstall.sh --execute  # remove our backend integration
```

Dependencies and user data remain. The uninstaller archives the owned project
configuration under `~/mcu-manager-backups/`.
[Full instructions](docs/installation.md#uninstall).

<details>
<summary>Replacing the old MCU Update Manager?</summary>

Remove the old integration before running Quick start. Use the original checkout while the printer is idle. Previous profiles and history are not imported.

```bash
bash ~/mcu-update-manager/uninstall.sh
bash ~/mcu-update-manager/uninstall.sh --execute
```

</details>

## How it works

**Aldis** is the printer-side updater. For supported running MCUs, it reads their
embedded build configuration, builds matching firmware from the host source and
flashes it over USB/CAN, managing the Klipper service during the update.

**MCU Manager** is a web GUI with a shared Moonraker backend. It adds
device discovery, hardware profiles and a flashing wizard for supported
DFU/BOOTSEL devices and Katapult setup, including reconnection instructions.

**Beta: testing and feedback welcome.** Verify board settings before flashing.
Keep backups and a recovery method ready.

![Standalone MCU panel, read-only demonstration](docs/standalone-devices.png)

The screenshot uses labelled read-only demo data, not a live-printer update.

[More screenshots](docs/screenshots.md) | [How it works](docs/workflow.md)

## What it does

- **Discover devices:** scan USB, STM32 DFU, RP2040 BOOTSEL and active CAN interfaces, including unconfigured devices.
- **Add device wizard:** select the manufacturer, board/revision and firmware target; follow board-specific boot/jumper instructions and check the settings before flashing.
- **Flash from DFU/BOOTSEL:** build and write supported Klipper/Kalico or Katapult targets. After Katapult installation, the wizard gives reconnection instructions; supported STM32 USB Katapult setups can continue to the application write.
- **Flash through Katapult:** update supported USB/CAN devices using their confirmed hardware settings. Initial CAN/RP2040 wizard continuation still has [limitations](docs/workflow.md#known-limitations).
- **Update / Update All MCU:** use Aldis to build matching firmware and flash eligible running MCUs, managing Klipper during the operation. Legacy devices need an individually confirmed profile; Update All does not silently authorize downgrades.
- **Custom hardware and versions:** create profiles using available MCU/pin choices, review source revisions, and explicitly select supported previous firmware targets.
- **Watch progress in the web UI:** read build/flash output, follow reconnection steps and copy the resulting MCU connection block into printer.cfg using the web editor.

**Initial identification includes a human check.** You confirm the actual board,
hardware revision, processor and build settings before its first flash. Discovery
cannot reliably identify every board, and a DFU ID alone does not identify a model.
This final review helps prevent flashing a profile for the wrong hardware; later
supported updates use Aldis and the device's embedded build configuration.

**No SSH for supported everyday workflows after installation:** discovery,
reviewing settings, building and flashing are available in Mainsail/Fluidd. Initial
installation uses SSH; physical BOOT/jumper/cable steps are still yours, and recovery
or unsupported paths may require console access. Follow the [workflow coverage](docs/workflow.md).

Open **MCU Manager** from the Mainsail or Fluidd sidebar. In **Devices**, use
**Scan** for new hardware and **Add device** for setup. Choose host versions in
**Klipper**, inspect past operations in **History** and **Log**, and browse
boards in **Hardware profiles**. Firmware operations require an idle printer.

## Updates through Moonraker

Installation automatically adds **mcu-manager** to the software Update
Manager. One update installs the backend, hardware catalog and prebuilt
standalone interface together. Apply updates only while idle.

[Existing-install configuration](docs/installation.md#one-moonraker-update)

## Hardware and confirmation

[163 catalog choices / 183 source IDs](docs/hardware.md) | [Request hardware / submit a PR](CONTRIBUTING.md)

Profiles are intended to work with the board variants they describe. Many use
settings from manufacturer documentation, Esoterical guides and EZFlash references;
each profile links to its sources.

**Confirmation is the final sanity check.** Review the board revision, MCU,
clock, bootloader offset and USB/CAN pins before proceeding. This helps catch
revision differences and shows what will actually be built and flashed, rather
than hiding the process behind repeated Next clicks. A DFU ID alone cannot
identify the board.

As the beta matures, more checks may be automated. For now, this brief review is
an intentional safeguard. Custom profiles cover supported setting differences;
confirmation does not bypass missing settings or unfinished flashing methods.
[Current workflow coverage](docs/workflow.md#known-limitations).

## Thanks

Big thank you to mjonuschat for Aldis and TheRogueZeta for EZflash and nice chat on Vice! :)

Built on Mainsail, Fluidd, Moonraker, Klipper, Kalico, Aldis, Katapult, Cartographer, Esoterical, Klipper-EZFlash and hardware contributors. [Credits and sources](https://github.com/locki-cz/mcu-manager/blob/main/docs/credits.md) | [GPL-3.0](https://github.com/locki-cz/mcu-manager/blob/main/LICENSE) | [Changelog](https://github.com/locki-cz/mcu-manager/blob/main/CHANGELOG.md)
