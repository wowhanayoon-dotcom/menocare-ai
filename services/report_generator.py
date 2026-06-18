"""환자 자가 평가 PDF 리포트 (임상의 공유용)"""
from __future__ import annotations
import io
from datetime import datetime
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)


def _register_korean_font() -> str:
    """시스템 한글 폰트 등록 (없으면 Helvetica fallback)"""
    candidates = [
        ("/usr/share/fonts/truetype/nanum/NanumGothic.ttf", "NanumGothic"),
        ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "NotoSansCJK"),
        ("/Library/Fonts/AppleSDGothicNeo.ttc", "AppleGothic"),
        ("C:/Windows/Fonts/malgun.ttf", "MalgunGothic"),
    ]
    for path, name in candidates:
        if Path(path).exists():
            try:
                pdfmetrics.registerFont(TTFont(name, path))
                return name
            except Exception:
                continue
    return "Helvetica"


def generate_report(user_id: str, history: list[dict], latest: dict) -> bytes:
    """PDF 리포트 생성 → bytes 반환

    Args:
        user_id: 사용자 닉네임
        history: 평가 이력 (시간 오름차순)
        latest: 최근 평가 dict

    Returns:
        PDF 파일 바이트 (Streamlit download_button에 직접 전달 가능)
    """
    font_name = _register_korean_font()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm,
        leftMargin=2 * cm, rightMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle(
        "H1", parent=styles["Heading1"], fontName=font_name, fontSize=18,
        textColor=colors.HexColor("#ff4b4b"), spaceAfter=12,
    )
    h2 = ParagraphStyle(
        "H2", parent=styles["Heading2"], fontName=font_name, fontSize=12,
        textColor=colors.HexColor("#262730"), spaceAfter=8, spaceBefore=12,
    )
    body = ParagraphStyle(
        "Body", parent=styles["Normal"], fontName=font_name, fontSize=10,
        leading=15,
    )
    small = ParagraphStyle(
        "Small", parent=styles["Normal"], fontName=font_name, fontSize=8.5,
        textColor=colors.HexColor("#666666"), leading=12,
    )

    story = []

    # 헤더
    story.append(Paragraph("MenoCare AI · 자가 평가 리포트", h1))
    story.append(Paragraph(
        f"사용자: <b>{user_id}</b> &nbsp;&nbsp;|&nbsp;&nbsp; "
        f"생성일: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        body
    ))
    story.append(Spacer(1, 0.4 * cm))

    # 최근 평가 요약
    story.append(Paragraph("1. 최근 평가 요약", h2))
    severity_color = {
        "none": "#28a745", "mild": "#ffc107",
        "moderate": "#fd7e14", "severe": "#dc3545",
    }.get(latest.get("severity", ""), "#666")

    summary_data = [
        ["항목", "점수", "비고"],
        ["총점 (MRS Total)", f"{latest.get('total', 0)} / 44",
         f"<font color='{severity_color}'><b>{latest.get('severity', '').upper()}</b></font>"],
        ["신체 영역 (Somato-vegetative)", f"{latest.get('somato', 0)} / 16", "안면홍조, 수면, 심계항진, 관절통"],
        ["정서 영역 (Psychological)", f"{latest.get('psy', 0)} / 16", "우울, 초조, 불안, 소진"],
        ["비뇨생식기 영역 (Urogenital)", f"{latest.get('uro', 0)} / 12", "성기능, 방광, 질 건조"],
    ]
    # Paragraph 변환 (HTML 태그 지원)
    summary_data_p = [[Paragraph(c, body) if i > 0 else Paragraph(f"<b>{c}</b>", body)
                       for c in row] for i, row in enumerate(summary_data)]

    t = Table(summary_data_p, colWidths=[6 * cm, 3.5 * cm, 7 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f0f2f6")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTNAME", (0, 0), (-1, -1), font_name),
    ]))
    story.append(t)

    # 평가 이력
    story.append(Paragraph("2. 평가 이력", h2))
    if len(history) <= 1:
        story.append(Paragraph(
            "평가 이력이 1건뿐입니다. 4주 후 재평가하여 변동을 확인하는 것이 권장됩니다.", body))
    else:
        hist_data = [["일시", "총점", "신체", "정서", "비뇨", "중증도"]]
        for h in history[-10:]:  # 최근 10건
            hist_data.append([
                h["ts"][:16].replace("T", " "),
                str(h["total"]), str(h["somato"]),
                str(h["psy"]), str(h["uro"]),
                h["severity"].upper(),
            ])
        ht = Table(hist_data, colWidths=[3.8 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm, 1.8 * cm, 2.5 * cm])
        ht.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f0f2f6")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ]))
        story.append(ht)

    # 임상적 해석 가이드
    story.append(Paragraph("3. MRS 점수 해석 기준", h2))
    interp = [
        ("0–4점", "증상 없음 (none) — 일반적 관리"),
        ("5–8점", "경미 (mild) — 생활습관 관리 권장"),
        ("9–16점", "중등도 (moderate) — 전문의 평가 권장"),
        ("17점 이상", "심함 (severe) — 적극적 평가·관리 권장"),
    ]
    interp_data = [[Paragraph(f"<b>{a}</b>", body), Paragraph(b, body)] for a, b in interp]
    ti = Table(interp_data, colWidths=[3 * cm, 13.5 * cm])
    ti.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTNAME", (0, 0), (-1, -1), font_name),
    ]))
    story.append(ti)

    # 면책 고지
    story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph(
        "<i>본 리포트는 사용자의 자가 평가 응답에 기반한 자동 생성 문서이며, "
        "의학적 진단이나 치료 권고를 대체하지 않습니다. "
        "증상의 임상적 해석과 관리 방침은 전문의(여성 비뇨의학·산부인과)와 상담하여 결정하십시오.</i>",
        small
    ))
    story.append(Paragraph(
        "참고: Heinemann K, et al. Health Qual Life Outcomes. 2004;2:45. PMID: 15345062 · "
        "Chuni N, Sreeramareddy CT. BMC Womens Health. 2011;11:30. PMID: 21672198",
        small
    ))

    doc.build(story)
    return buf.getvalue()
