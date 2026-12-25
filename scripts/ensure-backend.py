#!/usr/bin/env python3
"""Activate the current backend without reviving an obsolete/missing include."""
from __future__ import annotations

import argparse
import ast
import configparser
from datetime import datetime
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from install_safety import request, report_cartographer
from install_safety import install_interrupt_handlers, recover_step
from mcu_manager.web_installation import unit_dependency, project_alias


def same_loader(source, canonical):
    def tree(value):
        result = ast.parse(value)
        if result.body and isinstance(result.body[0], ast.Expr) and isinstance(result.body[0].value, ast.Constant) and isinstance(result.body[0].value.value, str):
            result.body.pop(0)
        return ast.dump(result, include_attributes=False)
    return tree(source) == tree(canonical)


def select_config(home, repo):
    candidates = [home / 'printer_data/config/mcu-manager/mcu-manager.cfg',
                  home / 'printer_data/config/mcu_manager/mcu_manager.cfg',
                  repo / 'mcu_manager.cfg', repo / 'mcu-manager.cfg']
    for candidate in candidates:
        if not candidate.exists():
            continue
        if candidate.is_symlink():
            raise ValueError('Aliased backend configuration needs manual review.')
        text = candidate.read_text()
        parsed = configparser.RawConfigParser()
        parsed.read_string(text)
        if not parsed.has_section('mcu_manager') or any(section.startswith('include ') for section in parsed.sections()):
            raise ValueError('Backend configuration structure needs manual review.')
        configured = parsed.get('mcu_manager', 'repo_path', fallback='~/mcu-manager')
        configured_path = home / configured[2:] if configured.startswith('~/') else Path(configured)
        if configured_path.resolve() != repo.resolve() or not parsed.getboolean('mcu_manager', 'enabled', fallback=True):
            raise ValueError('Existing backend configuration is disabled or belongs to another checkout.')
        return candidate, text
    raise ValueError('No valid backend configuration found; nothing was created from guesses.')


