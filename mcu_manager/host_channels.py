"""Reviewed official host channels, preserving the existing checkout and add-ons."""
from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
import uuid

from .io_utils import atomic_write_json

CHANNELS = {
    'klipper': ('https://github.com/Klipper3d/klipper.git', 'master', 'Klipper'),
    'kalico': ('https://github.com/KalicoCrew/kalico.git', 'main', 'Kalico'),
    'kalico-bleeding-edge-v2': ('https://github.com/KalicoCrew/kalico.git', 'bleeding-edge-v2', 'Kalico bleeding-edge-v2'),
}


def updater_target(root):
    """Resolve only official origins and published channel branches, never a fork."""
    from .firmware_source import run_git
    remote = checked(root, 'remote', 'get-url', 'origin').lower().removesuffix('.git')
    candidates = [(url, name) for url, name, _ in CHANNELS.values()
                  if url.lower().removesuffix('.git') == remote]
    if not candidates:
        return None
    branch = checked(root, 'branch', '--show-current')
    if not branch:
        # Recovery needs the correct primary branch even before HEAD is repaired.
        saved = run_git(root, ['config', '--get', 'mcuManager.branch'])
        branch = saved.stdout.strip() if saved.ok else candidates[0][1]
    for url, name in candidates:
        if branch == name and run_git(root, ['show-ref', '--verify', '--quiet',
                                              'refs/remotes/origin/' + name]).ok:
            return url, name
    return None


def checked(root, *args):
    from .firmware_source import run_git, redact_git_message
    result = run_git(root, list(args))
    if not result.ok:
        raise ValueError(redact_git_message(result.stderr.strip() or result.stdout.strip() or 'Git command failed'))
    return result.stdout.strip()


def backup_host(root, active, selected):
    git_dir = Path(checked(root, 'rev-parse', '--absolute-git-dir'))
    backup = git_dir / 'mcu-manager-backups' / uuid.uuid4().hex
    backup.mkdir(parents=True)
    config = git_dir / 'config'
    if config.is_file():
        shutil.copy2(config, backup / 'git-config')
    current = checked(root, 'rev-parse', 'HEAD')
    checked(root, 'update-ref', f'refs/mcu-manager/backups/{backup.name}', current)
    atomic_write_json(backup / 'host.json', {
        'commit': current, 'selected': selected, 'branch': active.get('branch'),
        'channel': active.get('channel'), 'remote': active.get('remote'),
    })
    return str(backup)


def check_tracking_target(root, branch, selected, upstream):
    """Only rewind a branch whose tip and target are both published upstream."""
    from .firmware_source import run_git
    if not run_git(root, ['merge-base', '--is-ancestor', selected, upstream]).ok:
        raise ValueError(f'The selected revision is not on origin/{branch}. Select the matching host channel.')
    local = f'refs/heads/{branch}'
    if run_git(root, ['show-ref', '--verify', '--quiet', local]).ok:
        if not run_git(root, ['merge-base', '--is-ancestor', local, upstream]).ok:
            raise ValueError(f'{branch} contains local or divergent commits. The branch was not changed.')
        tracking = checked(root, 'for-each-ref', '--format=%(upstream)', local)
        if tracking and tracking != f'refs/remotes/origin/{branch}':
            raise ValueError(f'{branch} tracks a different upstream. The branch was not changed.')


def checkout_tracking_target(root, branch, selected, backup):
    from .firmware_source import run_git
    upstream = f'refs/remotes/origin/{branch}'
    check_tracking_target(root, branch, selected, upstream)
    if checked(root, 'status', '--porcelain', '--untracked-files=no'):
        raise ValueError('Tracked files changed during the host switch.')
    local = run_git(root, ['rev-parse', '--verify', f'refs/heads/{branch}'])
    if local.ok:
        checked(root, 'update-ref', f'refs/mcu-manager/backups/{Path(backup).name}-branch', local.stdout.strip())
    # -B moves the local tip only if checkout succeeds; never force the working tree.
    checked(root, 'checkout', '--no-overwrite-ignore', '-B', branch, selected)
    checked(root, 'branch', '--set-upstream-to', f'origin/{branch}', branch)
    checked(root, 'config', 'mcuManager.branch', branch)
    if checked(root, 'symbolic-ref', 'HEAD') != f'refs/heads/{branch}' or checked(root, 'rev-parse', 'HEAD') != selected:
        raise ValueError('The selected branch changed during checkout.')


