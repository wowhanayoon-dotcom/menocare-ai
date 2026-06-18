"""데모용 시드 데이터 생성 — 모니터링 차트에 의미 있는 추이가 보이도록"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from services.db import init_db, get_conn
from services.mrs_scorer import score, load_mrs_config
import json

init_db()
config = load_mrs_config()

# 페르소나: 12주 동안 점진적으로 호전되는 가상의 사용자
NICKNAME = "해바라기42"
WEEKS = [
    # (주차, 응답 패턴 — 점진적 호전)
    (0,  {1: 4, 2: 2, 3: 4, 4: 2, 5: 2, 6: 2, 7: 2, 8: 1, 9: 1, 10: 1, 11: 3}),  # 24
    (3,  {1: 4, 2: 2, 3: 4, 4: 3, 5: 2, 6: 2, 7: 2, 8: 1, 9: 1, 10: 0, 11: 3}),  # 24
    (6,  {1: 3, 2: 2, 3: 3, 4: 2, 5: 2, 6: 2, 7: 1, 8: 1, 9: 1, 10: 0, 11: 2}),  # 19
    (9,  {1: 3, 2: 1, 3: 3, 4: 1, 5: 2, 6: 2, 7: 1, 8: 1, 9: 1, 10: 0, 11: 2}),  # 17
    (12, {1: 2, 2: 1, 3: 3, 4: 1, 5: 2, 6: 1, 7: 1, 8: 1, 9: 1, 10: 0, 11: 2}),  # 15
]

now = datetime.now()

# 기존 시드 삭제 후 재생성
with get_conn() as conn:
    conn.execute("DELETE FROM assessments WHERE user_id = ?", (NICKNAME,))

for week_ago_n, responses in WEEKS:
    weeks_ago = max(WEEKS, key=lambda w: w[0])[0] - week_ago_n
    ts = now - timedelta(weeks=weeks_ago)
    result = score(responses, config)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO assessments (user_id, ts, total, somato, psy, uro, severity, raw_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (NICKNAME, ts.isoformat(timespec="seconds"),
             result.total, result.somato, result.psy, result.uro,
             result.severity, json.dumps(result.raw_responses))
        )
    print(f"  ✓ {ts.strftime('%Y-%m-%d')} · 총점 {result.total} ({result.severity})")

print(f"\n✅ 시드 완료: 사용자 '{NICKNAME}', 5건의 평가 이력 (12주)")
