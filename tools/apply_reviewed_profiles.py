"""Apply manually reviewed menuconfig values; never infer settings from names."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mcu_manager.profiles import load_profiles, load_simple_yaml
from mcu_manager.prepare_build import generate_klipper_dot_config
from mcu_manager.dfu_flash import generate_katapult_dot_config
from mcu_manager.hardware_options import processor_options

CAN = 'https://canbus.esoterical.online/toolhead_flashing/common_hardware/'
USB = 'https://usb.esoterical.online/hardware_config/'
ERB = 'https://github.com/FYSETC/FYSETC-ERB/tree/main/'


def rp(communication, rx=None, tx=None, offset='16KiB', startup=''):
    result = dict(firmware='klipper', architecture='rp2040', processor='RP2040',
                  communication=communication, bootloader_offset=offset,
                  gpio_pins_on_startup=startup, flash_chip='W25Q080 with CLKDIV 2')
    if communication != 'usb':
        result.update(can_rx_gpio=rx, can_tx_gpio=tx, can_bitrate='{{ can_bitrate }}')
    return result


def stm(processor, clock, communication, offset, rx=None, tx=None):
    result = dict(firmware='klipper', architecture='stm32', processor=processor,
                  clock_reference=clock, communication=communication, bootloader_offset=offset,
                  gpio_pins_on_startup='')
    if communication != 'canbus':
        result['usb_pins'] = 'PA11/PA12'
    if communication != 'usb':
        result.update(can_rx_pin=rx, can_tx_pin=tx, can_bitrate='{{ can_bitrate }}')
    return result


def boot(build, communication=None, led=None):
    result = {key: value for key, value in build.items() if key != 'gpio_pins_on_startup'}
    result.update(firmware='katapult', type='katapult', application_start_offset=build['bootloader_offset'],
                  communication=communication or build['communication'], support_double_click_reset=True)
    result.pop('bootloader_offset', None)
    if result['communication'] == 'usb':
        for key in ('can_rx_gpio', 'can_tx_gpio', 'can_rx_pin', 'can_tx_pin', 'can_bitrate'):
            result.pop(key, None)
        if result['architecture'] == 'stm32':
            result['usb_pins'] = 'PA11/PA12'
    if led:
        result['status_led_pin'] = led
    return result


def records():
    updates = []

    def add(ids, build, source, images=(), *, katapult=True, boot_comm=None, led=None, steps=None, note='', initial_method=None, flash_method=None):
        for identifier in ids:
            updates.append(dict(id=identifier, build=build, bootloader=boot(build, boot_comm, led) if katapult else {},
                                sources=[source, *images], steps=steps, note=note, initial_method=initial_method, flash_method=flash_method))

    add(['esoterical_can_mainboard_mellow_fly_micro4'], rp('usb_to_canbus_bridge', 'gpio4', 'gpio5'),
        'https://mellow.klipper.cn/en/docs/ProductDoc/MainBoard/fly-micro/fly-micro4/flash/firmware/?tab-0=can', boot_comm='usb',
        note='Mellow dynamic guide selects rp2040-usbcan-16k; USB bootloader is retained for bridge flashing.')
    add(['esoterical_can_toolhead_bigtreetech_ebb42_v1_2'], stm('STM32G0B1', '8MHz crystal', 'canbus', '8KiB', 'PB0', 'PB1'),
        CAN + 'BigTreeTech%20EBB42%20V1.2/README.html', [
            'https://user-images.githubusercontent.com/124253477/228764838-d75c7bc4-a27f-4c3a-b6c8-ef0e78f49f4f.png',
            'https://user-images.githubusercontent.com/124253477/221349102-cd2f4060-9c29-44aa-b722-9883262b2fc3.png'], led='PA13')
    add(['esoterical_can_toolhead_bigtreetech_sb2209_rp2040'], rp('canbus', 'gpio4', 'gpio5', startup='gpio26'),
        CAN + 'BigTreeTech%20SB2209%20(RP2040)/README.html', [
            'https://github.com/Esoterical/voron_canbus/assets/124253477/3b1a7a33-48ce-4136-8a0f-0aad49d65f76',
            'https://github.com/Esoterical/voron_canbus/assets/124253477/aac98e3a-472f-4934-9000-13de6e66849e'], led='gpio26')
    add(['esoterical_can_toolhead_bigtreetech_eddy_duo'], rp('canbus', 'gpio4', 'gpio5'),
        CAN + 'BigTreeTech%20Eddy%20Duo/README.html', [
            'https://github.com/user-attachments/assets/4f4add54-70fc-430f-8186-480cca7655fe',
            'https://github.com/user-attachments/assets/83382734-0ed1-4e6e-b48a-cfe9d895ecd1'])
    add(['esoterical_usb_toolhead_bigtreetech_eddy'], rp('usb'), USB + 'RP2040/BTT_Eddy.html', [
        'https://github.com/user-attachments/assets/ff273a27-ae53-494f-9ad0-a1b980130405',
        'https://github.com/user-attachments/assets/d3bfc319-0ae0-44b0-8426-a3e486e7138d'])
    add(['btt_ebb_sb2209_usb_v10', 'esoterical_usb_toolhead_bigtreetech_sb2209_usb'], rp('usb'),
        USB + 'RP2040/BTT_SB2209_USB.html', [
            'https://github.com/user-attachments/assets/2140cc3e-3536-4c25-82df-c137ec7bb7a0',
            'https://github.com/user-attachments/assets/08d8e876-2cbf-462c-98da-49e44e34b3bc'], led='gpio24')
    erb_steps = ['Power the board with 24V as specified by FYSETC and connect USB-C to the host.',
                 'Hold BOOTSEL, press RST for 0.5 seconds, release RST, wait 3 seconds, then release BOOTSEL.',
                 'Use Scan for devices in MCU Manager and select the RP2040 BOOTSEL device.']
    erb_v20_steps = ['With power disconnected, either leave JP2 (marked U5V and 5V on the back) open and supply 24V, or close JP2 to power the board from USB 5V. Do not connect 24V with JP2 closed. Connect USB-C to the host using a data cable.', *erb_steps[1:]]
    add(['fysetc_erb_v10_usb'], rp('usb', offset='No bootloader'), ERB + 'V1.0',
        ['https://user-images.githubusercontent.com/46523240/250621155-6161226d-e69b-42d0-9d05-fd7bc45cc3c5.png'],
        katapult=False, steps=erb_steps, note='Manufacturer documents direct USB firmware without Katapult.')
    add(['fysetc_erb_v20_usb'], rp('usb'), ERB + 'V2.0', [
        'https://raw.githubusercontent.com/FYSETC/FYSETC-ERB/main/V2.0/images/ERBv2_menuconfig_16kb_USB.png',
        'https://raw.githubusercontent.com/FYSETC/FYSETC-ERB/main/V2.0/images/ERBv2_katakulpt_menuconfig_USB.png'], led='gpio20', steps=erb_v20_steps)
    add(['fysetc_erb_v20_can'], rp('canbus', 'gpio0', 'gpio1'), ERB + 'V2.0', [
        'https://raw.githubusercontent.com/FYSETC/FYSETC-ERB/main/V2.0/images/ERBv2_menuconfig_16kb_CAN.png',
        'https://raw.githubusercontent.com/FYSETC/FYSETC-ERB/main/V2.0/images/ERBv2_katakulpt_menuconfig_CAN.png'], led='gpio20', steps=erb_v20_steps)
    add(['esoterical_can_toolhead_fysetc_pitb_v10'], rp('canbus', 'gpio14', 'gpio13', offset='No bootloader'),
        'https://github.com/FYSETC/FYSETC-PITB/tree/main/V1.0',
        ['https://raw.githubusercontent.com/FYSETC/FYSETC-PITB/main/V1.0/menu_config.png'], katapult=False,
        note='Manufacturer documents direct CAN firmware without Katapult; updates require physical BOOTSEL/USB access. Match the configured CAN bitrate.')
    add(['esoterical_usb_toolhead_fysetc_pitb_v10'], rp('usb', offset='No bootloader'),
        'https://github.com/FYSETC/FYSETC-PITB/tree/main/V1.0',
        ['https://raw.githubusercontent.com/FYSETC/FYSETC-PITB/main/V1.0/menu_config.png'], katapult=False,
        note='Direct USB variant uses the manufacturer V1 no-bootloader layout. Esoterical V1 USB page reuses V2 Katapult screenshots; those are not used to select an offset for this direct-flash profile.')
    add(['esoterical_can_toolhead_fysetc_pitb_v20'], rp('canbus', 'gpio9', 'gpio8'),
        CAN + 'Fysetc%20PITB%20V2.0/README.html', [
            'https://github.com/user-attachments/assets/6720f402-2459-491a-9a59-1621ab4daf52',
            'https://github.com/user-attachments/assets/1b2ca665-530b-4fe2-af33-27c62d4ca86e'], led='gpio15',
        steps=['Power off and fit the CAN-mode jumper shown in the PITB V2.0 guide; CAN-FD mode is not supported by Klipper.',
               'Disconnect the main CAN cable and connect the host to USB-C as shown in the guide.',
               'Hold BT0, press and release RST, wait five seconds, then release BT0.',
               'Use Scan for devices to find the RP2040 BOOTSEL device.'])
    add(['esoterical_usb_toolhead_fysetc_pitb_v20'], rp('usb'), USB + 'RP2040/Fysetc_PITB_V2.0.html', [
        'https://github.com/user-attachments/assets/e6d389e7-f3bc-4007-b657-e057c0f62b65',
        'https://github.com/user-attachments/assets/be91ccf4-f999-4779-9cea-00ed470e28de'], led='gpio15')
    add(['fysetc_sb_combo_v2'], stm('STM32F072', '12MHz crystal', 'canbus', '8KiB', 'PB8', 'PB9'),
        CAN + 'Fysetc%20SB%20Combo%20V2/README.html', [
            'https://github.com/user-attachments/assets/5225459f-11ff-4f76-9fb3-f3524aec2272',
            'https://github.com/user-attachments/assets/46e29e52-36ae-4390-965e-ef4caf0cb00d'], led='!PC13',
        note='Use the V2 cable, not the reversed-polarity SB1.3 cable. Set both mode switches UP for CAN before reconnecting.')
    add(['esoterical_usb_toolhead_fysetc_sb_combo_v2'], stm('STM32F072', '12MHz crystal', 'usb', '8KiB'),
        USB + 'STM32/Fysetc_SB_Combo_V2.html', [
            'https://github.com/user-attachments/assets/1b74e630-9896-4240-b50e-49419b0b0982',
            'https://github.com/user-attachments/assets/07166d06-09c7-46aa-8448-3f5f27e415df'], led='!PC13',
        note='Set both mode switches DOWN for USB. Use the V2 cable, not the SB1.3 cable.')
    add(['esoterical_can_toolhead_mks_thr36_v10'], rp('canbus', 'gpio8', 'gpio9'),
        CAN + 'MKS%20THR36%20V1.0/README.html', [
            'https://github.com/Esoterical/voron_canbus/assets/124253477/a7638805-f9f0-475a-abbb-1ce4f3d239aa',
            'https://github.com/Esoterical/voron_canbus/assets/124253477/9cd3358d-8c9f-4462-9521-9ed2f1ac15d7'])
    add(['esoterical_usb_toolhead_ldo_nitehawk36'], rp('usb', startup='!gpio8'), USB + 'RP2040/LDO_Nitehawk36.html', [
        'https://github.com/user-attachments/assets/c28f80ab-3460-401a-873b-43b6336ac004',
        'https://github.com/user-attachments/assets/195fe4be-9ed4-4638-aa19-e6fc934c3b22'], led='!gpio8')
    add(['mellow_fly_sb2040_v1_can', 'mellow_fly_sb2040_v2_can'], rp('canbus', 'gpio4', 'gpio5', startup='gpio24'),
        CAN + 'Mellow%20Fly%20SB2040/README.html', [
            'https://user-images.githubusercontent.com/124253477/228765757-5a8bab71-6f57-4467-8400-4bbb9d37e2f6.png',
            'https://user-images.githubusercontent.com/124253477/221348650-b9f2749e-0f3b-44b4-b34a-a57bd8beb706.png'], led='gpio24')
    add(['mellow_fly_407zg_usb'], stm('STM32F407', '8MHz crystal', 'usb', '32KiB'),
        'https://mellow-3d.github.io/fly_407zg_klipper_usb.html',
        ['https://mellow-3d.github.io/fly_407zg_canboot_usb.html'], initial_method='sdcard',
        note='Initial Katapult installation uses an SD-card deployment image per Mellow; not an STM32 DFU procedure. Existing USB firmware can be updated via its USB bootloader.')
    for version in ('2', '3'):
        add([f'mellow_fly_cdy_v{version}_usb'], stm('STM32F407', '8MHz crystal', 'usb', '32KiB'),
            f'https://mellow-3d.github.io/fly_cdyv{version}_klipper_usb.html', katapult=False,
            initial_method='sdcard', flash_method='sdcard',
            steps=['Build the selected Klipper/Kalico firmware.', 'Follow the linked Mellow SD-card procedure: use a FAT32 card and name the image firmware.bin.',
                   'Power off, insert the card, then power on and wait for the board bootloader to finish.'],
            note='Verified MCU/clock/32KiB stock-loader offset. Flashing is an SD-card operation, not automatic USB/Katapult flashing.')
    add(['mellow_fly_gemini_v2_usb'], stm('STM32F405', '8MHz crystal', 'usb', '32KiB'),
        'https://mellow-3d.github.io/fly-gemini_v2_klipper_mcu_usb.html', katapult=False,
        initial_method='vendor_documentation', flash_method='klipper_make_flash_usb',
        note='Mellow specifies STM32F405 in menuconfig but contains an F407 serial-path example. Do not copy that example as MCU identification. Initial bootloader installation requires the separate board guide.')
    add(['mellow_fly_gemini_v3_usb'], stm('STM32F405', '8MHz crystal', 'usb', '32KiB'),
        'https://mellow-3d.github.io/fly-gemini_v3_klipper_mcu_usb.html', katapult=False,
        initial_method='vendor_documentation', flash_method='vendor_tool',
        note='Mellow uses geminiv3-flash and a BOOT1-to-GND jumper after programming. The vendor flashing tool is not executed by this manager.')
    add(['mellow_fly_rrf_e3_pro_v3_usb'], stm('STM32F407', '8MHz crystal', 'usb', '32KiB'),
        'https://mellow-3d.github.io/fly_e3_pro_v3_klipper_usb.html', katapult=False,
        initial_method='vendor_documentation', flash_method='klipper_make_flash_usb',
        note='Mellow documents USB updates through Katapult; initial bootloader installation follows its separate board guide.')
    samples = json.loads((ROOT / 'docs/reviewed-menuconfig-images.json').read_text(encoding='utf-8'))
    samples += json.loads((ROOT / 'docs/reviewed-usb-mainboard-images.json').read_text(encoding='utf-8'))

    def sampled(identifier, title, mode, build, **kwargs):
        evidence = [item for item in samples if item['title'] == title and item['mode'] == mode]
        if {item['section'] for item in evidence} != {'Katapult Config', 'Klipper Config'}:
            raise ValueError(f'Missing reviewed screenshot pair: {title} {mode}')
        add([identifier], build, evidence[0]['guide'], [item['url'] for item in evidence], **kwargs)

    for mode, communication in [('CAN', 'canbus'), ('USB', 'usb')]:
        prefix = mode.lower()
        sampled(f'esoterical_{prefix}_toolhead_dragondinghy', 'DragonDinghy', mode,
                stm('STM32F072', '12MHz crystal', communication, '8KiB', 'PB8', 'PB9'), led='PA14')
        sampled(f'esoterical_{prefix}_toolhead_afc_lite_for_boxturtle', 'AFC-Lite for Boxturtle', mode,
                stm('STM32H723', '25MHz crystal', communication, '128KiB', 'PB8', 'PB9'), led='PA13')
    sampled('esoterical_can_toolhead_afc_pro', 'AFC-Pro', 'CAN',
            stm('STM32H723', '25MHz crystal', 'canbus', '128KiB', 'PB8', 'PB9'), led='PC10')
    for version, cpu, clock, offset in [('1_2', 'STM32F446', '12MHz crystal', '32KiB'), ('1_3', 'STM32H743', '25MHz crystal', '128KiB')]:
        title = 'LDO Leviathan v' + version.replace('_', '.')
        for mode, communication in [('CAN', 'usb_to_canbus_bridge'), ('USB', 'usb')]:
            sampled(f'esoterical_{mode.lower()}_mainboard_ldo_leviathan_v{version}', title, mode,
                    stm(cpu, clock, communication, offset, 'PB5', 'PB6'), boot_comm='usb', led='PE1')
    for mode, communication in [('CAN', 'usb_to_canbus_bridge'), ('USB', 'usb')]:
        sampled(f'esoterical_{mode.lower()}_mainboard_mellow_fly_d5p', 'Mellow FLY-D5P', mode,
                stm('STM32F072', '8MHz crystal', communication, '8KiB', 'PB8', 'PB9'), boot_comm='usb')
        sampled(f'esoterical_{mode.lower()}_mainboard_mks_monster8_v2', 'MKS Monster8 v2', mode,
                stm('STM32F407', '8MHz crystal', communication, '32KiB', 'PB8', 'PB9'), boot_comm='usb')
    sampled('esoterical_usb_toolhead_ldo_nitehawk_sb', 'LDO Nitehawk SB', 'USB', rp('usb', startup='!gpio8'), led='!gpio8')
    sampled('esoterical_can_toolhead_mellow_fly_sb2040v3', 'Mellow Fly SB2040v3', 'CAN',
            rp('canbus', 'gpio1', 'gpio0', startup='!gpio5'), led='!gpio5')
    usb_boards = [
        ('bigtreetech_kraken', 'BigTreeTech Kraken', 'STM32H723', '25MHz crystal', '128KiB', 'PA14'),
        ('bigtreetech_manta_e3ez', 'BigTreeTech Manta E3EZ', 'STM32G0B1', '8MHz crystal', '8KiB', 'PC7'),
        ('bigtreetech_manta_m5p_v10', 'BigTreeTech Manta M5P V1.0', 'STM32G0B1', '8MHz crystal', '8KiB', None),
        ('bigtreetech_manta_m8p_v1_1', 'BigTreeTech Manta M8P V1.1', 'STM32G0B1', '8MHz crystal', '8KiB', 'PA13'),
        ('bigtreetech_manta_m8p_v20', 'BigTreeTech Manta M8P V2.0', 'STM32H723', '25MHz crystal', '128KiB', 'PC3'),
        ('bigtreetech_octopus_max_ez', 'BigTreeTech Octopus Max EZ', 'STM32H723', '25MHz crystal', '128KiB', 'PA14'),
        ('bigtreetech_octopus_x7_troodon', 'BigTreeTech Octopus X7 (Troodon)', 'STM32F407', '8MHz crystal', '32KiB', 'PA13'),
        ('bigtreetech_skr_3', 'BigTreeTech SKR-3', 'STM32H723', '25MHz crystal', '128KiB', None),
        ('bigtreetech_skrat_v10', 'BigTreeTech SKRat v1.0', 'STM32G0B1', '8MHz crystal', '8KiB', 'PE2'),
        ('fysetc_spider_v10', 'Fysetc Spider V1.0', 'STM32F446', '12MHz crystal', '32KiB', 'PD3'),
        ('fysetc_spider_v2_2', 'Fysetc Spider v2.2', 'STM32F446', '12MHz crystal', '32KiB', 'PD3'),
        ('fysetc_spider_v2_3', 'Fysetc Spider v2.3', 'STM32F446', '12MHz crystal', '32KiB', 'PD3'),
        ('fysetc_spider_v30', 'Fysetc Spider v3.0', 'STM32F446', '12MHz crystal', '32KiB', 'PD3'),
        ('fysetc_spider_v30_h7', 'Fysetc Spider v3.0 H7', 'STM32H723', '25MHz crystal', '128KiB', 'PD3'),
        ('mellow_fly_super8', 'Mellow Fly-Super8', 'STM32F407', '8MHz crystal', '32KiB', None),
    ]
    for suffix, title, cpu, clock, offset, led in usb_boards:
        note = ''
        if suffix == 'bigtreetech_octopus_max_ez':
            note = 'Esoterical USB Klipper screenshot says 16KiB, contradicting its Katapult 128KiB screenshot. Official Klipper board config confirms STM32H723 / 128KiB / 25MHz / PA11-PA12; use 128KiB.'
        sampled('esoterical_usb_mainboard_' + suffix, title, 'USB', stm(cpu, clock, 'usb', offset), led=led, note=note)
        if note:
            updates[-1]['sources'].append('https://raw.githubusercontent.com/Klipper3d/klipper/master/config/generic-bigtreetech-octopus-max-ez.cfg')
    sampled('esoterical_usb_mainboard_bigtreetech_skr_pico', 'BigTreeTech SKR Pico', 'USB', rp('usb'))
    return updates


ALIASES = {
    'esoterical_can_mainboard_bigtreetech_kraken': 'esoterical_bigtreetech_kraken_usb_can_bridge',
    'esoterical_can_mainboard_bigtreetech_manta_e3ez': 'esoterical_bigtreetech_manta_e3ez_usb_can_bridge',
    'esoterical_can_mainboard_bigtreetech_manta_m5p_v10': 'esoterical_bigtreetech_manta_m5p_v10_usb_can_bridge',
    'esoterical_can_mainboard_bigtreetech_manta_m8p_v1_1': 'esoterical_bigtreetech_manta_m8p_v1_1_usb_can_bridge',
    'esoterical_can_mainboard_bigtreetech_manta_m8p_v20': 'esoterical_bigtreetech_manta_m8p_v20_usb_can_bridge',
    'esoterical_can_mainboard_bigtreetech_octopus_max_ez': 'esoterical_bigtreetech_octopus_max_ez_usb_can_bridge',
    'esoterical_can_mainboard_bigtreetech_octopus_pro_v1_1': 'esoterical_bigtreetech_octopus_pro_v1_1_usb_can_bridge',
    'esoterical_can_mainboard_bigtreetech_octopus_x7_troodon': 'esoterical_bigtreetech_octopus_x7_usb_can_bridge',
    'esoterical_can_mainboard_bigtreetech_skr_pico': 'esoterical_bigtreetech_skr_pico_usb_can_bridge',
    'esoterical_can_mainboard_bigtreetech_skrat_v10': 'esoterical_bigtreetech_skrat_v10_usb_can_bridge',
    'esoterical_can_mainboard_fysetc_spider_pro': 'esoterical_fysetc_spider_pro_usb_can_bridge',
    'esoterical_can_mainboard_mellow_fly_super8': 'mellow_fly_super8_usb_can_bridge',
    'esoterical_can_mainboard_mellow_fly_super8_pro_h723': 'mellow_fly_super8_pro_h723_usb_can_bridge',
    'btt_ebb_sb2209_can_rp2040': 'esoterical_can_toolhead_bigtreetech_sb2209_rp2040',
    'esoterical_usb_toolhead_bigtreetech_sb2209_usb': 'btt_ebb_sb2209_usb_v10',
}


def apply():
    profiles = {p.id: p for p in load_profiles([ROOT / 'profiles'])}
    updates = records()
    missing = {record['id'] for record in updates} | set(ALIASES) | set(ALIASES.values())
    missing -= profiles.keys()
    if missing:
        raise ValueError(f'Unknown reviewed IDs: {sorted(missing)}')
    for record in updates:
        profile = profiles[record['id']]
        build, bootloader = record['build'], record['bootloader']
        generate_klipper_dot_config(build)
        if bootloader:
            generate_katapult_dot_config(bootloader)
        data = load_simple_yaml(profile.path)
        data['build'] = build
        data.pop('update', None)
        data.pop('bootloader', None)
        if bootloader:
            data['bootloader'] = bootloader
        data['match']['chips'] = processor_options()[build['processor']]['chips']
        # Replace obsolete/flattened Esoterical and Mellow guide URLs, retaining manufacturer sources.
        retained = [url for url in data['source'] if not any(domain in url for domain in ('esoterical.online', 'mellow-3d.github.io'))]
        data['source'] = list(dict.fromkeys([record['sources'][0], *retained, *record['sources'][1:]]))
        method = record['initial_method'] or ('rp2040_bootsel_make_flash' if build['architecture'] == 'rp2040' else 'dfu_util')
        initial = data.setdefault('initial_flash', {})
        initial['method'] = method
        if method in {'rp2040_bootsel_make_flash', 'dfu_util'}:
            initial['boot_vid_pid' if build['architecture'] == 'rp2040' else 'dfu_vid_pid'] = '2e8a:0003' if build['architecture'] == 'rp2040' else '0483:df11'
        else:
            initial.pop('boot_vid_pid', None)
            initial.pop('dfu_vid_pid', None)
        if record['steps']:
            initial['physical_steps'] = record['steps']
        if bootloader:
            initial['after_katapult_steps'] = [
                'Power off before changing cables or jumpers. Remove the BOOT/BOOT0 jumper if it was fitted; release the BOOT button.',
                'Follow the board guide for the USB power jumper and any USB/CAN mode switch.',
                ('Disconnect USB, reconnect CAN and board power, then run Scan for devices to find CAN Katapult.'
                 if bootloader['communication'] == 'canbus' else
                 'Reconnect USB and board power as required by the guide, then run Scan for devices to find USB Katapult.'),
                'Continue in the wizard to flash Klipper/Kalico; installing Katapult alone does not complete the firmware setup.',
            ]
            if profile.id == 'fysetc_erb_v20_can':
                initial['after_katapult_steps'][1] = 'For 24V operation, open JP2 (marked U5V and 5V) with power disconnected. Close JP1 (120R) only if the board needs CAN termination at the end of the bus.'
                initial['after_katapult_steps'][3] = "Select the reconnected board's CAN UUID, confirm the hardware, then build and flash Klipper/Kalico; installing Katapult alone does not complete the firmware setup."
        else:
            initial.pop('after_katapult_steps', None)
        communication = build['communication']
        data['flash'] = {'method': record['flash_method'] or ('usb_katapult_or_make_flash' if communication == 'usb_to_canbus_bridge' else
                         'can_katapult' if communication == 'canbus' and bootloader else
                         'rp2040_bootsel_only' if communication == 'canbus' else 'klipper_make_flash_usb')}
        data.setdefault('notes', {})['review_20261213'] = record['note'] or 'Klipper and bootloader settings transcribed from the linked menuconfig screenshots.'
        data['notes'].pop('limitation', None)
        data['notes'].pop('caution', None)
        reference = data.get('reference') or {}
        conflicts = {key: {'reference': value, 'reviewed': build[key]} for key, value in (reference.get('settings') or {}).items()
                     if key in build and value != build[key] and key in {'processor', 'clock_reference'}}
        if conflicts:
            data['notes']['reference_conflicts'] = conflicts
            reference['notes'] = 'EZFlash reference differs from reviewed source images: ' + json.dumps(conflicts, sort_keys=True)
        if isinstance(reference.get('instructions'), dict):
            reference['instructions'].pop('post_bootloader', None)
        Path(profile.path).write_text(json.dumps(data, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
        print(profile.id)
    # These imported entries link the same guide/board/mode as an existing exact profile.
    # Keep IDs for repair of old confirmations; new selections use the canonical entry.
    for identifier, canonical in ALIASES.items():
        data = load_simple_yaml(profiles[identifier].path)
        if canonical not in profiles or identifier == canonical:
            raise ValueError('Invalid reviewed alias')
        data['alias_of'] = canonical
        active = load_simple_yaml(profiles[canonical].path)
        for field in ('build', 'bootloader', 'initial_flash', 'flash', 'update'):
            data.pop(field, None)
            if field in active:
                data[field] = active[field]
        data['match'] = {**data.get('match', {}), **{key: active['match'][key] for key in ('chips', 'transports') if key in active['match']}}
        data['source'] = list(dict.fromkeys([*data['source'], *active['source']]))
        Path(profiles[identifier].path).write_text(json.dumps(data, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
        print(identifier + ' -> ' + canonical)
    for identifier in ('esoterical_bigtreetech_skr_pico_usb_can_bridge', 'esoterical_can_mainboard_bigtreetech_skr_pico', 'mellow_fly_sb2040_v2_usb'):
        data = load_simple_yaml(profiles[identifier].path)
        data['bootloader']['application_start_offset'] = '16KiB'
        generate_katapult_dot_config(data['bootloader'])
        Path(profiles[identifier].path).write_text(json.dumps(data, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
        print(identifier + ': explicit Katapult 16KiB application offset')
    write_review_report(updates)


def write_review_report(updates):
    from mcu_manager.profiles import automatic_build_ready
    current = load_profiles([ROOT / 'profiles'])
    choices = [profile for profile in current if not profile.alias_of]
    complete = [profile for profile in choices if profile.category == 'mcu' and automatic_build_ready(profile.build)]
    pending = [profile for profile in choices if profile.category == 'mcu' and not automatic_build_ready(profile.build)]
    lines = ['# Menuconfig Review - 2026-12-13', '',
             f'{len(updates)} specific profiles reviewed in this pass. {len(current)} source IDs / {len(choices)} catalog choices; {len(complete)} unique complete MCU build configurations; {len(pending)} unique MCU records remain incomplete or require exact-profile selection.', '',
             'Settings were transcribed from separate USB/CAN screenshots and manufacturer instructions. This is source/configuration review, not a physical-board flash test. Hardware revision and MCU confirmation remain mandatory.', '',
             'CAN-labelled mainboard guides often describe USB-CAN bridge firmware with a USB Katapult bootloader. They are not native CAN bootloader configurations.', '',
             '## Source Conflicts and Special Methods', '',
             '- ERB V2 supports USB and CAN. Manufacturer screenshots specify CAN RX GPIO0 / TX GPIO1, Katapult, 16KiB.',
             '- ERB V1 is direct USB with no bootloader. PITB V1 uses the manufacturer no-bootloader layout; its CAN pins are RX14/TX13. Direct-CAN updates require physical BOOTSEL/USB access.',
             '- Esoterical PITB V1 USB page reuses V2 screenshots. Those screenshots are not used to select the V1 offset.',
             '- PITB V2 CAN is RX9/TX8; SB2040 V1/V2 is RX4/TX5 with startup GPIO24, while V3 is RX1/TX0 with startup !GPIO5.',
             '- Leviathan V1.3: USB and CAN/bridge images both show 25MHz, unlike the 12MHz EZFlash reference. Active build uses 25MHz and the discrepancy is retained in profile notes.',
             '- Octopus MAX EZ: Esoterical USB Klipper screenshot shows 16KiB but its bootloader image shows 128KiB. [Official board configuration](https://raw.githubusercontent.com/Klipper3d/klipper/master/config/generic-bigtreetech-octopus-max-ez.cfg) confirms 128KiB; the generator now rejects 16KiB for STM32H723.',
             '- CDY V2/V3 use SD-card firmware.bin. Gemini V3 uses the manufacturer geminiv3-flash tool and BOOT1 procedure. These are not silently replaced with a DFU/Katapult workflow or included in Update All.',
             '- Generic Octopus and SKR-3 EZ family entries remain non-flashable until an exact CPU variant is selected. A screenshot showing one CPU is not proof that all revisions use it.', '',
             '## Reviewed Settings', '',
             '| Profile | MCU / clock | Klipper offset | Application mode / CAN RX-TX | Katapult mode / LED | Method |',
             '| --- | --- | --- | --- | --- | --- |']
    by_id = {profile.id: profile for profile in current}
    for record in updates:
        profile = by_id[record['id']]
        build, bootloader = profile.build, profile.bootloader
        pair = '/'.join(str(build.get(key + '_pin') or build.get(key + '_gpio') or '-') for key in ('can_rx', 'can_tx'))
        lines.append(f"| `{profile.id}` | {build['processor']} / {build.get('clock_reference', 'internal RP2040 reference')} | {build['bootloader_offset']} | {build['communication']} {pair if build['communication'] != 'usb' else ''} | {bootloader.get('communication', 'none')} / {bootloader.get('status_led_pin', 'disabled')} | {profile.flash['method']} |")
    lines += ['', '## Evidence', '',
              '- [USB / CAN guide index, pinned revisions](esoterical-usb-can-review.md)',
              '- [Reviewed screenshot URLs and SHA256](reviewed-menuconfig-images.json)',
              '- [USB mainboard screenshot URLs and SHA256](reviewed-usb-mainboard-images.json)',
              '- Full per-profile source links are retained in each profile file.',
              '- [Remaining incomplete records](incomplete-hardware-profiles.md)', '']
    (ROOT / 'docs/menuconfig-review-20261213.md').write_text('\n'.join(lines), encoding='utf-8')


if __name__ == '__main__':
    apply()
