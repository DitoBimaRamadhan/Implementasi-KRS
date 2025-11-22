import os
import sys
import tempfile
import shutil
import pytest

# Ensure project root is on sys.path so tests can import krs_service
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from krs_service import KRSService

# For property-based test
from hypothesis import given, strategies as st, settings


def setup_service(tmp_path):
    db_file = tmp_path / "krs_test.db"
    return KRSService(str(db_file))


def test_add_course_without_prereq_should_error(tmp_path):
    svc = setup_service(tmp_path)
    svc.add_matakuliah('MK10', 'Lanjut', 3)
    svc.add_prerequisite('MK10', 'MK01')
    # student has not graded MK01
    ok, msg = svc.add_course('nim1', 'MK10')
    assert not ok
    assert msg == 'prereq_not_met'
    svc.close()


def test_schedule_conflict(tmp_path):
    svc = setup_service(tmp_path)
    svc.add_matakuliah('MKA', 'Mat A', 3, 'Mon', '09:00', '10:30')
    svc.add_matakuliah('MKB', 'Mat B', 3, 'Mon', '10:00', '11:30')
    ok, msg = svc.add_course('nim2', 'MKA')
    assert ok
    ok, msg = svc.add_course('nim2', 'MKB')
    assert not ok
    assert msg == 'schedule_conflict'
    svc.close()


def test_remove_course(tmp_path):
    svc = setup_service(tmp_path)
    svc.add_matakuliah('MKX', 'X', 2)
    ok, msg = svc.add_course('nim3', 'MKX')
    assert ok
    ok2, _ = svc.remove_course('nim3', 'MKX')
    assert ok2
    svc.close()


@settings(deadline=None)
@given(st.lists(st.integers(min_value=1, max_value=6), min_size=1, max_size=12))
def test_total_sks_property(credits_list):
    # Create many courses with generated credits and try to add them
    with tempfile.TemporaryDirectory() as d:
        db_file = os.path.join(d, "krs_test.db")
        svc = KRSService(db_file)
        nim = 'nim_prop'
        codes = []
        for i, c in enumerate(credits_list):
            code = f'P{i}'
            codes.append(code)
            svc.add_matakuliah(code, f'Course{i}', c)
            ok, msg = svc.add_course(nim, code)
            # If adding made total exceed 24, service should return exceed_sks
            enrolled = svc.get_enrolled_course_codes(nim)
            total = sum([svc._get_course(c)['credits'] for c in enrolled])
            assert total <= 24 or (not ok and msg == 'exceed_sks')
        svc.close()
