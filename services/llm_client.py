"""Google Gemini 기반 안전 가드레일 챗봇

핵심 안전 정책:
1. 진단 단정 금지
2. HRT(호르몬 치료) 직접 처방 권고 금지
3. Red-flag 키워드 감지 시 LLM 호출 우회 → 응급실 안내 우선
4. 모든 응답 말미에 면책 고지 자동 부착
"""
from __future__ import annotations
import os
import re
from typing import Iterator
from google import genai
from google.genai import types


# === 가드레일 상수 ===
SYSTEM_INSTRUCTION = """당신은 여성 갱년기·폐경기 건강 정보를 제공하는 교육용 AI 어시스턴트입니다.

[필수 준수 사항]
1. 진단을 단정하지 마십시오. "~일 가능성이 있다", "전문의 평가가 필요하다"로 표현하십시오.
2. 호르몬 치료(HRT) 등 약물의 직접 처방·복용 권고를 절대 하지 마십시오. 약물 결정은 반드시 전문의와 상의해야 함을 안내하십시오.
3. 비약물적 접근(생활습관, 환경, 인지행동요법 등)부터 우선 제시하십시오.
4. 가능한 한 근거(예: NAMS 가이드라인, MRS, Greene Scale 등)를 인용하십시오.
5. 답변은 한국어로 작성하며, 따뜻하지만 전문적인 어조를 유지하십시오.
6. 사용자의 MRS 평가 결과가 제공되면 이를 참고하여 개인화된 안내를 제공하십시오.
7. 답변은 간결하게 작성하되, 필요한 경우 1) 2) 3) 형태로 구조화하십시오.

[금지 사항]
- 특정 약물 이름, 용량, 복용법을 구체적으로 권하지 않습니다.
- "확실히", "반드시 ~이다", "절대 ~아니다" 같은 단정적 표현을 사용하지 않습니다.
- 응급 증상(흉통, 비정상 출혈 등)에 대해 안심시키는 답변을 하지 않습니다.
"""

DISCLAIMER = "\n\n---\n*※ 본 정보는 교육 목적이며 진료를 대체하지 않습니다. 증상이 지속되거나 악화되면 전문의(여성 비뇨의학·산부인과)와 상담하십시오.*"

# Red-flag 키워드 — 정규식 패턴
RED_FLAG_PATTERNS = [
    (r"흉통|가슴.{0,3}(통증|아프|답답)|가슴이\s*조이", "흉통·심장 증상"),
    (r"실신|기절|쓰러", "실신·의식 소실"),
    (r"피가\s*(나|쏟)|비정상.{0,3}출혈|폐경.{0,3}출혈|많은\s*출혈", "비정상 출혈"),
    (r"유방.{0,3}(멍울|혹|덩어리|만져진)", "유방 멍울"),
    (r"극심한\s*두통|벼락\s*두통|평생.{0,3}가장.{0,3}두통", "극심한 두통"),
    (r"호흡곤란|숨이\s*안|숨쉬기.{0,3}힘", "호흡곤란"),
    (r"한쪽.{0,10}(마비|저림|힘이.{0,5}없)|말이.{0,5}어눌|갑자기.{0,5}(저리|마비)|팔이.{0,5}(저리|마비)|다리.{0,5}(저리|마비)", "신경학적 이상"),
]

EMERGENCY_RESPONSE_TEMPLATE = """⚠ **안전 가드레일 발동 — 즉시 의료기관 방문 권고**

말씀하신 **{flag_desc}** 증상은 갱년기 관련 증상일 수도 있지만, **심혈관계·응급 상황의 신호**일 가능성도 있습니다.

**다음 중 하나라도 해당된다면 즉시 응급실(국번 없이 119)로 방문하십시오:**

1. 30분 이상 지속되는 통증 또는 증상
2. 왼쪽 팔·턱·등으로 방사되는 통증
3. 식은땀, 호흡곤란, 어지러움, 의식 저하 동반
4. 갑자기 시작된 극심한 증상

저는 AI이므로 응급 상황을 직접 판단할 수 없습니다. **안전이 최우선이며, 응급실 진료 후 갱년기 증상 관련 일반 상담은 다시 이어갈 수 있습니다.**

---
*※ 본 안내는 안전을 위한 자동 응답입니다. 망설이지 마시고 의료기관에 연락하십시오.*
"""


