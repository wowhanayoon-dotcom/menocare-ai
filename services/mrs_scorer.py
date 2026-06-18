"""MRS 점수 산출 로직
근거: Heinemann K, et al. Health Qual Life Outcomes. 2004;2:45. PMID: 15345062
"""
from __future__ import annotations
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict

DATA_PATH = Path(__file__).parent.parent / "data" / "mrs_questions_ko.json"


def load_mrs_config() -> dict:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@dataclass
class MRSResult:
    total: int
    somato: int
    psy: int
    uro: int
    severity: str
    severity_ko: str
    severity_color: str
    raw_responses: dict[int, int]

    def to_dict(self) -> dict:
        d = asdict(self)
        d["raw_responses"] = self.raw_responses
        return d


def score(responses: Dict[int, int], config: dict | None = None) -> MRSResult:
    """MRS 응답 → 점수 산출

    Args:
        responses: {문항번호(1-11): 점수(0-4)} 매핑
        config: 미리 로드한 MRS 설정 (없으면 자동 로드)

    Returns:
        MRSResult 객체 (총점, 도메인별 점수, 중증도)
    """
    if config is None:
        config = load_mrs_config()

    # 입력 검증
    for qid, val in responses.items():
        if not 0 <= val <= 4:
            raise ValueError(f"문항 {qid}의 점수 {val}이 0-4 범위를 벗어남")

    domains = config["domains"]
    somato_total = sum(responses.get(i, 0) for i in domains["somato"]["items"])
    psy_total = sum(responses.get(i, 0) for i in domains["psy"]["items"])
    uro_total = sum(responses.get(i, 0) for i in domains["uro"]["items"])
    total = somato_total + psy_total + uro_total

    # 중증도 판정 (총점 기준)
    severity_info = next(
        c for c in config["severity_cutoffs"] if c["min"] <= total <= c["max"]
    )

    return MRSResult(
        total=total,
        somato=somato_total,
        psy=psy_total,
        uro=uro_total,
        severity=severity_info["label"],
        severity_ko=severity_info["label_ko"],
        severity_color=severity_info["color"],
        raw_responses=responses,
    )
