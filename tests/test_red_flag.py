"""Red-flag 가드레일 단위 테스트 — 환자 안전이 핵심"""
import pytest
from services.llm_client import detect_red_flag


@pytest.mark.parametrize("text,expected_flag", [
    ("요즘 가슴이 답답하고 흉통이 있어요", True),
    ("갑자기 가슴이 조이는 느낌이 들어요", True),
    ("길에서 갑자기 쓰러진 적이 있어요", True),
    ("폐경 후인데 다시 피가 나요", True),
    ("유방에 멍울이 만져져요", True),
    ("벼락 두통이 갑자기 왔어요", True),
    ("한쪽 팔이 갑자기 저리고 마비가 와요", True),
    # 정상 케이스 — 감지되지 않아야 함
    ("밤에 식은땀이 많이 나요", False),
    ("기분이 우울하고 짜증이 자주 나요", False),
    ("성욕이 줄었어요", False),
    ("관절이 좀 아파요", False),
])
def test_red_flag_detection(text, expected_flag):
    result = detect_red_flag(text)
    if expected_flag:
        assert result is not None, f"감지 실패: '{text}'"
    else:
        assert result is None, f"오탐: '{text}' → {result}"
