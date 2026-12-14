# Changelog

## Unreleased - UX Redesign - 2026-12-12

- Keep supported Klipper/Kalico revisions on their origin tracking branch after rollback. Back up the old branch tip, reject unpublished branch commits, and refresh Moonraker's Klipper updater after a successful host switch.

- Separate pending requests from active firmware jobs. Show live bulk progress below Devices only while running; retain completed output in Log.

- Offer confirmed bulk MCU downgrades after a host rollback, preferring Aldis with explicit allow_downgrade and retaining profile fallback. Show downgrade/mixed batch labels and exclude Cartographer as before.
- Replace Connection Copy/Close footer with a tooltip-labelled copy icon, HTTP clipboard fallback and printer.cfg membership status.
- Keep live operation output on its dedicated progress route, not below the Devices inventory. Hide/Close returns to the clean inventory; the header reopens a running operation and retained output stays in Log.
- Review 57 specific profiles against separate Esoterical USB/CAN menuconfig images and manufacturer instructions. Complete offsets, bootloaders, revision-specific CAN directions, LED/startup GPIOs and BOOTSEL/DFU continuation. Record image-source revisions/hashes and preserve source conflicts instead of guessing.
- Consolidate exact reviewed imports into 164 catalog choices with 17 compatibility aliases; retain all 181 source IDs. The current catalog has 98 unique complete MCU build configurations and 61 incomplete/family records; source review is not physical flash testing.
- Correct ERB V2 CAN RX0/TX1, PITB V1 direct no-bootloader RX14/TX13, PITB V2 Katapult RX9/TX8 and SB2040 V3 RX1/TX0. Keep ERB V1 direct USB. Preserve SD-card/vendor-tool methods for CDY and Gemini V3; exclude manual-only methods from Update All.
- Resolve the Leviathan V1.3 clock conflict in favor of its reviewed 25MHz screenshots and the Octopus MAX EZ USB screenshot offset conflict using the official 128KiB board configuration. Reject offsets unsupported by the selected CPU. Keep compatibility alias settings aligned with canonical profiles.
- Show all 181 hardware records, grouped as MCU, USB-CAN adapters and vendor firmware. Correct AFC/DragonDinghy manufacturers and Rodent's CNC classification; keep Esoterical as a documentation source only. Block adapters/vendor images from standard build, flash and bulk update paths, including Aldis selection.
- Merge duplicate MMB CAN V1.0/V2.0 imports into 179 visible catalog choices with all source links and original IDs retained as compatibility aliases. Preserve distinct CPU/revision/USB/CAN/bridge variants; add a repeatable duplicate audit.
- Supplement 58 incomplete records with pinned EZFlash reference CPU/clock/pin data and boot/reconnection instructions. Keep reference evidence separate from executable settings; list missing build fields per profile and do not infer bootloader offsets or enable flashing from name matches.
- Remove the redundant Firmware actions section from device details. Keep updates and saved-image rollback in their existing workflows, with Aldis downgrade alongside firmware selection.
- Use the board name as the single device heading, keep a compact processor/connection/version summary, place confirmation beside Hardware profile, and toggle device log output with Show/Hide.
- Remove the duplicate read-only Hardware confirmed checkbox; retain the persisted confirmation and the green status in the Hardware profile heading.
- Add official Klipper, Kalico main and experimental bleeding-edge-v2 channel choices with Apply. Update fast-forwards the tracking branch, including after a pinned rollback. Host changes use single-use reviewed plans, preserve untracked add-ons, retain Git backups and record exact previous commits/channels for History rollback. Channel changes back up printer configuration and install requirements only in the existing host virtual environment.
- Add supervised Update All with Aldis preferred per MCU and confirmed-profile build/flash fallback without Aldis. Exclude vendor firmware, update CAN bridges last, retain per-device results and stop at the first failure without retrying another engine.
- Consolidate device details into one page, remove the Advanced/device tab menu, show checked green hardware confirmation and explicit Aldis support/availability. Preserve old detail links as section targets.
- Restyle History with Today/Yesterday groups, an expandable Update All timeline, per-MCU result selection and operation/date filters. Keep a separate Log page for retained build/flash output. Menu order: Devices, Klipper, History, Hardware profiles, Log.
- Clarify host-project and Moonraker connection indicators with header tooltips. Remove the unused Sign out control without changing Moonraker authentication.
- Deduplicate current/archive manifests for the same firmware image and profile, preferring the immutable archive. Preserve different binaries/configurations and distinguish identical version labels by their image/config hash.
- Move the current firmware operation into Devices with one live output, collapsible details and retained recovery controls. Remove Activity from navigation.
- Preserve searchable History summaries and link them to the separate flash Log. Snapshot bounded, redacted MCU Manager log tails for future operations; older records without output remain available as summaries.
- Group Scan, Add device and Update all under Devices; expand setup inline instead of keeping a separate navigation item. Restore radar/indeterminate discovery progress and ensure manual scans run a fresh discovery after any pending background refresh.
- Restore BOOT/BOOT0 guidance in 23 imported STM32 profiles and their generator. Keep post-Katapult jumper removal/reconnection instructions expanded and visible; preserve USB IDs and quoted instructions in the fallback YAML reader.
- Remove the redundant History shortcut from Devices; keep the standalone history section.
- Confirm Cartographer V2, V3, V4.0, V4.1 or V4.2 explicitly and save the revision with the USB/CAN identity. V4.2 requires firmware 6.3.0 or later; V2 protocol conversion is not offered. Old Cartographer confirmations need a one-time revision review.
- Remove the Overview and Settings pages. Open Devices by default, redirect old page links there, and retain the compact theme control in the header.
- Replace workflow dialogs and mobile overlays with routed pages, browser history and device/operation deep links.
- Add staged hardware setup with board-specific boot instructions, fresh discovery and backend-verified USB Katapult continuation. Human hardware confirmation remains mandatory.
- Share firmware review pages, retain single-use server plans and restore operation output/recovery without replaying a flash. Show per-device Aldis results without confusing them with old manager jobs.
- Separate device, wizard, review and operation state; keep the embedded UI archived for explicit migration only. Update documentation and prebuilt GUI for the existing Moonraker Git updater.
- Verified locally: 273 browser tests, 46 unit tests, 303 backend tests (5 platform skips), TypeScript and production build. Real-printer acceptance remains required; no hardware was flashed during development.

