# -*- coding: utf-8 -*-
"""Performance Flow 2주차 단독 주간 보고서 및 1~2주차 누적 보고서 DOCX 생성 스크립트 (12/04 일일보고 최신 반영)."""

from pathlib import Path
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT


FONT_NAME = "맑은 고딕"
HEADER_DARK_BG = "595959"
SUBHEADER_GRAY_BG = "E6E6E6"
BORDER_COLOR = "404040"
SHARED_DRIVE_URL = "https://drive.google.com/drive/folders/1l8uqcGHx3Qo1g04sJ8T3bA6bqXLfRicF"


def set_cell_shading(cell, fill_hex: str) -> None:
    """셀 배경색을 설정한다."""
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=100, bottom=100, left=140, right=140) -> None:
    """셀 내부 여백(dxa)을 설정한다."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, color: str = BORDER_COLOR, sz: str = "6") -> None:
    """표 전체 테두리를 설정한다."""
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def style_run(run, size_pt: float = 9.5, bold: bool = False, color: RGBColor = RGBColor(0x1F, 0x1F, 0x1F)) -> None:
    """한글/영문 폰트 및 스타일을 일관되게 적용한다."""
    run.font.name = FONT_NAME
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_NAME)
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.font.color.rgb = color


def add_hyperlink(paragraph, url: str, text: str, size_pt: float = 9.0) -> None:
    """문단에 클릭 가능한 외부 하이퍼링크를 추가한다."""
    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")

    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), FONT_NAME)
    rFonts.set(qn("w:hAnsi"), FONT_NAME)
    rFonts.set(qn("w:eastAsia"), FONT_NAME)
    rPr.append(rFonts)

    c = OxmlElement("w:color")
    c.set(qn("w:val"), "1155CC")
    rPr.append(c)

    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)

    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(size_pt * 2)))
    rPr.append(sz)
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(int(size_pt * 2)))
    rPr.append(szCs)

    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_cell_lines(cell, lines: list[tuple[str, bool]], size_pt: float = 9.0, color: RGBColor = RGBColor(0x1F, 0x1F, 0x1F)) -> None:
    """셀 내부에 여러 줄의 서식 있는 문단을 추가한다 (URL 포함 시 클릭 가능한 링크로 변환)."""
    cell.text = ""
    for idx, (text, is_bold) in enumerate(lines):
        p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
        p.paragraph_format.space_before = Pt(1.5)
        p.paragraph_format.space_after = Pt(2.5)
        p.paragraph_format.line_spacing = 1.26
        if SHARED_DRIVE_URL in text:
            prefix, suffix = text.split(SHARED_DRIVE_URL, 1)
            if prefix:
                r_pre = p.add_run(prefix)
                style_run(r_pre, size_pt=size_pt, bold=is_bold, color=color)
            add_hyperlink(p, SHARED_DRIVE_URL, SHARED_DRIVE_URL, size_pt=size_pt)
            if suffix:
                r_suf = p.add_run(suffix)
                style_run(r_suf, size_pt=size_pt, bold=is_bold, color=color)
        else:
            r = p.add_run(text)
            style_run(r, size_pt=size_pt, bold=is_bold, color=color)


def add_banner_row(table, title: str, col_widths: list[Cm]) -> None:
    """어두운 회색 상단 배너 행을 추가한다."""
    row = table.add_row()
    merged = row.cells[0].merge(row.cells[1])
    set_cell_shading(merged, HEADER_DARK_BG)
    set_cell_margins(merged, top=120, bottom=120, left=160, right=160)
    merged.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    add_cell_lines(merged, [(title, True)], size_pt=10.0, color=RGBColor(0xFF, 0xFF, 0xFF))
    row.cells[0].width = col_widths[0]
    row.cells[1].width = col_widths[1]


def add_subbanner_row(table, title: str, col_widths: list[Cm]) -> None:
    """연한 회색 섹션 구분 행을 추가한다."""
    row = table.add_row()
    merged = row.cells[0].merge(row.cells[1])
    set_cell_shading(merged, SUBHEADER_GRAY_BG)
    set_cell_margins(merged, top=90, bottom=90, left=160, right=160)
    merged.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    add_cell_lines(merged, [(title, True)], size_pt=9.5)


def add_kv_row(table, key_lines: list[tuple[str, bool]], val_lines: list[tuple[str, bool]], col_widths: list[Cm], key_bg: str | None = None) -> None:
    """항목(좌측) - 내용(우측) 2열 행을 추가한다."""
    row = table.add_row()
    c0, c1 = row.cells[0], row.cells[1]
    c0.width = col_widths[0]
    c1.width = col_widths[1]
    c0.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    c1.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    set_cell_margins(c0, top=100, bottom=100, left=130, right=130)
    set_cell_margins(c1, top=100, bottom=100, left=150, right=150)
    if key_bg:
        set_cell_shading(c0, key_bg)
    add_cell_lines(c0, key_lines, size_pt=9.0)
    add_cell_lines(c1, val_lines, size_pt=9.0)


def configure_doc_layout(doc: Document) -> None:
    """A4 페이지 여백과 기본 폰트를 설정한다."""
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(1.8)
        section.bottom_margin = Cm(1.8)
        section.left_margin = Cm(1.8)
        section.right_margin = Cm(1.8)

    normal = doc.styles["Normal"]
    normal.font.name = FONT_NAME
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), FONT_NAME)
    normal.font.size = Pt(9.5)


def append_initial_agreement_section(doc: Document, col_widths: list[Cm]) -> None:
    """사전 목표 합의서 섹션을 문서에 추가한다."""
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_after = Pt(6)
    tr = title_p.add_run("사전 목표 합의서 (Initial Agreement)")
    style_run(tr, size_pt=13.5, bold=True)

    note_p = doc.add_paragraph()
    note_p.paragraph_format.space_after = Pt(6)
    nr = note_p.add_run("※ 프로그램 착수 시 구성원, FLM, Unit Leader가 상호 확인하고 수립하는 단계입니다.")
    style_run(nr, size_pt=9.0, color=RGBColor(0x33, 0x33, 0x33))

    t1 = doc.add_table(rows=0, cols=2)
    t1.alignment = WD_TABLE_ALIGNMENT.CENTER
    t1.autofit = False
    set_table_borders(t1)

    add_banner_row(t1, "사전 목표 수립 (기간: 2026. 11. 24 ~ 2027. 02. 21)", col_widths)
    add_kv_row(t1, [("항목", True)], [("내용", True)], col_widths, key_bg=SUBHEADER_GRAY_BG)
    set_cell_shading(t1.rows[-1].cells[1], SUBHEADER_GRAY_BG)

    add_kv_row(
        t1,
        [("현재 역량 Gap", True), ("(개선점)", True)],
        [
            ("• 조직 및 직무 전환에 따른 역할 재정립(Re-boarding) 및 기대수준 정렬", True),
            ("  - 상반기 평가 기준 시점의 소속 조직(하드웨어 총판사업)과 현재 소속 조직(ISV BU) 간 사업 구조 및 수행 직무가 상이함에 따라, ISV BU의 직무 기대수준(솔루션·하이브리드 AI 기반 기술 제안, 프리세일즈 및 사업개발 기술 지원)에 맞춘 역할 정의와 업무 프로세스 안착이 필요함.", False),
            ("• 병렬 기술 지원 과제의 우선순위 조율 및 진행 가시성 제고", True),
            ("  - 다수의 대내외 RFI/RFP 대응 및 영업·BD 기술 지원 업무를 병행하는 과정에서, 리더십과의 사전 우선순위 합의 및 주간 단위 진행 경과 공유 체계를 정립할 필요가 있음.", False),
        ],
        col_widths,
    )

    add_kv_row(
        t1,
        [("정량적 목표 및", True), ("수치화된 개선", True), ("지표", True)],
        [
            ("※ 조직 전환에 따른 신규 직무 안착 단계임을 고려하여, 경직된 수치 대신 핵심 업무 영역별 수행 기준 및 산출물 확인 방식으로 운영함.", False),
            ("", False),
            ("1. 주요 전략 사업 RFI·RFP 제안 대응 및 Tech 아키텍처 수행", True),
            ("  - 목표 내용: 진행 중이거나 신규 추진되는 주요 과제(현대자동차 GPU RFI/RFP, 원익로보틱스, KG ICT BOM 프로젝트, 대구 AIDC 등)에 대한 제안 총괄 지원, 기술검증·사이징·아키텍처 설계 및 산출물 정합성 검토 수행", False),
            ("  - 달성 기준 및 확인 자료: 대내외 추진 일정에 맞춘 단계별 제안·기술 검토 문서 작성 여부 및 공유폴더(Google Drive/워크스페이스) 내 산출물 이력", False),
            ("", False),
            ("2. ISV BU 프리세일즈, 영업지원 및 BD 기술 협업", True),
            ("  - 목표 내용: AI Full Stack / GPUaaS 관련 오퍼링·아키텍처 정리 및 영업·BD 부서와 연계한 고객 기술 미팅, 프리세일즈 기술검증·사이징, 파트너·벤더 기술 협의 지원", False),
            ("  - 달성 기준 및 확인 자료: 주간 단위로 수행한 프리세일즈·영업/BD 기술 지원 자료, 아키텍처 문서 또는 관련 미팅·협업 기록", False),
        ],
        col_widths,
    )

    add_kv_row(
        t1,
        [("정성적/질적", True), ("전진 목표", True), ("업무 태도 및", True), ("품질 개선", True)],
        [
            ("• 선제적 우선순위 협의 및 이슈 공유: 병렬 과제 수행 중 일정이나 범위 조율이 필요한 사항을 Unit Leader와 사전에 공유·협의하여 원활한 협업 체계를 유지함.", False),
            ("• 고객·사업 관점의 산출물 완성도 제고: 단순 기술 사양 정리를 넘어 사업 구도 및 유관 부서(영업·전략·파트너) 의견을 종합 반영한 제안·기술 산출물 품질을 확보함.", False),
            ("", False),
            ("• [월별 실행 방향]", True),
            ("  - 1개월 차: ISV BU 내 당면 RFI/제안 과제 집중 대응 및 주간 업무 공유·점검 체계 안착", False),
            ("  - 2개월 차: 후속 RFP·제안 대응 및 AI Full Stack 기반 프리세일즈·영업/BD 기술 지원 수행", False),
            ("  - 3개월 차: 진행 과제별 주요 산출물·기술 자산 정리 및 ISV BU 내 기술 지원 역할 안정화", False),
        ],
        col_widths,
    )

    add_kv_row(
        t1,
        [("FLM 지원 계획", True)],
        [
            ("• 주 1회 정기 면담을 통한 ISV BU 내 담당 과제의 우선순위 조정 및 업무 범위 가이드 제공", False),
            ("• 주요 RFI/RFP 및 대외 제안 진행 시 유관 부서 협업 조율 및 의사결정 이슈 해소 지원", False),
            ("• 주요 산출물에 대한 방향성 피드백 및 신규 조직 직무 안착 코칭 제공", False),
        ],
        col_widths,
    )

    add_subbanner_row(t1, "피드백 면담", col_widths)
    add_kv_row(t1, [("면담 날짜", True)], [("실제 면담일: 2026. 11. __   /   합의일: 2026. 11. __", False)], col_widths)
    add_kv_row(t1, [("피드백 내용", True)], [("", False), ("", False)], col_widths)
    add_kv_row(
        t1,
        [("구성원", True), ("체크사항", True)],
        [("● 회사가 부여한 목표 및 지원 계획을 확인하고 성과 개선에 성실히 임할 것을 확인하였습니다.", False)],
        col_widths,
    )
    add_kv_row(
        t1,
        [("작성자", True), ("체크사항", True), ("(Unit Leader)", True)],
        [("● 구성원의 목표 달성을 위해 구성원의 지원 계획에 성실히 임할 것을 확인하였습니다.", False)],
        col_widths,
    )


def append_weekly_report_section(
    doc: Document,
    col_widths: list[Cm],
    banner_title: str,
    task_lines: list[tuple[str, bool]],
    deliverable_lines: list[tuple[str, bool]],
    improvement_lines: list[tuple[str, bool]],
    interview_date_placeholder: str,
) -> None:
    """주 단위 보고 및 평가 (Weekly Report) 표를 추가한다."""
    w_title = doc.add_paragraph()
    w_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    w_title.paragraph_format.space_after = Pt(6)
    wr = w_title.add_run("주 단위 보고 및 평가 (Weekly Report)")
    style_run(wr, size_pt=13.5, bold=True)

    w_note = doc.add_paragraph()
    w_note.paragraph_format.space_after = Pt(6)
    wnr = w_note.add_run("※ 주 단위 관리 대상자용 - 매주 면담 전 구성원이 셀프 작성하고, 리더가 피드백을 기록합니다.")
    style_run(wnr, size_pt=9.0, color=RGBColor(0x33, 0x33, 0x33))

    t = doc.add_table(rows=0, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    set_table_borders(t)

    add_banner_row(t, banner_title, col_widths)
    add_subbanner_row(t, "[구성원 Self-작성] 실행 결과 및 자가 평가", col_widths)

    add_kv_row(t, [("이번 주 과제", True), ("및 목표치", True)], task_lines, col_widths)
    add_kv_row(t, [("달성 산출물", True), ("(증빙 필수)", True)], deliverable_lines, col_widths)
    add_kv_row(t, [("질적 개선점", True)], improvement_lines, col_widths)

    add_subbanner_row(t, "[Unit Leader (FLM) 작성] 객관적 평가 및 지원 내역", col_widths)
    add_kv_row(
        t,
        [("주 단위 종합", True), ("결과", True)],
        [
            ("☐ 기대수준을 크게 상회함 - 기존의 기대를 뛰어넘어 조직 전체에 매우 혁신적이고 파급력이 큰 영향(Impact)을 미침", False),
            ("☐ 기대수준을 상회함 - 할당된 목표를 뛰어넘는 우수한 성과를 내고 높은 영향력을 발휘함", False),
            ("☐ 기대수준을 충족함 - 자신에게 부여된 역할과 목표에 맞는 기대 수준을 충실히 달성함", False),
            ("☐ 기대수준을 일부 미달함 - 기대에 미치지 못하는 부분이 일부 있어 추가적인 성장과 개선이 필요함", False),
            ("☐ 기대수준을 크게 미달함 - 전반적으로 기대 수준에 크게 미치지 못하여 긴급한 성능 개선 조치가 필요함", False),
        ],
        col_widths,
    )
    add_kv_row(t, [("달성 여부 및", True), ("피드백", True)], [("", False), ("", False)], col_widths)
    add_kv_row(t, [("지도 및 조치", True), ("내역", True)], [("", False), ("", False)], col_widths)

    add_subbanner_row(t, "피드백 면담", col_widths)
    add_kv_row(t, [("면담 날짜", True)], [(interview_date_placeholder, False)], col_widths)
    add_kv_row(t, [("피드백 내용", True)], [("", False), ("", False)], col_widths)
    add_kv_row(
        t,
        [("구성원", True), ("체크사항", True)],
        [("● 이번 주 실행 결과에 대한 피드백을 숙지하였으며, 이를 바탕으로 향후 목표 달성에 성실히 임할 것을 확인합니다.", False)],
        col_widths,
    )
    add_kv_row(
        t,
        [("작성자", True), ("체크사항", True), ("(Unit Leader)", True)],
        [("● 구성원의 목표 달성을 돕기 위해 필요한 코칭과 지원 계획에 성실히 임할 것을 확인합니다.", False)],
        col_widths,
    )


def get_week1_content():
    """1주차(11/23~11/27) 실제 수행 내역 데이터를 반환한다."""
    tasks = [
        ("1. 주요 전략 사업 RFI·제안 대응 및 기술검증·사이징", True),
        ("• 현대자동차 GPU RFI 1차 답변서 작성·리뷰 및 제출 (11/24 ~ 11/27)", True),
        ("  - Dell RFI 답변서 작성팀(권 상무, 김주관 상무 등) 초안 리뷰 및 설치·이전 등 DC팀 미팅을 통한 2차 전달본 방향 논의 (11/24~11/25)", False),
        ("  - Dell 수정사양 반영 및 MZC 중심 제안 방향 강조 리뷰(11/26) 후 RFI 1차 답변서 제출 완료 (11/27)", False),
        ("• 대구 수성 AIDC 유관기관 미팅 및 사업 아이디어 공유 (11/23)", True),
        ("  - 대구TP 송규호 원장, 대구시 기계로봇과장·팀장 미팅 진행, MZC 대구수성AIDC 연관 사업 아이디어 공유 및 대구IT정책관 미팅·MoU 추진 권고 확보", False),
        ("", False),
        ("2. ISV BU 프리세일즈, 영업지원 및 BD 기술 협업", True),
        ("• Nebius(네비우스) 한국지사장 미팅 및 파트너십 협의 (11/26)", True),
        ("  - GPU Reselling 조속 추진 합의 및 Infrastructure Partner로서 MZC와의 공동사업 진행 논의", False),
        ("• Performance Flow 사전 목표 수립 및 합의 진행", False),
    ]
    deliverables = [
        ("• 현대자동차 GPU RFI 1차 답변서 최종 제출본 및 Dell/DC팀 기술검증·사이징 협의 자료", False),
        ("• 대구 수성 AIDC 사업 아이디어 공유 자료 및 Nebius 파트너십 협의 내역", False),
        (f"• Performance Flow 사전 목표 합의서 작성본 / 산출물 링크: {SHARED_DRIVE_URL}", False),
    ]
    improvements = [
        ("• 벤더(Dell) 수정 사양을 반영하되 단순 하드웨어 전달이 아닌 MZC 중심의 통합 제안 방향이 부각되도록 1차 답변서 정합성을 조율함.", False),
        ("• 차주 현대자동차 RFI 2차 답변서 전 영역 취합·제출 및 대구 AIDC 회의 피드백 반영 후속 자료 전달 예정.", False),
    ]
    return tasks, deliverables, improvements


def get_week2_content():
    """2주차(11/30~12/04) 최신 수행 내역 데이터를 반환한다."""
    tasks = [
        ("1. 주요 전략 사업 RFI·RFP 제안 대응 및 기술검증·사이징", True),
        ("• 현대자동차 GPU RFI 2차 답변서 총괄 취합·리뷰 및 최종 제출 (12/01 ~ 12/04)", True),
        ("  - RFI 2차 답변서 초안 작성·작성팀 배포 및 Dell 작성 자료 취합 (12/01)", False),
        ("  - 스토리지·네트워크·보안·운영·교육 등 전 영역을 취합한 2.0 버전 배포 및 검토 요청 (12/02)", False),
        ("  - 제출 전 2차 답변서 최종 검토 진행(12/03) 및 RFI 2차 최종 답변서 제출 완료 (12/04)", False),
        ("• 원익로보틱스 제안 사전 준비 및 컨설팅 파트너 협의 (12/03)", True),
        ("  - 원익로보틱스 RFI 제출(11/20) 후속 본 제안 대비, PwC와 협력하여 마스터플랜(MP) 수립을 위한 사전 협의 진행", False),
        ("• 대구 수성 AIDC 기관 회의 피드백 반영 자료 작성·전달 (11/30)", True),
        ("  - 전주 대구TP 송규호 원장 및 대구시 기계로봇과장·팀장 회의 피드백을 반영하여 후속 자료 작성 및 전달 완료", False),
        ("", False),
        ("2. ISV BU 프리세일즈, 영업지원 및 글로벌 파트너(BD) 기술 협업", True),
        ("• Rackspace 연계 현대자동차 GPU 사업 및 Ops 협력 논의 (12/04)", True),
        ("  - 현대자동차 GPU 사업 대응과 연계하여 Rackspace와의 대규모 인프라·AIDC 운영(Ops) 협력 방안 논의", False),
        ("• Nebius 연계 GPUaaS / AIDC 사업 협력 논의 (12/04)", True),
        ("  - 전주 한국지사장 미팅 후속으로 Nebius와의 GPUaaS 공동사업 및 리셀링 협력 방안 논의", False),
        ("• AI Full Stack 솔루션 기술검증 — Vantiq 실시간 오케스트레이션 세션 (11/30)", True),
        ("  - Vantiq 실시간 오케스트레이션 툴 Hands-On 세션 참여, AI 접목 기반 실시간 프로세스 자동화 역량 검증 및 적용성 검토", False),
    ]
    deliverables = [
        ("• 현대자동차 GPU RFI 2차 답변서 초안, 전 영역 통합본(v2.0) 및 최종 제출본 (스토리지·네트워크·보안·운영·교육 전체 취합)", False),
        ("• 대구 수성 AIDC 유관기관(대구TP·대구시 기계로봇과) 회의 피드백 반영 작성·전달 자료", False),
        ("• 원익로보틱스 MP 사전협의(PwC 협업), 글로벌 파트너 협의(Rackspace 현대차 GPU·Ops 협력, Nebius GPUaaS 협력) 및 Vantiq Hands-On 기술검증 내역", False),
        (f"• 산출물 링크: {SHARED_DRIVE_URL}", False),
    ]
    improvements = [
        ("• [질적 개선 및 협업 성과]", True),
        ("  - 현대자동차 GPU RFI 2차 답변서 준비 시 외부 벤더(Dell) 자료와 사내 다수 파트(스토리지·네트워크·보안·운영·교육) 산출물을 단계별(초안 배포 → v2.0 통합 배포 → 제출 전 검토)로 체계화하여 제안 일관성을 확보하고, Rackspace와의 Ops 협력 논의까지 연계하여 본사업 대응 기반을 마련함.", False),
        ("  - 집중 마감 과제와 병행하여 대구 AIDC 피드백 후속 자료 전달, 원익로보틱스(PwC 협의), Nebius GPUaaS 협력 등 중기 과제 연속성을 유지함.", False),
        ("• [다음 주 실행 계획]", True),
        ("  - 현대자동차 GPU RFI 제출 이후 고객사 후속 대응 및 Rackspace 등 파트너 연계 운영(Ops)·아키텍처 협력 구체화", False),
        ("  - 원익로보틱스 제안 준비(PwC 협업 기반 MP 구성 구체화) 및 대구 수성 AIDC 후속 협의(대구IT정책관 미팅·MoU 논의 연계) 기술 지원 지속", False),
        ("  - Nebius GPUaaS 사업협력 후속 기술검증 및 AI Full Stack 연계 프리세일즈·BD 기술 지원 수행", False),
        ("• [필요한 지원 사항]", True),
        ("  - 병렬 추진 중인 주요 전략 과제(현대차 후속 및 Rackspace 협력, 원익로보틱스, 대구 AIDC, Nebius GPUaaS 등)의 단계별 집중 우선순위 조율 및 유관 조직 협업 지원 요청", False),
    ]
    return tasks, deliverables, improvements


def get_week3_content():
    """3주차(12/07~12/11) 최신 수행 내역 데이터를 반환한다."""
    tasks = [
        ("1. 주요 전략 사업 RFI·RFP 제안 대응 및 기술검증·사이징", True),
        ("• 원익로보틱스 RFP 대응 파트너 협의 및 제안 준비 (12/09 ~ 12/10)", True),
        ("  - 원익로보틱스·PwC·롯데이노베이트 협의 진행: 본 RFP 대응 시 AIDC 상면보다 생산공장 및 모사공간 설계가 주요 이슈임을 확인하고 건축설계사 참여 추진 (감리·설계사 간 이해상충 이슈는 RFP 이후 검토 정리) (12/09)", False),
        ("  - RFP 대응을 위한 건축설계사 수배 진행 및 PwC 측에 사전 Q&A(11/11 설명회 등) 정리 자료 전달 (12/10)", False),
        ("• 현대오토에버(HAE) EU DC 폐쇄에 따른 Migration 제안 준비 (12/10)", True),
        ("  - 유럽 데이터센터(EU DC) 폐쇄에 따른 이관 절차(Assessment → Backup → Wave → Verification) 단계별 기술 검토 및 제안서 준비 착수", False),
        ("• 대구 수성 AIDC 정책관 보고 자료 현행화 (12/08)", True),
        ("  - 대구시 정책관의 신규 비전을 반영한 문서 현행화 요청에 대응하여 AI Data Factory 중심 내용으로 자료 재정리", False),
        ("", False),
        ("2. ISV BU 프리세일즈, 영업지원 및 글로벌 파트너(BD) 기술 협업", True),
        ("• 현대차 - Nebius - MZC 협력 협의 및 새만금 GPU 활용·이관 방안 검토 (12/08 ~ 12/09)", True),
        ("  - 현대차·Nebius·MZC 협의를 통해 Nebius의 HW/SW 플랫폼 소개 및 MZC의 대현대차 제안 내용 개괄 공유 (12/08)", False),
        ("  - 현대차 새만금 GPU 재판매 및 다양한 협력 방안 논의: HW 이슈 없음을 확인하고 양측 SW 스택 차이 해소 방안 및 Nebius 사용자의 On-Premise Migration 방안 기술 검토 요청 (12/09)", False),
    ]
    deliverables = [
        ("• 대구시 정책관 신규 비전 반영 대구 AIDC(AI Data Factory 중심) 현행화 자료", False),
        ("• 원익로보틱스 Q&A 정리 자료(PwC 전달본) 및 파트너사(PwC·롯데이노베이트) RFP 대응 사전 협의 내역", False),
        ("• 현대오토에버(HAE) EU DC Migration 프로세스(Assessment → Backup → Wave → Verification) 검토 및 제안 준비 자료", False),
        ("• 현대차-Nebius-MZC 협의 및 새만금 GPU 재판매·SW 스택·On-Prem Migration 기술 검토 기록", False),
        (f"• 산출물 링크: {SHARED_DRIVE_URL}", False),
    ]
    improvements = [
        ("• [질적 개선 및 협업 성과]", True),
        ("  - 전주 현대자동차 GPU RFI 제출 직후 Nebius와의 3자 협의 및 새만금 GPU 재판매 논의를 연계하면서, 향후 본사업 추진 시 핵심 기술 이슈가 될 SW 스택 차이 해소와 Nebius 환경 사용자의 On-Premise 마이그레이션 방안을 선제적으로 도출하여 검토를 요청함.", False),
        ("  - 원익로보틱스 RFP 발송 전 파트너(PwC·롯데이노베이트) 협의를 통해 핵심 요건(생산공장·모사공간 설계 및 건축설계사 확보)을 조기 식별하고, 현대오토에버 EU DC 이관 등 신규 제안 건에도 표준 이관 절차 기반으로 신속히 착수함.", False),
        ("• [다음 주 실행 계획]", True),
        ("  - 원익로보틱스 RFP 대응을 위한 건축설계 관련 파트너 수배 지속 및 PwC 등 협력사 간 MP 제안 구도 구체화", False),
        ("  - 현대오토에버(HAE) EU DC Migration 단계별 세부 수행 방안 정리 및 제안서 작성 진행", False),
        ("  - 현대차 새만금 사업 연계 Nebius SW 스택 호환성·On-Prem Migration 기술 검토 후속 논의 및 대구 AIDC(AI Data Factory) 정책관 협의 지원 지속", False),
        ("• [필요한 지원 사항]", True),
        ("  - 원익로보틱스 RFP 대응용 건축설계 관련 파트너 발굴·협업 조율 지원 및 주요 제안 과제(원익로보틱스, 현대오토에버 EU DC 이관, 현대차·Nebius 협력, 대구 AIDC) 병행에 따른 우선순위 가이드 요청", False),
    ]
    return tasks, deliverables, improvements


def build_week3_standalone_docx(output_path: Path) -> None:
    """3주차 주간 보고서 단독 DOCX 파일을 생성한다."""
    doc = Document()
    configure_doc_layout(doc)
    col_widths = [Cm(4.0), Cm(13.4)]
    w3_tasks, w3_deliv, w3_imp = get_week3_content()
    append_weekly_report_section(
        doc,
        col_widths,
        "3주차 주간 보고 (기간: 2026. 12. 07 ~ 2026. 12. 11)",
        w3_tasks,
        w3_deliv,
        w3_imp,
        "2026. 12. __",
    )
    doc.save(str(output_path))


def build_week2_standalone_docx(output_path: Path) -> None:
    """2주차 주간 보고서 단독 DOCX 파일을 생성한다."""
    doc = Document()
    configure_doc_layout(doc)
    col_widths = [Cm(4.0), Cm(13.4)]
    w2_tasks, w2_deliv, w2_imp = get_week2_content()
    append_weekly_report_section(
        doc,
        col_widths,
        "2주차 주간 보고 (기간: 2026. 11. 30 ~ 2026. 12. 04)",
        w2_tasks,
        w2_deliv,
        w2_imp,
        "2026. 12. __",
    )
    doc.save(str(output_path))


def build_cumulative_docx(output_path: Path) -> None:
    """사전 목표 합의서 + 1주차 + 2주차 누적 보고서 DOCX 파일을 생성한다."""
    doc = Document()
    configure_doc_layout(doc)
    col_widths = [Cm(4.0), Cm(13.4)]

    append_initial_agreement_section(doc, col_widths)

    doc.add_page_break()
    w1_tasks, w1_deliv, w1_imp = get_week1_content()
    append_weekly_report_section(
        doc,
        col_widths,
        "1주차 주간 보고 (기간: 2026. 11. 23 ~ 2026. 11. 27)",
        w1_tasks,
        w1_deliv,
        w1_imp,
        "2026. 11. __",
    )

    doc.add_page_break()
    w2_tasks, w2_deliv, w2_imp = get_week2_content()
    append_weekly_report_section(
        doc,
        col_widths,
        "2주차 주간 보고 (기간: 2026. 11. 30 ~ 2026. 12. 04)",
        w2_tasks,
        w2_deliv,
        w2_imp,
        "2026. 12. __",
    )

    doc.save(str(output_path))


if __name__ == "__main__":
    base_dir = Path(r"c:\dev\antigravity-workspace\pflow")
    w3_path = base_dir / "Performance_Flow_김성호_3주차_주간보고.docx"

    build_week3_standalone_docx(w3_path)
    print(f"3주차 단독본 생성 완료: {w3_path}")
