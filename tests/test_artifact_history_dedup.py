from mcu_update_manager.status import deduplicate_artifact_history


def entry(ref, sha='a' * 64, profile_digest='p'):
    return {'ref': ref, 'sha256': sha, 'label': 'v1', 'created_at': '2026-12-12T10:00:00Z',
            'profile': {'id': 'ebb', 'digest': profile_digest}, 'exists': True, 'status': 'ok'}


def test_current_and_archive_manifests_for_one_binary_only_show_one_image():
    rows = deduplicate_artifact_history([entry('current'), entry('history:' + 'a' * 64)])
    assert len(rows) == 1
    assert rows[0]['ref'].startswith('history:')


def test_same_version_different_binary_or_profile_is_not_deduplicated():
    rows = deduplicate_artifact_history([entry('current'), entry('history:a', 'b' * 64), entry('history:b', profile_digest='different')])
    assert len(rows) == 3


def test_unavailable_archive_does_not_replace_valid_current_image():
    rows = deduplicate_artifact_history([entry('current'), {**entry('history:a'), 'exists': False, 'status': 'missing'}])
    assert len(rows) == 1
    assert rows[0]['ref'] == 'current'