def prepare_channel(root, firmware_ref):
    pieces = firmware_ref.split(':')
    if len(pieces) not in {2, 3} or pieces[0] not in {'channel', 'host-commit'}:
        raise ValueError('Invalid host channel selection')
    channel = pieces[1]
    if channel not in CHANNELS or (pieces[0] == 'host-commit') != (len(pieces) == 3):
        raise ValueError('Select an official firmware channel')
    remote, branch, label = CHANNELS[channel]
    tracking = f'refs/remotes/mcu-manager/{channel}'
    commit = pieces[2] if len(pieces) == 3 else None
    if commit is not None and not re.fullmatch(r'[a-f0-9]{40}', commit):
        raise ValueError('A full recorded host commit is required')
    recorded = False
    if commit:
        git_dir = Path(checked(root, 'rev-parse', '--absolute-git-dir'))
        for backup in (git_dir / 'mcu-manager-backups').glob('*/host.json'):
            try:
                previous = json.loads(backup.read_text())
                recorded |= previous.get('commit') == commit and previous.get('channel') == channel
            except (OSError, ValueError, AttributeError):
                continue
    try:
        checked(root, 'fetch', '--no-tags', remote, f'refs/heads/{branch}:{tracking}')
        fetch_missing_tags(root, remote)
    except ValueError:
        if not recorded:
            raise
    commit = commit or checked(root, 'rev-parse', tracking)
    if not re.fullmatch(r'[a-f0-9]{40}', commit):
        raise ValueError('A full recorded host commit is required')
    checked(root, 'rev-parse', '--verify', '--end-of-options', f'{commit}^{{commit}}')
    # A recorded commit must belong to this official channel, not an arbitrary repository.
    if not recorded:
        checked(root, 'merge-base', '--is-ancestor', commit, tracking)
    from .firmware_source import run_git
    remote_head = run_git(root, ['rev-parse', '--verify', tracking])
    return {'kind': 'channel' if len(pieces) == 2 else 'host_commit', 'channel': channel,
            'remote': remote, 'branch': branch, 'commit': commit, 'checkout_ref': commit,
            'remote_commit': remote_head.stdout.strip() if remote_head.ok else commit,
            'requested': firmware_ref, 'label': label, 'pinned': len(pieces) == 3}


def fetch_missing_tags(root, remote):
    """Keep the vendor's version labels without overwriting existing fork tags."""
    existing = set(checked(root, 'for-each-ref', '--format=%(refname)', 'refs/tags').splitlines())
    refs = [line.split('\t', 1)[1] for line in checked(root, 'ls-remote', '--tags', '--refs', remote).splitlines() if '\t' in line]
    missing = [f'{ref}:{ref}' for ref in refs if ref not in existing]
    if missing:
        checked(root, 'fetch', '--no-tags', remote, *missing)


def install_requirements(root, info):
    python = Path(str(info.get('python_path') or ''))
    if not python.is_absolute() or not python.is_file():
        raise ValueError('Cannot identify the running host Python environment')
    probe = subprocess.run([str(python), '-c', 'import sys; print(sys.prefix != sys.base_prefix)'],
                           capture_output=True, text=True, timeout=15, check=False)
    if probe.returncode or probe.stdout.strip() != 'True':
        raise ValueError('Host dependencies may only be installed in its virtual environment')
    requirements = root / 'scripts/klippy-requirements.txt'
    if not requirements.is_file():
        raise ValueError('The selected source has no Klipper requirements file')
    result = subprocess.run([str(python), '-m', 'pip', 'install', '-r', str(requirements)],
                            capture_output=True, text=True, timeout=600, check=False)
    if result.returncode:
        raise ValueError('Host dependency installation failed. Klipper remains stopped; inspect its Python environment before recovery.')


