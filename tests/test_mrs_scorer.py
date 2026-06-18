"""MRS Scorer 단위 테스트"""
import pytest
from services.mrs_scorer import score, load_mrs_config


@pytest.fixture
def config():
    return load_mrs_config()


def test_all_zero(config):
    r = score({i: 0 for i in range(1, 12)}, config)
    assert r.total == 0
    assert r.severity == "none"


def test_all_max(config):
    r = score({i: 4 for i in range(1, 12)}, config)
    assert r.total == 44
    assert r.somato == 16  # Q1,2,3,11
    assert r.psy == 16     # Q4,5,6,7
    assert r.uro == 12     # Q8,9,10
    assert r.severity == "severe"


def test_severe_cutoff_17(config):
    # 신체 영역 위주로 17점 구성
    responses = {1: 4, 2: 4, 3: 4, 11: 4, 4: 1, **{i: 0 for i in [5, 6, 7, 8, 9, 10]}}
    r = score(responses, config)
    assert r.total == 17
    assert r.severity == "severe"
    assert r.somato == 16


def test_moderate_range(config):
    responses = {1: 3, 2: 2, 3: 2, **{i: 0 for i in range(4, 12)}}
    r = score(responses, config)
    assert r.total == 7
    assert r.severity == "mild"  # 5-8 mild


def test_domain_isolation(config):
    """특정 도메인만 채점 검증"""
    # 정서 영역만
    responses = {i: 0 for i in range(1, 12)}
    responses[4] = 3
    responses[5] = 2
    r = score(responses, config)
    assert r.somato == 0
    assert r.psy == 5
    assert r.uro == 0


def test_invalid_score_raises(config):
    with pytest.raises(ValueError):
        score({1: 5}, config)  # 5는 범위 밖
