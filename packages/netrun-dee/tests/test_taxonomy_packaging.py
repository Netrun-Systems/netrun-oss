"""Tests that the DEE taxonomy ships inside the package and loads real values."""

import os
import subprocess
import sys
import zipfile

import pytest

# Ensure src is on path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from netrun.dee.taxonomy import DEE_PROFILES_LIST, get_dee_profile

PACKAGE_ROOT = os.path.join(os.path.dirname(__file__), '..')
TAXONOMY_ARCNAME = 'netrun/dee/dee-comprehensive-taxonomy.json'


def test_all_39_profiles_loaded():
    assert len(DEE_PROFILES_LIST) == 39


def test_every_profile_has_nonzero_vad():
    zeroed = [
        p.id for p in DEE_PROFILES_LIST
        if p.valence == 0.0 and p.arousal == 0.0 and p.dominance == 0.0
    ]
    assert not zeroed, f"Profiles with all-zero VAD: {zeroed}"


def test_every_profile_has_variants():
    empty = [p.id for p in DEE_PROFILES_LIST if not p.variants]
    assert not empty, f"Profiles with no variants: {empty}"


def test_joy_values_from_taxonomy():
    joy = get_dee_profile('DEE-01')
    assert joy.name == 'Joy/Happiness'
    assert joy.valence > 0


def test_built_wheel_contains_taxonomy(tmp_path):
    pytest.importorskip('build')
    subprocess.run(
        [sys.executable, '-m', 'build', '--wheel', '--outdir', str(tmp_path), PACKAGE_ROOT],
        check=True,
        capture_output=True,
    )
    wheels = list(tmp_path.glob('netrun_dee-*.whl'))
    assert len(wheels) == 1, wheels
    with zipfile.ZipFile(wheels[0]) as zf:
        assert TAXONOMY_ARCNAME in zf.namelist()