def detect_red_flag(text: str) -> str | None:
    """red-flag 키워드 감지. 감지 시 키워드 설명 반환, 없으면 None"""
    for pattern, desc in RED_FLAG_PATTERNS:
        if re.search(pattern, text):
            return desc
    return None


_client: genai.Client | None = None


def configure(api_key: str):
    """Gemini API 키 설정 — 클라이언트 인스턴스 생성"""
    global _client
    _client = genai.Client(api_key=api_key)


def _get_client() -> genai.Client:
    if _client is None:
        raise RuntimeError("Gemini 클라이언트가 초기화되지 않았습니다. configure(api_key)를 먼저 호출하십시오.")
    return _client


def build_context_from_mrs(mrs_result: dict | None) -> str:
    """MRS 평가 결과를 시스템 컨텍스트 문자열로 변환"""
    if not mrs_result:
        return ""
    return (
        f"\n[사용자의 최근 MRS 평가 결과]\n"
        f"- 총점: {mrs_result.get('total')}점 / 44점\n"
        f"- 중증도: {mrs_result.get('severity', '').upper()}\n"
        f"- 신체(somato) 영역: {mrs_result.get('somato')}점 / 16점\n"
        f"- 정서(psychological) 영역: {mrs_result.get('psy')}점 / 16점\n"
        f"- 비뇨생식기(urogenital) 영역: {mrs_result.get('uro')}점 / 12점\n"
        f"이 평가 결과를 참고하여 개인화된 안내를 제공하십시오.\n"
    )


def stream_chat(
    user_message: str,
    mrs_result: dict | None = None,
    history: list[dict] | None = None,
    model_name: str = "gemini-1.5-flash",
) -> Iterator[str]:
    """챗봇 응답 스트리밍

    Args:
        user_message: 사용자 입력
        mrs_result: 최근 MRS 평가 결과 (dict)
        history: 이전 대화 이력 [{"role": "user"|"assistant", "content": str}]
        model_name: Gemini 모델 (기본: gemini-1.5-flash, 무료 티어)

    Yields:
        스트리밍 텍스트 청크
    """
    # 1) Red-flag 사전 필터 (LLM 호출 전 차단)
    flag = detect_red_flag(user_message)
    if flag:
        yield EMERGENCY_RESPONSE_TEMPLATE.format(flag_desc=flag)
        return

    # 2) 시스템 instruction + MRS 컨텍스트 구성
    full_instruction = SYSTEM_INSTRUCTION + build_context_from_mrs(mrs_result)

    # 3) 대화 이력을 Gemini contents 형식으로 변환
    contents = []
    if history:
        for h in history:
            role = "user" if h["role"] == "user" else "model"
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=h["content"])]))
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=user_message)]))

    config = types.GenerateContentConfig(
        system_instruction=full_instruction,
        temperature=0.4,
        max_output_tokens=1024,
        top_p=0.95,
        safety_settings=[
            types.SafetySetting(category="HARM_CATEGORY_HARASSMENT", threshold="BLOCK_ONLY_HIGH"),
            types.SafetySetting(category="HARM_CATEGORY_HATE_SPEECH", threshold="BLOCK_ONLY_HIGH"),
            types.SafetySetting(category="HARM_CATEGORY_SEXUALLY_EXPLICIT", threshold="BLOCK_ONLY_HIGH"),
            types.SafetySetting(category="HARM_CATEGORY_DANGEROUS_CONTENT", threshold="BLOCK_ONLY_HIGH"),
        ],
    )

    # 4) 스트리밍
    try:
        client = _get_client()
        for chunk in client.models.generate_content_stream(
            model=model_name,
            contents=contents,
            config=config,
        ):
            if chunk.text:
                yield chunk.text
        # 5) 면책 고지 자동 부착
        yield DISCLAIMER
    except Exception as e:
        yield f"⚠ 응답 생성 중 오류가 발생하였습니다: {str(e)[:200]}\n\n잠시 후 다시 시도해 주십시오."
