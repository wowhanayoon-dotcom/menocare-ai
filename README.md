# 🌸 MenoCare AI

**폐경기·갱년기 증상 평가–관리–모니터링 챗봇**

표준화된 임상 평가 도구(MRS, Menopause Rating Scale)와 Google Gemini LLM을 결합하여, 익명·안전한 자가 모니터링 인터페이스를 제공하는 교육용 디지털 헬스 프로토타입.

## ✨ 핵심 기능

| 단계 | 기능 | 기술 |
|---|---|---|
| 📋 **평가** | MRS 11문항 자동 채점, 3개 도메인(somato/psy/uro), 중증도 분류 | Python · JSON 기반 척도 |
| 💬 **관리** | LLM 챗봇 상담, 평가 결과 컨텍스트 자동 주입, Red-flag 가드레일 | Google Gemini 1.5 Flash |
| 📊 **모니터링** | 시계열 차트, 4주 변동률, 한글 PDF 리포트 | Plotly · ReportLab |

## 🛡 안전 가드레일

- **Red-flag 키워드 사전 필터** — "흉통·실신·비정상 출혈·유방 멍울·극심한 두통·호흡곤란·신경학적 이상" 감지 시 LLM 호출 우회, 응급실 안내 우선
- **시스템 프롬프트 가드** — 진단 단정 금지, HRT 직접 처방 권고 금지, 면책 고지 자동 부착
- **PII 미수집** — 닉네임만 입력받음, 실명·연락처·주민등록번호 필드 없음

## 🚀 빠른 시작

### 로컬 실행

```bash
# 1. 가상환경 + 의존성
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Gemini API 키 설정 (https://aistudio.google.com/app/apikey 에서 무료 발급)
cp .env.example .env
# .env 파일을 열어 GEMINI_API_KEY=... 채우기

# 3. 실행
streamlit run app.py
```

브라우저가 자동으로 `http://localhost:8501`로 열린다.

### 시연용 시드 데이터 (선택)

```bash
python scripts/seed.py
```

→ "해바라기42" 사용자에 12주간의 호전 추이 데이터가 생성되어, 모니터링 차트가 의미 있게 보인다.

## ☁️ Streamlit Cloud 배포

1. 이 리포지토리를 GitHub에 push
2. [share.streamlit.io](https://share.streamlit.io) 접속 → "New app"
3. 리포지토리 선택 후 **Main file path: `app.py`**
4. **Advanced settings → Secrets**에 아래 입력:
   ```toml
   GEMINI_API_KEY = "your-actual-gemini-api-key"
   ```
5. Deploy 클릭 → 약 3분 후 공개 URL 생성

> 자세한 단계별 가이드는 별도 PDF 문서 참조.

## 🧪 테스트

```bash
pip install pytest
pytest tests/
```

- `test_mrs_scorer.py` — MRS 점수 산출 정확성 (6 케이스)
- `test_red_flag.py` — Red-flag 키워드 감지 정확성 (11 케이스)

## 📂 프로젝트 구조

```
menocare-ai/
├── app.py                    # Streamlit 진입점
├── pages/
│   ├── 1_📋_증상평가.py
│   ├── 2_💬_상담챗봇.py
│   └── 3_📊_모니터링.py
├── services/
│   ├── mrs_scorer.py         # MRS 채점 로직
│   ├── llm_client.py         # Gemini + 가드레일
│   ├── db.py                 # SQLite CRUD
│   └── report_generator.py   # 한글 PDF 리포트
├── data/
│   ├── mrs_questions_ko.json # MRS 11문항
│   └── menocare.db           # SQLite (자동 생성, gitignore)
├── tests/                    # pytest 단위 테스트
├── scripts/seed.py           # 시연용 시드
├── .streamlit/
│   ├── config.toml           # 테마
│   └── secrets.toml.example  # Secrets 템플릿
├── requirements.txt
├── .env.example
└── .gitignore
```

## 📚 임상적 근거

- Heinemann K, et al. The MRS scale: a methodological review. *Health Qual Life Outcomes*. 2004;2:45. **PMID: 15345062**
- Heinemann LAJ, et al. International versions of the MRS. *Health Qual Life Outcomes*. 2003;1:28. **PMID: 12914663**
- Chuni N, Sreeramareddy CT. Cut-off score for MRS as a screening tool. *BMC Womens Health*. 2011;11:30. **PMID: 21672198**
- Greene JG. Constructing a standard climacteric scale. *Maturitas*. 2008;61(1-2):78-84. **PMID: 19434880**
- AlSaad R, et al. Multimodal LLMs for women's reproductive mental health. *Arch Womens Ment Health*. 2025.

## ⚠ 면책

본 서비스는 **교육 목적 프로토타입**으로, 의료기기 인증 대상이 아니며 진료를 대체하지 않는다. 증상이 있으시면 반드시 전문의(여성 비뇨의학·산부인과)와 상담하십시오.

## 📝 라이선스

MIT License · © 2026 윤하나 (학번 20254073, AI 정책전략대학원)
