# MCU Manager

![MCU Manager](docs/project-banner.png)

Discover and update **Klipper / Kalico** MCU firmware from Mainsail or Fluidd.
USB, CAN, custom profiles, guided setup and Cartographer support.

**Aldis** is the printer-side updater. For supported running MCUs, it reads their
embedded build configuration, builds matching firmware from the host source and
flashes it over USB/CAN, managing the Klipper service during the update.

**mcu-manager** is a web GUI with a shared Moonraker backend. It adds
device discovery, hardware profiles and a flashing wizard for supported
DFU/BOOTSEL devices and Katapult setup, including reconnection instructions.

**Beta: testing and feedback welcome.** Verify board settings before flashing.
Keep backups and a recovery method ready.

One Moonraker updater covers the backend, profiles and bundled GUI.
[Changes](CHANGELOG.md).

## Quick start

Run over SSH on an **idle printer**, as your normal user:

**Replacing MCU Update Manager?** Uninstall it from the old checkout first.
Do not update the old checkout to the renamed code. This is a fresh install:
previous profiles and history are not imported.

```bash
bash ~/mcu-update-manager/uninstall.sh
bash ~/mcu-update-manager/uninstall.sh --execute
```

After removal succeeds, or on a fresh printer:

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

Open **Advanced** for setup, profiles and firmware-version controls. Machine opens
with configured devices only; a full Scan also finds new devices. In Fluidd, normal
Aldis updates stay in its native Firmware panel and our Settings panel adds setup
and advanced tools. Firmware operations require an idle printer.

## Updates through Moonraker

Installation automatically adds **mcu-manager** to the software Update
Manager. It updates the **backend and hardware catalog** from main, not the
compiled Mainsail panel. Apply updates only while idle.

[Existing-install configuration](docs/installation.md#moonraker-updates)

## Hardware and confirmation

[181 catalog records](docs/hardware.md) | [Request hardware / submit a PR](CONTRIBUTING.md)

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

## Uninstall

```bash
bash ~/mcu-manager/uninstall.sh            # preview
bash ~/mcu-manager/uninstall.sh --execute  # remove our backend integration
```

Dependencies and user data remain. Owned UI files are restored from the verified
installation receipt. Fluidd users pass `--frontend-dir ~/fluidd`.
[Full instructions](docs/installation.md#removal).

## Thanks

Built on Mainsail, Fluidd, Moonraker, Klipper, Kalico, Aldis, Katapult, Cartographer,
Esoterical, Klipper-EZFlash and hardware contributors.
[Credits and sources](docs/credits.md) | [GPL-3.0](LICENSE) | [Changelog](CHANGELOG.md)
