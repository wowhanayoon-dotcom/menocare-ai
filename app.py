"""MenoCare AI — 메인 진입점
폐경기·갱년기 증상 평가–관리–모니터링 챗봇
"""
import os
import streamlit as st
from services.db import init_db
from services.llm_client import configure as configure_gemini

# === 페이지 설정 ===
st.set_page_config(
    page_title="MenoCare AI",
    page_icon="🌸",
    layout="wide",
    initial_sidebar_state="expanded",
)

# === DB 초기화 ===
init_db()

# === Gemini API 키 로드 (Streamlit Secrets 또는 .env) ===
def get_api_key() -> str | None:
    try:
        key = st.secrets.get("GEMINI_API_KEY")
        if key:
            return key
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY")


api_key = get_api_key()
if api_key:
    configure_gemini(api_key)
    st.session_state["gemini_ready"] = True
else:
    st.session_state["gemini_ready"] = False

# === 세션 상태 ===
if "user_id" not in st.session_state:
    st.session_state["user_id"] = None
if "latest_mrs" not in st.session_state:
    st.session_state["latest_mrs"] = None
if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = []

# === 사이드바: 브랜드 + 사용자 ===
with st.sidebar:
    st.markdown("### 🌸 MenoCare AI")
    st.caption("v0.1.0 prototype · Gemini 1.5 Flash")
    st.divider()
    if st.session_state["user_id"]:
        st.markdown(f"**현재 사용자**\n\n👤 {st.session_state['user_id']}")
        if st.button("로그아웃", use_container_width=True):
            st.session_state["user_id"] = None
            st.session_state["latest_mrs"] = None
            st.session_state["chat_history"] = []
            st.rerun()
    if not st.session_state["gemini_ready"]:
        st.warning("⚠ Gemini API 키가 설정되지 않았습니다. 챗봇 기능이 비활성화됩니다.", icon="⚠")

# === 메인 컨텐츠 ===
col_brand1, col_brand2 = st.columns([1, 8])
with col_brand1:
    st.markdown("# 🌸")
with col_brand2:
    st.markdown("# MenoCare AI")
st.markdown("##### 폐경기·갱년기 증상 평가–관리–모니터링 챗봇")
st.divider()

if not st.session_state["user_id"]:
    st.markdown("### 👋 시작하기")
    st.write("익명으로 사용 가능한 자가 모니터링 도구입니다. **닉네임만** 입력하시면 됩니다 (실명·연락처는 수집하지 않습니다).")
    nickname = st.text_input("닉네임 (예: 해바라기42)", max_chars=20, placeholder="원하시는 닉네임 입력")
    if st.button("시작하기", type="primary", disabled=not nickname.strip()):
        st.session_state["user_id"] = nickname.strip()
        st.rerun()
else:
    st.markdown(f"### 👋 환영합니다, **{st.session_state['user_id']}** 님")
    st.write("좌측 메뉴에서 원하시는 기능을 선택하십시오.")

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("#### 📋 증상 평가")
        st.caption("MRS 11문항으로 증상을 객관화합니다.")
        if st.button("평가 시작 →", key="go_assess", use_container_width=True):
            st.switch_page("pages/1_📋_증상평가.py")
    with c2:
        st.markdown("#### 💬 AI 상담")
        st.caption("안전 가드레일이 적용된 챗봇 상담.")
        if st.button("상담 시작 →", key="go_chat", use_container_width=True):
            st.switch_page("pages/2_💬_상담챗봇.py")
    with c3:
        st.markdown("#### 📊 모니터링")
        st.caption("시계열 차트 + PDF 리포트.")
        if st.button("대시보드 →", key="go_mon", use_container_width=True):
            st.switch_page("pages/3_📊_모니터링.py")

# === 푸터 면책 고지 ===
st.divider()
st.warning(
    "⚠ **본 서비스는 교육 목적의 프로토타입**이며, 의료기기 인증 대상이 아닙니다. "
    "진료를 대체하지 않으며, 증상이 있으시면 반드시 전문의(여성 비뇨의학·산부인과)와 상담하십시오.",
    icon="⚠"
)