def switch_channel(*, root, active, firmware_ref, execute, restart_host, moonraker_url,
                   expected_current=None, expected_selected=None):
    from .firmware_source import compare_revisions, inspect_firmware_repo, FirmwareRepoOptions
    from .firmware_source import verify_host_preflight, verify_running_host, service_command, moonraker_info
    target = prepare_channel(root, firmware_ref)
    comparison = compare_revisions(root, target['commit'])
    result = {'action': 'switch_firmware_ref', 'status': 'planned', 'execute': execute,
              'project': 'kalico' if target['channel'].startswith('kalico') else 'klipper',
              'repository': {'path': str(root), 'current_version': active.get('version'),
                             'current_full_head': comparison['current'], 'channel': active.get('channel')},
              'target': target, 'comparison': comparison, 'restart_host': restart_host}
    if active.get('tracked_dirty'):
        return {**result, 'status': 'blocked', 'message': 'Tracked source changes must be resolved before changing firmware channels.'}
    if not execute:
        return result
    if (expected_current and comparison['current'] != expected_current) or (expected_selected and target['commit'] != expected_selected):
        return {**result, 'status': 'blocked', 'message': 'Host or channel changed after review. Review a new plan.'}
    if not restart_host:
        return {**result, 'status': 'blocked', 'message': 'A channel change must include host preflight and restart.'}
    stopped = False
    try:
        check_tracking_target(root, target['branch'], target['commit'], target['remote_commit'])
        verify_host_preflight(root, moonraker_url)
        info = moonraker_info(moonraker_url)
        if checked(root, 'rev-parse', 'HEAD') != comparison['current']:
            raise ValueError('Host source changed during preflight; review a new plan')
        result['backup'] = backup_host(root, active, target['commit'])
        # Preserve the configuration as well as the original Git revision/configuration.
        config = Path(str(info.get('config_file') or ''))
        if not config.is_file():
            raise ValueError('Cannot back up the running printer configuration')
        backup = Path(result['backup']) / 'printer-config'
        for file in config.parent.rglob('*.cfg'):
            if file.is_symlink() or not file.is_file() or '.git' in file.relative_to(config.parent).parts:
                continue
            destination = backup / file.relative_to(config.parent)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, destination)
        if checked(root, 'rev-parse', 'HEAD') != comparison['current'] or checked(root, 'status', '--porcelain', '--untracked-files=no'):
            raise ValueError('Host source changed while creating the backup; review a new plan')
        service_command('stop')
        stopped = True
        if checked(root, 'rev-parse', 'HEAD') != comparison['current'] or checked(root, 'status', '--porcelain', '--untracked-files=no'):
            raise ValueError('Host source changed while stopping Klipper; inspect the backup before recovery')
        checked(root, 'remote', 'set-url', 'origin', target['remote'])
        checked(root, 'update-ref', f"refs/remotes/origin/{target['branch']}", target['remote_commit'])
        checkout_tracking_target(root, target['branch'], target['commit'], result['backup'])
        checked(root, 'config', 'mcuManager.channel', target['channel'])
        if checked(root, 'rev-parse', 'HEAD') != target['commit'] or checked(root, 'status', '--porcelain', '--untracked-files=no'):
            raise ValueError('The channel checkout changed unexpectedly; Klipper remains stopped')
        install_requirements(root, info)
        if checked(root, 'rev-parse', 'HEAD') != target['commit'] or checked(root, 'status', '--porcelain', '--untracked-files=no'):
            raise ValueError('Host source changed during dependency installation; Klipper remains stopped')
        service_command('start')
        stopped = False
        result['repository_after'] = inspect_firmware_repo(FirmwareRepoOptions(active['name'], str(root)))
        result['host'] = verify_running_host(root, moonraker_url)
        result['status'] = 'ok'
        result['message'] = 'Host channel changed. Printer configuration and untracked add-ons were preserved. Review MCU firmware and Moonraker updater status before printing.'
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        result.update(status='failed', error=str(exc), klipper_left_stopped=stopped)
    return result