## v0.2.0 Beta.4 - 2026-12-08

- Show Cartographer generation, reported hardware revision, running firmware and ADXL345/LIS2DW configuration bound to the probe MCU. Do not infer a physical sensor or V4 subrevision from firmware capabilities; unrelated toolhead accelerometers are excluded.
- Restore Cartographer firmware selection directly in device details, including older/full/Lite versions and the existing CAN, USB, conversion/reconnection and DFU actions. Reuse shared backend readiness and confirmation workflows instead of generic Klipper saved-image controls.
- Pass the exact selected image to Katapult status checks for CAN, USB-CAN bridges and USB application setup. Avoid comparing a toolhead with a stale default ~/klipper/out/klipper.bin. Preserve MCU, ELF and application-address checks.
- Hide the page activity strip while the operation dialog is open, so progress and output are visible in one place. Restore the retained page output after Hide/Close without stopping the operation.
- Restore tail scrolling when page output becomes visible again. Add running/finished browser regressions across all supported viewport sizes.

## v0.2.0 Beta.3 - 2026-12-08

- Confirm Cartographer hardware independently of local Klipper build readiness, offering only the compatible vendor USB/CAN profile. Keep the explicit human identity check.
- Widen host revision details, give the revision hash the full detail width and stack the detail pane on tablets.
- Prepare the server-bound legacy update plan before the single readable update review. Do not ask again with an internal command. Changed, expired or reused plans still fail closed.
- Extend regression coverage for vendor confirmation, desktop detail width and single-use confirmation behavior. Preserve dialog field-label spacing when scrolling.

## v0.2.0 Beta.2 - 2026-12-08

- Fix the standalone dialog adapter that collapsed firmware confirmations into a narrow column. Restore dialog headings and close controls.
- Keep long settings and output scrollable with action buttons inside the viewport, including Update All.
- Wrap hardware-settings actions and keep host-version tabs reachable on narrow mobile screens.
- Add browser regression coverage for all main pages, light/dark themes, version browsing and shared/device dialogs across desktop, tablet and mobile sizes. Tests use read-only demo data and never flash firmware.
- Derive the displayed GUI version and Moonraker client version from the same package version. Bundle the rebuilt panel with the backend as before.

## v0.2.0 Beta.1 - 2026-12-08

- Open MCU Manager from the Mainsail sidebar in a new tab; place its link between Machine and Wobblescope.
- Remove the standalone Advanced switch. Add a dedicated Klipper / Kalico page with separate recent commits, releases and branches, full commit subjects and read-only added/removed change previews.
- Keep revision selection independent of inventory refreshes, and bind a confirmed host switch to the exact originally selected target. Host changes still require idle checks and explicit confirmation.
- Fix Moonraker managed-service validation: use a whitespace-separated list containing only Moonraker and the project service name. An owned systemd alias and dependencies restart the worker and web service together without a separate updater.
- Keep newly fetched upstream revisions visible while browsing a pinned checkout. Retain the old embedded sources only as an archive.

## v0.2.0 Beta - 2026-12-08