def inline_config(original, config_text, home, repo):
    owned = {
        str(home / 'printer_data/config/mcu-manager/mcu-manager.cfg'),
        '~/printer_data/config/mcu-manager/mcu-manager.cfg',
        str(repo / 'mcu-manager.cfg'), '~/mcu-manager/mcu-manager.cfg',
    }
    result = []
    for line in original.splitlines(keepends=True):
        match = re.fullmatch(r'\s*\[include\s+([^\]]+)\]\s*', line)
        if match and match.group(1).strip() in owned:
            continue
        result.append(line)
    content = ''.join(result)
    inline = re.findall(r'^\s*\[mcu_manager\]\s*$', content, re.M | re.I)
    if len(inline) > 1:
        raise ValueError('Multiple MCU Manager sections need manual review.')
    if inline:
        return content
    parsed = configparser.RawConfigParser()
    parsed.read_string(config_text)
    if parsed.sections() != ['mcu_manager']:
        raise ValueError('Backend configuration must contain only the MCU Manager section.')
    return content.rstrip() + '\n\n' + config_text.strip() + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if os.name != 'posix' or os.geteuid() == 0:
        raise ValueError('Run as your normal printer user, not root.')
    os.umask(0o077)
    home = Path.home()
    if REPO != home / 'mcu-manager':
        raise ValueError('Expected the maintained ~/mcu-manager checkout.')
    panel = runpy.run_path(str(REPO / 'scripts/install-panel.py'))
    run, idle, Changes = panel['run'], panel['idle'], panel['Changes']
    idle()
    configuration = request('/server/config')['config']
    active = configuration.get('mcu_manager')
    if active is not None and (not isinstance(active, dict) or Path(active.get('repo_path', '')).expanduser().resolve() != REPO):
        raise ValueError('Active backend belongs to a different checkout.')
    conf = home / 'printer_data/config/moonraker.conf'
    original_conf = conf.read_text()
    inline_present = bool(re.search(r'^\s*\[mcu_manager\]\s*$', original_conf, re.M | re.I))
    if inline_present:
        source, config_text = None, ''
    else:
        source, config_text = select_config(home, REPO)
        if active is not None:
            parsed = configparser.RawConfigParser(interpolation=None)
            parsed.read_string(config_text)
            for key, value in parsed.items('mcu_manager'):
                if key in active and str(active[key]).strip() != value.strip():
                    raise ValueError(f'Active MCU Manager setting {key} differs from the selected file; manual review required.')
    updated_conf = inline_config(original_conf, config_text, home, REPO)
    if active is not None and not inline_present and updated_conf.count('[include ') == original_conf.count('[include '):
        raise ValueError('Active MCU Manager configuration is not attached through a recognized include; preserve it for manual review.')
    component = home / 'moonraker/moonraker/components/mcu_manager.py'
    entry = REPO / 'moonraker_component_entry.py'
    if component.is_symlink():
        if component.resolve() != entry:
            raise ValueError('Existing component link points to another checkout.')
    elif component.exists() and not same_loader(component.read_text(), entry.read_text()):
        raise ValueError('Existing component is not the known project loader; preserving it.')
    user = run('id', '-un', capture_output=True, text=True).stdout.strip()
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*', user):
        raise ValueError('Unsupported service user.')
    python = home / 'moonraker-env/bin/python'
    worker = Path('/etc/systemd/system/mcu-manager-worker.service')
    command = f'ExecStart={python} -m mcu_manager.worker --journal {REPO}/cache/operation.json\n'
    panel['safe_root_file'](worker)
    new_worker = not worker.exists()
    if new_worker:
        load = subprocess.run(['systemctl', 'show', '-p', 'LoadState', '--value', 'mcu-manager-worker'], capture_output=True, text=True).stdout.strip()
        if load != 'not-found':
            raise ValueError('An unexpected worker unit exists elsewhere; it was not replaced.')
    elif '# Managed by mcu-manager\n' not in worker.read_text() or f'WorkingDirectory={REPO}\n' not in worker.read_text() or command not in worker.read_text():
        raise ValueError('Existing worker is not owned by this checkout.')
    alias = Path('/etc/systemd/system/mcu-manager.service')
    alias_existed = project_alias(alias, worker)
    report_cartographer()
    if args.dry_run:
        print('Backend plan: preserve settings from', source or conf, '; ensure owned loader/worker and inline configuration.')
        return
    run('sudo', '-v')
    backup = home / 'mcu-manager-backups' / ('backend-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    backup.mkdir(parents=True)
    print('Backend backup:', backup)
    changes = Changes(backup)
    services = home / 'printer_data/moonraker.asvc'
    was_active = subprocess.run(['systemctl', 'is-active', '--quiet', 'mcu-manager-worker'], check=False).returncode == 0
    was_enabled = subprocess.run(['systemctl', 'is-enabled', '--quiet', 'mcu-manager-worker'], check=False).returncode == 0
    linked = False
    idle()
    if conf.read_text() != original_conf or (source is not None and source.read_text() != config_text):
        raise ValueError('Backend configuration changed during checks; retry after reviewing it.')
    if component.is_symlink() and component.resolve() != entry or component.exists() and not component.is_symlink() and not same_loader(component.read_text(), entry.read_text()):
        raise ValueError('Component loader changed during checks; nothing was overwritten.')
    try:
        if updated_conf != original_conf:
            changes.write(conf, updated_conf.encode())
        if not component.is_symlink():
            if component.exists():
                changes.remove(component)
            component.symlink_to(entry)
            linked = True
        if new_worker:
            content = (f'# Managed by mcu-manager\n[Unit]\nDescription=mcu-manager operation worker\nAfter=moonraker.service\n\n'
                       f'[Service]\nType=simple\nUser={user}\nWorkingDirectory={REPO}\nUMask=0077\n{command}'
                       'Restart=on-failure\nRestartSec=5\nKillMode=mixed\nTimeoutStopSec=infinity\n\n[Install]\nWantedBy=multi-user.target\n')
        else:
            content = worker.read_text()
        content = unit_dependency(content, 'Install', 'Alias', 'mcu-manager.service')
        if new_worker or content != worker.read_text():
            changes.write(worker, content.encode(), 0o644, True)
        lines = services.read_text().splitlines() if services.exists() else []
        for name in ('mcu-manager-worker', 'mcu-manager'):
            if name not in lines:
                lines.append(name)
        changes.write(services, ('\n'.join(lines) + '\n').encode())
        run('sudo', 'systemctl', 'daemon-reload')
        run('sudo', 'systemctl', 'enable', 'mcu-manager-worker')
        if not project_alias(alias, worker):
            raise ValueError('Project service alias was not created.')
        run('sudo', 'systemctl', 'restart', 'mcu-manager-worker')
        run('sudo', 'systemctl', 'restart', 'moonraker')
        for _ in range(40):
            try:
                protocol = request('/machine/mcu-manager/protocol')
                if protocol.get('api_version') == 2 and protocol.get('worker_ready') is True:
                    idle()
                    break
            except Exception:
                pass
            time.sleep(1)
        else:
            raise ValueError('The backend did not become ready; restoring the previous working Moonraker configuration.')
    except BaseException:
        if new_worker:
            recover_step(run, 'sudo', 'systemctl', 'disable', '--now', 'mcu-manager-worker')
        if linked:
            recover_step(component.unlink, missing_ok=True)
        recover_step(changes.rollback)
        if not alias_existed and alias.is_symlink():
            if recover_step(project_alias, alias, worker):
                recover_step(run, 'sudo', 'rm', '--', alias)
        recover_step(run, 'sudo', 'systemctl', 'daemon-reload')
        if not new_worker:
            recover_step(run, 'sudo', 'systemctl', 'enable' if was_enabled else 'disable', 'mcu-manager-worker')
            recover_step(run, 'sudo', 'systemctl', 'start' if was_active else 'stop', 'mcu-manager-worker')
        recover_step(run, 'sudo', 'systemctl', 'restart', 'moonraker')
        raise
    print('Backend ready. Existing hardware settings/data were preserved; no firmware was flashed.')


if __name__ == '__main__':
    install_interrupt_handlers()
    try:
        main()
    except Exception as error:
        print('Backend setup stopped: ' + str(error), file=sys.stderr)
        sys.exit(1)
