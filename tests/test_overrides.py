import math

import pytest

from flynaf import config, overrides


@pytest.mark.parametrize('assignment, expected', [
    ('SEARCH_DYNAMICS.starvation_sec=inf', ('SEARCH_DYNAMICS', 'starvation_sec', math.inf)),
    ('SEARCH_DYNAMICS.memory_gain=1.5', ('SEARCH_DYNAMICS', 'memory_gain', 1.5)),
    ('FORAGING_PARAMS.light_quiet_frames=6', ('FORAGING_PARAMS', 'light_quiet_frames', 6)),
    ('BRAIN_VIEW.enabled=false', ('BRAIN_VIEW', 'enabled', False)),
])
def test_a_setting_is_read_with_the_type_of_the_field_it_replaces(assignment, expected):
    assert overrides.parsed(assignment) == expected


@pytest.mark.parametrize('assignment', [
    'SEARCH_DYNAMICS.starvation_sec',
    'starvation_sec=30',
    'NOT_A_SECTION.starvation_sec=30',
    'SEARCH_DYNAMICS.not_a_field=30',
    'FORAGING_PARAMS.light_quiet_frames=1.5',
    'BRAIN_VIEW.enabled=maybe',
    'TABLET_VISION.cameras=1',
])
def test_a_setting_that_cannot_be_applied_is_refused(assignment):
    with pytest.raises(ValueError):
        overrides.parsed(assignment)


def test_applying_a_setting_replaces_it_in_config_and_reports_it(monkeypatch):
    monkeypatch.setattr(config, 'SEARCH_DYNAMICS', config.SEARCH_DYNAMICS)
    before = config.SEARCH_DYNAMICS

    changed = overrides.apply(['SEARCH_DYNAMICS.starvation_sec=inf'])

    assert changed == {'SEARCH_DYNAMICS.starvation_sec': math.inf}
    assert math.isinf(config.SEARCH_DYNAMICS.starvation_sec)
    assert config.SEARCH_DYNAMICS.memory_gain == before.memory_gain