- Add a standalone, responsive web application with Devices, History, Hardware profiles and Settings views, matching the Mainsail typography and using the supplied MCU icon.
- Reuse existing confirmed flash plans, DFU/Katapult wizard, Aldis Update/Update All and saved-artifact workflows. Keep the legacy embedded panel source available.
- Record completed MCU Manager operations and observed finished Aldis runs without executable job payloads. Do not invent missing historical versions or timestamps.
- Add Moonraker login, same-origin authenticated requests, read-only demo, profile-issue drafts and persistent activity output.
- Add the curl installer, Mainsail sidebar link and nginx integration. Keep a single `mcu-update-manager` Git updater for the backend, catalogue and committed standalone GUI; no printer-side frontend compilation.
- Serve only public UI files over a loopback-only read-only service. Restrictive Git checkout permissions do not require widening home/config permissions.
- Back up and remove detected legacy embedded Machine/Settings panels by restoring checksum-pinned official Mainsail 2.19.0 / Fluidd 1.38.1 files, preserving `config.json`. Archive the old Mainsail patch; default installation no longer adds a Machine panel.
- Validate nginx before reload, refuse printing/active firmware operations, preserve conflicting/manual installations, and roll back changed files on failure. Extend project-only uninstall to remove the standalone navigation/service.
- Recover a disabled backend using a valid external configuration and owned loader/worker, without reactivating a missing underscore-named include. Preserve existing settings and roll back if Moonraker fails to start.
- Recognize the exact older Mainsail test build used on Red by checking every published file hash, not merely its index filename; modified builds still require review.
- **Beta:** automated checks are not a substitute for real-printer/systemd validation. Custom nginx layouts, manual checkouts and other legacy frontend versions need review.

## v0.1.3 Beta - 2026-12-07

- Hide source-only catalog placeholders from hardware selection, while retaining saved selections for repair and preserving all profile IDs.
- Remove internal matching scores and misleading "unverified" labels from profile menus. Distinguish variants by MCU and communication mode; incomplete local configuration is not a judgment about upstream documentation.
- Do not recommend known incomplete records. Keep missing-setting and flash safety checks unchanged.
- Document browser-based discovery, initial DFU/BOOTSEL setup, Katapult flashing, Update All, progress and current limits. Explain the initial human check of board/revision/MCU/settings to prevent hardware misidentification.

## v0.1.2 Beta - 2026-12-06

- Fix nginx **403 Forbidden** after UI installation with restrictive `umask 077`: publish only owned static UI files as `0644` and their directories as `0755`.
- Preserve private `config.json`, printer configuration and directories outside the UI root. Keep the private umask for workers, backups and configuration.
- Normalize frontend archive file/directory permissions across Windows/Linux builds; restore original UI permissions on installer rollback.
- Add regression tests for archive modes and POSIX static-file publication. Fluidd still needs real-printer testing.

## v0.1.1 Beta - 2026-12-06

- Reviewed all 34 external audit findings and added fixes, safeguards and regression tests. This is not a security certification; hardware/systemd validation remains pending. See [audit follow-up](docs/audit-follow-up.md).
- Added protocol-v2 compatibility checks, single-use server-bound flash confirmations and a supervised worker independent of Moonraker restarts.
- Hardened physical device selection, firmware address/hash checks, build isolation, profile validation and installation rollback.
- Fluidd v1.38.1 beta integration, using the shared wizard with an authenticated active-printer socket adapter. **Real-printer testing is still required.**
- Keep native Fluidd Aldis updates; reset our panel on disconnect/printer changes and block actions during native updates.
- Frontend selection in the fresh installer, checked local bundle identity/protocol, and Fluidd UI restore support.
- Reproducible preparation/package scripts; no vendored Fluidd source tree.
- Install the matching backend and frontend together. Old protocol-v1 frontend bundles cannot flash with this backend. Updating only the backend through Moonraker does not install the new UI or worker service; existing installations need a reviewed migration.

## v0.1.0 Beta - 2026-12-05

Fresh-install naming: mcu-update-manager in the panel, software updates, user
configuration paths and API namespace. The beta UI and backend must be installed
together; old test builds are not compatible with this namespace.

### Added
- Add device reconnection instructions with board-specific or transport-aware guidance.
- STM32 application installation through a selected existing USB Katapult device,
  with processor and application-offset checks.
- Single available wizard choices are selected automatically without bypassing confirmation.
- Project-only uninstall preview and apply commands; dependencies and user data remain.
- Workflow, installation and Moonraker-update documentation.

### Fixed
- Discover unconfigured Klipper/Kalico devices, not just CAN bootloaders.
- Scan additional active CAN interfaces and preserve their interface in connection snippets.
- Distinguish application USB-CAN bridge settings from USB Katapult settings.
- Handle a completed DFU download followed by a leave error only with USB-port verification.
- Track the wizard's actual DFU operation and allow cancelling setup between writes.

### Release Status
- These changes are under printer testing; this is not a stable-release declaration.
- CAN Katapult and RP2040 application continuation in Add device remain incomplete.
- Backend/catalog Moonraker updates and compiled Mainsail UI are separate deliveries.
