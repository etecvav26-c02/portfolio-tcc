"""
app/pdf/generator.py
Geração de PDFs do Estagify fiel ao modelo da ETEC Vasco Antônio Venchiarutti.
Reproduz fielmente as 7 seções do Relatório Inicial oficial da escola.
"""
import io, os, hashlib, uuid
from datetime import date, datetime, timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, Image as RLImage, KeepTogether, PageBreak
)
from reportlab.pdfgen import canvas as rl_canvas
import qrcode

# ── Pasta base dos recursos ────────────────────────────────────────────────────
_BASE = os.path.dirname(__file__)
_LOGO_ETEC   = os.path.join(_BASE, "logo_etec.jpeg")    # 134×129 – brasão
_LOGO_HEADER = os.path.join(_BASE, "logo_header.jpeg")  # 969×275 – banner central
_LOGO_CPS    = os.path.join(_BASE, "logo_cps.jpeg")     # 687×106 – CPS/Governo

# ── Cores ──────────────────────────────────────────────────────────────────────
C_BLACK  = colors.black
C_WHITE  = colors.white
C_GRAY   = colors.HexColor("#595959")
C_LGRAY  = colors.HexColor("#D9D9D9")
C_BORDER = colors.HexColor("#000000")

# ── Margens A4 ─────────────────────────────────────────────────────────────────
LEFT = RIGHT = 2.0 * cm
TOP  = 1.5 * cm
BOT  = 2.0 * cm
PAGE_W = A4[0]
CONTENT_W = PAGE_W - LEFT - RIGHT   # ≈ 17.0 cm


# ══════════════════════════════════════════════════════════════════════════════
# CANVAS COM RODAPÉ + NUMERAÇÃO
# ══════════════════════════════════════════════════════════════════════════════
class _FooterCanvas(rl_canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._pages = []

    def showPage(self):
        self._pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        n = len(self._pages)
        for i, state in enumerate(self._pages, 1):
            self.__dict__.update(state)
            self._draw_watermark()
            self._draw_footer(i, n)
            rl_canvas.Canvas.showPage(self)
        rl_canvas.Canvas.save(self)

    def _draw_watermark(self):
        self.saveState()
        try:
            self.setFillAlpha(0.08)
            self.setStrokeAlpha(0.08)
        except Exception:
            pass
        if os.path.exists(_LOGO_ETEC):
            w_size = 9.5 * cm
            x = (PAGE_W - w_size) / 2
            y = (A4[1] - w_size) / 2
            self.drawImage(_LOGO_ETEC, x, y, width=w_size, height=w_size, preserveAspectRatio=True, mask='auto')
        self.restoreState()

    def _draw_footer(self, page_num, total):
        self.saveState()
        self.setFont("Helvetica", 7)
        self.setFillColor(C_GRAY)
        self.setStrokeColor(C_LGRAY)
        self.line(LEFT, 1.5*cm, PAGE_W - RIGHT, 1.5*cm)
        self.drawCentredString(PAGE_W/2, 1.1*cm,
            f"ETEC Vasco Antônio Venchiarutti – Relatório de Estágio  |  Pág. {page_num} / {total}")
        self.restoreState()


# ══════════════════════════════════════════════════════════════════════════════
# ESTILOS
# ══════════════════════════════════════════════════════════════════════════════
def _S():
    return {
        "section": ParagraphStyle("section",
            fontName="Helvetica-Bold", fontSize=10,
            textColor=C_BLACK, alignment=TA_CENTER,
            spaceBefore=8, spaceAfter=4,
            borderWidth=1, borderColor=C_BLACK,
            borderPadding=(3,6,3,6), backColor=C_LGRAY),
        "subsection": ParagraphStyle("subsection",
            fontName="Helvetica-Bold", fontSize=9,
            textColor=C_BLACK, spaceBefore=6, spaceAfter=2),
        "field_label": ParagraphStyle("field_label",
            fontName="Helvetica-Bold", fontSize=8.5, textColor=C_BLACK),
        "field_value": ParagraphStyle("field_value",
            fontName="Helvetica", fontSize=8.5,
            textColor=C_BLACK, leading=12),
        "normal": ParagraphStyle("normal",
            fontName="Helvetica", fontSize=9,
            textColor=C_BLACK, leading=13, spaceAfter=4, alignment=TA_JUSTIFY),
        "small": ParagraphStyle("small",
            fontName="Helvetica", fontSize=7.5,
            textColor=C_GRAY, alignment=TA_CENTER),
        "small_left": ParagraphStyle("small_left",
            fontName="Helvetica", fontSize=7.5, textColor=C_GRAY),
        "instruction": ParagraphStyle("instruction",
            fontName="Helvetica-Oblique", fontSize=8,
            textColor=C_GRAY, leading=11, spaceAfter=2),
        "bold_center": ParagraphStyle("bold_center",
            fontName="Helvetica-Bold", fontSize=9,
            alignment=TA_CENTER),
        "sign_line": ParagraphStyle("sign_line",
            fontName="Helvetica", fontSize=8,
            alignment=TA_CENTER, leading=10),
        "title_capa": ParagraphStyle("title_capa",
            fontName="Helvetica-Bold", fontSize=11,
            alignment=TA_CENTER, spaceBefore=6, spaceAfter=6),
    }


# ══════════════════════════════════════════════════════════════════════════════
# CABEÇALHO PADRÃO (logos da escola)
# ══════════════════════════════════════════════════════════════════════════════
def _make_header() -> list:
    """Monta o cabeçalho institucional com os três logos."""
    S = _S()
    elems = []

    # Linha 1: Logo ETEC | Logo Banner Central | Logo CPS
    header_rows = []
    logo_etec = RLImage(_LOGO_ETEC,   width=1.3*cm,  height=1.25*cm) if os.path.exists(_LOGO_ETEC)   else Paragraph("", S["normal"])
    logo_hdr  = RLImage(_LOGO_HEADER, width=10.5*cm, height=2.98*cm) if os.path.exists(_LOGO_HEADER) else Paragraph("ETEC VAV", S["title_capa"])
    logo_cps  = RLImage(_LOGO_CPS,    width=4.5*cm,  height=0.69*cm) if os.path.exists(_LOGO_CPS)    else Paragraph("", S["normal"])

    header_rows.append([logo_etec, logo_hdr, logo_cps])

    t = Table(header_rows, colWidths=[1.6*cm, 11.0*cm, 4.4*cm])
    t.setStyle(TableStyle([
        ("VALIGN",       (0,0),(-1,-1), "MIDDLE"),
        ("ALIGN",        (0,0),(0,0),   "LEFT"),
        ("ALIGN",        (1,0),(1,0),   "CENTER"),
        ("ALIGN",        (2,0),(2,0),   "RIGHT"),
        ("BOTTOMPADDING",(0,0),(-1,-1), 4),
        ("TOPPADDING",   (0,0),(-1,-1), 4),
    ]))
    elems.append(t)
    elems.append(HRFlowable(width="100%", thickness=1.5, color=C_BLACK, spaceAfter=4))
    return elems


# ══════════════════════════════════════════════════════════════════════════════
# QR CODE de validação
# ══════════════════════════════════════════════════════════════════════════════
def _make_qr(url: str, size_cm: float = 2.5) -> RLImage:
    qr = qrcode.QRCode(version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=4, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return RLImage(buf, width=size_cm*cm, height=size_cm*cm)


# ══════════════════════════════════════════════════════════════════════════════
# BLOCOS REUTILIZÁVEIS
# ══════════════════════════════════════════════════════════════════════════════
def _field_row(label: str, value: str, label_w=4.5, value_w=None) -> Table:
    """Uma linha label + valor com linha inferior."""
    S = _S()
    vw = value_w or (CONTENT_W/cm - label_w)
    t = Table(
        [[Paragraph(f"<b>{label}</b>", S["field_label"]),
          Paragraph(str(value or ""), S["field_value"])]],
        colWidths=[label_w*cm, vw*cm]
    )
    t.setStyle(TableStyle([
        ("VALIGN",        (0,0),(-1,-1), "TOP"),
        ("LEFTPADDING",   (0,0),(-1,-1), 3),
        ("RIGHTPADDING",  (0,0),(-1,-1), 3),
        ("TOPPADDING",    (0,0),(-1,-1), 3),
        ("BOTTOMPADDING", (0,0),(-1,-1), 3),
        ("LINEBELOW",     (0,0),(-1,-1), 0.5, colors.HexColor("#AAAAAA")),
    ]))
    return t


def _section_title(text: str) -> Paragraph:
    return Paragraph(text, _S()["section"])


def _sig_badge(name: str, cpf: str = "", date_str: str = "") -> Table:
    """Cria um selo/card visual de assinatura digital para o documento."""
    S = _S()
    lines = [
        "<font color='#003366' size='6.5'><b>✔ ASSINADO DIGITALMENTE</b></font>",
        f"<b>{name}</b>",
    ]
    if cpf:
        lines.append(f"<font size='6.5' color='#333333'>CPF: {cpf}</font>")
    if date_str:
        lines.append(f"<font size='6.5' color='#333333'>Data: {date_str}</font>")
    lines.append("<font size='6' color='#1B4F72'><b>Validação Estagify PKI</b></font>")

    text = "<br/>".join(lines)
    p_box = Paragraph(text, ParagraphStyle("sig_box_style", fontName="Helvetica", fontSize=7.5, leading=9.5, alignment=TA_CENTER))
    
    badge = Table([[p_box]], colWidths=["95%"])
    badge.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#F0F4F8")),
        ("BOX",        (0,0), (-1,-1), 0.5, colors.HexColor("#003366")),
        ("ALIGN",      (0,0), (-1,-1), "CENTER"),
        ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING",(0,0), (-1,-1), 3),
        ("RIGHTPADDING", (0,0), (-1,-1), 3),
    ]))
    return badge


def _sig_block(parties: list) -> Table:
    """Bloco de assinaturas em colunas iguais com selo visual de assinatura digital."""
    S = _S()
    cells = []
    for p in parties:
        name = (p.get("name") or "").strip()
        cpf = (p.get("cpf") or "").strip()
        date_str = (p.get("date") or "").strip()
        is_signed = bool(p.get("signed"))
        
        col_content = []
        if is_signed and name and date_str:
            col_content.append(_sig_badge(name=name, cpf=cpf, date_str=date_str))
            col_content.append(Spacer(1, 2*mm))
        else:
            col_content.append(Spacer(1, 1.4*cm))

        col_content.append(HRFlowable(width="90%", thickness=0.8, color=C_BLACK))
        col_content.append(Paragraph(name, S["sign_line"]))
        col_content.append(Paragraph(p.get("role", ""), S["sign_line"]))
        
        cells.append(col_content)

    w = CONTENT_W / len(parties)
    t = Table([cells], colWidths=[w]*len(parties))
    t.setStyle(TableStyle([
        ("VALIGN",  (0,0),(-1,-1), "BOTTOM"),
        ("ALIGN",   (0,0),(-1,-1), "CENTER"),
        ("TOPPADDING",   (0,0),(-1,-1), 2),
        ("BOTTOMPADDING",(0,0),(-1,-1), 2),
    ]))
    return t


# ══════════════════════════════════════════════════════════════════════════════
# GERADOR PRINCIPAL
# ══════════════════════════════════════════════════════════════════════════════
class PDFGenerator:

    def __init__(self, pdf_folder: str = "pdfs"):
        self.pdf_folder = pdf_folder
        os.makedirs(pdf_folder, exist_ok=True)

    def _path(self, name: str) -> str:
        return os.path.join(self.pdf_folder, name)

    def _new_doc(self, path: str):
        return SimpleDocTemplate(
            path, pagesize=A4,
            leftMargin=LEFT, rightMargin=RIGHT,
            topMargin=TOP, bottomMargin=BOT + 1.0*cm,
        )

    # ──────────────────────────────────────────────────────────────────────────
    # RELATÓRIO INICIAL  (template da ETEC)
    # ──────────────────────────────────────────────────────────────────────────
    def generate_initial_report(self, d: dict) -> tuple[str, bytes]:
        """
        Gera o Relatório Inicial no modelo exato da ETEC VAV.
        d: dict com todos os dados do estágio + relatório.
        """
        S   = _S()
        doc_code  = f"RI-{d['report_id'][:8].upper()}"
        val_url   = f"https://estagify.com.br/validar/{doc_code}"
        filename  = f"relatorio_inicial_{doc_code}.pdf"
        path      = self._path(filename)
        buf       = io.BytesIO()
        doc       = self._new_doc(buf)
        e         = []   # elements list

        # ═══════════════════════════════════
        # I – CAPA
        # ═══════════════════════════════════
        e += _make_header()
        e.append(_section_title("I – CAPA"))
        e.append(Spacer(1, 3*mm))

        capa_data = [
            ["NOME DO(A) ALUNO(A):", d.get("student_name","")],
            ["CURSO:", d.get("course", "Técnico em Informática para Internet")],
            ["TURNO:", d.get("turno", "")],
            ["ANO DA ÚLTIMA MATRÍCULA:", d.get("last_enrollment_year", "")],
            ["RELATÓRIO Nº:", "01 – INICIAL"],
            ["PERÍODO:", f'De {d.get("period_start","")} a {d.get("period_end","")}'],
            ["TOTAL DE HORAS DO PERÍODO:", f'{d.get("total_period_hours", "")} horas'],
            ["EMPRESA:", d.get("company_name","")],
            ["ENDEREÇO:", d.get("company_address","")],
            ["DEPARTAMENTO / SETOR:", d.get("sector","")],
        ]

        for label, val in capa_data:
            e.append(_field_row(label, val, label_w=5.5, value_w=11.5))
        e.append(Spacer(1, 3*mm))

        # Supervisor da empresa
        e.append(Paragraph("<b>SUPERVISOR(A) DE ESTÁGIO DA EMPRESA:</b>", S["field_label"]))
        e.append(_field_row("Nome:", d.get("supervisor_name",""), label_w=2.5, value_w=14.5))
        e.append(_field_row("Formação Profissional:", d.get("supervisor_role",""), label_w=4.5, value_w=12.5))
        e.append(Spacer(1, 4*mm))

        # Bloco de validação digital (QR + hash) na capa
        qr = _make_qr(val_url, size_cm=2.2)
        val_block = Table(
            [[qr, Paragraph(
                f"<b>Documento digital Estagify</b><br/>"
                f"Código: <font name='Courier'>{doc_code}</font><br/>"
                f"Valide em: {val_url}<br/>"
                f"Hash SHA-256 (primeiros 32 chars):<br/>"
                f"<font name='Courier' size='7'>{d.get('document_hash','')[:32]}...</font>",
                S["small_left"]
            )]],
            colWidths=[2.5*cm, CONTENT_W - 2.5*cm]
        )
        val_block.setStyle(TableStyle([
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#AAAAAA")),
            ("LEFTPADDING",(0,0),(-1,-1),4),
            ("RIGHTPADDING",(0,0),(-1,-1),4),
            ("TOPPADDING",(0,0),(-1,-1),4),
            ("BOTTOMPADDING",(0,0),(-1,-1),4),
        ]))
        e.append(val_block)
        e.append(PageBreak())

        # ═══════════════════════════════════
        # II – CARACTERIZAÇÃO DA EMPRESA
        # ═══════════════════════════════════
        e += _make_header()
        e.append(_section_title("II – CARACTERIZAÇÃO DA EMPRESA"))
        e.append(Spacer(1, 2*mm))
        e.append(Paragraph("<b>CARACTERIZAÇÃO DA INSTITUIÇÃO CONCEDENTE DE ESTÁGIO</b>", S["subsection"]))

        char_data = [
            ("Razão Social:", d.get("company_name","")),
            ("Endereço:", d.get("company_address","")),
            ("Telefone / Fax:", d.get("company_phone","")),
            ("Home-page / E-mail:", d.get("company_email","")),
            ("Atividade Principal da Empresa:", d.get("company_activity","")),
        ]
        for lbl, val in char_data:
            e.append(_field_row(lbl, val, label_w=5.0, value_w=12.0))

        e.append(Spacer(1, 3*mm))
        e.append(Paragraph("<b>CAMPO DE ESTÁGIO</b>", S["subsection"]))
        camp_data = [
            ("Departamento / Setor:",                           d.get("sector","")),
            ("Supervisor(a) do Estágio (Empresa):",             d.get("supervisor_name","")),
            ("Formação Profissional do(a) Supervisor(a):",      d.get("supervisor_role","")),
            ("E-mail do(a) Supervisor(a):",                     d.get("supervisor_email","")),
        ]
        for lbl, val in camp_data:
            e.append(_field_row(lbl, val, label_w=6.5, value_w=10.5))

        e.append(Spacer(1, 2*mm))
        e.append(Paragraph("<b>Principais atividades que serão desenvolvidas:</b>", S["field_label"]))
        e.append(Paragraph(d.get("planned_activities","") or "_" * 120, S["normal"]))
        e.append(Spacer(1, 4*mm))
        e.append(_sig_block([
            {"name": d.get("student_name",""), "role": "Nome do(a) aluno(a)", "cpf": d.get("student_cpf",""), "date": d.get("student_sign_date",""), "signed": d.get("student_signed", False)},
            {"name": d.get("supervisor_name",""), "role": "Supervisor(a) do Estágio (EMPRESA)", "cpf": d.get("supervisor_cpf",""), "date": d.get("company_sign_date",""), "signed": d.get("company_signed", False)},
        ]))
        e.append(PageBreak())

        # ═══════════════════════════════════
        # III – DECLARAÇÃO DA EMPRESA
        # ═══════════════════════════════════
        e += _make_header()
        e.append(_section_title("III – DECLARAÇÃO DA EMPRESA"))
        e.append(Spacer(1, 2*mm))
        e.append(Paragraph(
            "Em duas vias, <b>declaração</b> de Conclusão Parcial ou Total de Estágio para o(a) "
            "<b>ALUNO(A) ESTAGIÁRIO(A)</b> — em papel timbrado da empresa, local, data, "
            "assinatura do(a) supervisor(a) de estágio da empresa e carimbo de CNPJ. "
            "O período e o número de horas devem ser correspondentes a cada relatório.",
            S["instruction"]))
        e.append(Spacer(1, 3*mm))
        e.append(Paragraph("<b>DECLARAÇÃO</b>", S["bold_center"]))
        e.append(Spacer(1, 2*mm))
        e.append(Paragraph("Ao", S["normal"]))
        e.append(Paragraph("Setor de Supervisão de Estágios da", S["normal"]))
        e.append(Paragraph("<b>Escola Técnica Estadual Vasco Antônio Venchiarutti</b>", S["normal"]))
        e.append(Spacer(1, 2*mm))
        e.append(Paragraph("Prezado(a) Professor(a):", S["normal"]))
        e.append(Spacer(1, 2*mm))

        decl_text = (
            f"Declaramos que o(a) aluno(a) <b>{d.get('student_name','_'*30)}</b>, "
            f"do curso da Habilitação Profissional "
            f"<b>{d.get('course','Técnico em Informática para Internet')}</b>, "
            f"realizou estágio nesta empresa no período de "
            f"<b>{d.get('period_start','__/__/____')}</b> a "
            f"<b>{d.get('period_end','__/__/____')}</b>, "
            f"totalizando <b>{d.get('total_period_hours','____')}</b> horas."
        )
        e.append(Paragraph(decl_text, S["normal"]))
        e.append(Spacer(1, 4*mm))

        e.append(_sig_block([
            {"name": d.get("student_name",""), "role": "Nome do(a) aluno(a)", "cpf": d.get("student_cpf",""), "date": d.get("student_sign_date",""), "signed": d.get("student_signed", False)},
            {"name": d.get("supervisor_name",""), "role": "Nome do(a) supervisor(a) de estágio (empresa)", "cpf": d.get("supervisor_cpf",""), "date": d.get("company_sign_date",""), "signed": d.get("company_signed", False)},
        ]))
        e.append(Spacer(1, 3*mm))

        info_sup = [
            ("RG:", d.get("supervisor_rg","")),
            ("CPF:", d.get("supervisor_cpf","")),
            ("Formação Profissional:", d.get("supervisor_role","")),
            ("Registro em Conselho da Área (se houver):", d.get("supervisor_council","")),
            ("LOCAL:", d.get("company_city","")),
            ("DATA:", d.get("signed_date", date.today().strftime("%d/%m/%Y"))),
        ]
        for lbl, val in info_sup:
            e.append(_field_row(lbl, val, label_w=6.0, value_w=11.0))

        e.append(Spacer(1, 4*mm))
        e.append(Paragraph("<b>CARIMBO DE CNPJ DA EMPRESA</b>", S["bold_center"]))
        # Caixa para o carimbo
        stamp_box = Table([[Paragraph(
            f"CNPJ: {d.get('company_cnpj','')}", S["bold_center"])]], colWidths=[CONTENT_W])
        stamp_box.setStyle(TableStyle([
            ("BOX",(0,0),(-1,-1),1,C_BLACK),
            ("TOPPADDING",(0,0),(-1,-1),12),
            ("BOTTOMPADDING",(0,0),(-1,-1),12),
        ]))
        e.append(stamp_box)
        e.append(PageBreak())

        # ═══════════════════════════════════
        # IV – RELATÓRIO DAS ATIVIDADES
        # ═══════════════════════════════════
        e += _make_header()
        e.append(_section_title("IV – RELATÓRIO DAS ATIVIDADES DE ESTÁGIO"))
        e.append(Spacer(1, 2*mm))
        e.append(Paragraph(
            "O <b>RELATÓRIO INICIAL</b> deve conter:", S["field_label"]))
        items = [
            "A forma pela qual ocorreu a sua contratação;",
            "Atribuições como estagiário(a);",
            "Dissertação das atividades desenvolvidas;",
            "<i>OBS.: Nesse tópico, o(a) estagiário(a) deverá relatar, tecnicamente, as "
            "atividades lançadas no Registro Diário de Estágio. "
            "As atividades repetidas deverão ser dissertadas uma única vez.</i>",
            "Dificuldades encontradas;",
            "Sugestão(ões), se houver.",
        ]
        for item in items:
            e.append(Paragraph(f"• {item}", S["normal"]))
        e.append(Spacer(1, 4*mm))

        # Texto preenchido pelo aluno
        rel_text = d.get("activities_text") or d.get("objectives") or ""
        if rel_text:
            e.append(Paragraph(rel_text, S["normal"]))
        else:
            # Linhas em branco para preenchimento
            for _ in range(12):
                e.append(HRFlowable(width="100%", thickness=0.4,
                                    color=colors.HexColor("#CCCCCC"), spaceAfter=8))
        e.append(Spacer(1, 4*mm))

        # Assinatura do aluno
        student_signed_iv = d.get("student_signed", False)
        student_date_iv = (d.get("student_sign_date") or d.get("signed_date","")) if student_signed_iv else ""
        e.append(_sig_block([
            {"name": d.get("student_name",""), "role": "Nome do(a) aluno(a)", "cpf": d.get("student_cpf",""), "date": student_date_iv, "signed": student_signed_iv},
        ]))
        e.append(Paragraph(
            f'DATA: {student_date_iv if student_signed_iv else "___/___/___"}', S["small"]))
        e.append(PageBreak())

        # ═══════════════════════════════════
        # V – REGISTRO DIÁRIO
        # ═══════════════════════════════════
        e += _make_header()
        e.append(_section_title("V – REGISTRO DIÁRIO DO ESTÁGIO"))
        e.append(Spacer(1, 2*mm))

        reg_info = [
            ("Nome do(a) Estagiário(a):", d.get("student_name","")),
            ("Curso da Habilitação Profissional:", d.get("course","Técnico em Informática para Internet")),
            ("Nome da Empresa:", d.get("company_name","")),
            ("Supervisor(a) de Estágio (Empresa):", d.get("supervisor_name","")),
        ]
        for lbl, val in reg_info:
            e.append(_field_row(lbl, val, label_w=5.5, value_w=11.5))
        e.append(Spacer(1, 2*mm))

        e.append(Paragraph("<b>Instruções:</b>", S["field_label"]))
        instrucoes = [
            "[1] – Indicar o dia, mês e ano;",
            "[2] – Registrar diariamente, o(s) título(s) da(s) atividade(s) realizada(s);",
            "[3] – Registrar a hora real de entrada e de saída do estágio;",
            "[4] – Indicar o número de horas realizadas, descontando o tempo gasto com almoço.",
        ]
        for ins in instrucoes:
            e.append(Paragraph(ins, S["instruction"]))
        e.append(Spacer(1, 2*mm))

        # Tabela de registros diários
        entries = d.get("daily_entries", [])
        tbl_data = [[
            Paragraph("<b>[1] DATA</b>",       S["bold_center"]),
            Paragraph("<b>[2] ATIVIDADES</b>", S["bold_center"]),
            Paragraph("<b>[3] HORÁRIO</b>",    S["bold_center"]),
            Paragraph("<b>[4] Nº HORAS</b>",   S["bold_center"]),
        ]]
        total_days  = 0
        total_hours = 0.0
        if entries:
            for en in entries:
                horario = f'{en.get("entry_time","")}\n{en.get("exit_time","")}'
                tbl_data.append([
                    Paragraph(str(en.get("entry_date","")), S["small"]),
                    Paragraph(str(en.get("activities","")), S["small_left"]),
                    Paragraph(horario, S["small"]),
                    Paragraph(str(en.get("hours_worked","")), S["small"]),
                ])
                total_days  += 1
                total_hours += float(en.get("hours_worked") or 0)
        else:
            # 15 linhas em branco para preenchimento manual
            for _ in range(15):
                tbl_data.append(["", "", "", ""])

        tbl_data.append([
            Paragraph(f"<b>TOTAL DE DIAS DO PERÍODO: {total_days if entries else '____'}</b>",
                      S["bold_center"]),
            "",
            Paragraph(f"<b>TOTAL DE HORAS: {total_hours:.1f}h" if entries else "<b>TOTAL DE HORAS: ____</b>",
                      S["bold_center"]),
            "",
        ])

        col_w = [2.5*cm, 9.5*cm, 3.0*cm, 2.0*cm]
        daily_tbl = Table(tbl_data, colWidths=col_w, repeatRows=1)
        daily_tbl.setStyle(TableStyle([
            # Cabeçalho
            ("BACKGROUND",    (0,0),(-1,0),  C_LGRAY),
            ("FONTNAME",      (0,0),(-1,0),  "Helvetica-Bold"),
            ("FONTSIZE",      (0,0),(-1,0),  8),
            # Rodapé totais
            ("BACKGROUND",    (0,-1),(-1,-1), C_LGRAY),
            ("SPAN",          (0,-1),(1,-1)),
            ("SPAN",          (2,-1),(3,-1)),
            # Grid geral
            ("GRID",          (0,0),(-1,-1),  0.5, C_BLACK),
            ("VALIGN",        (0,0),(-1,-1),  "MIDDLE"),
            ("ALIGN",         (0,0),(0,-1),   "CENTER"),
            ("ALIGN",         (2,0),(3,-1),   "CENTER"),
            ("TOPPADDING",    (0,0),(-1,-1),  3),
            ("BOTTOMPADDING", (0,0),(-1,-1),  3),
            ("LEFTPADDING",   (0,0),(-1,-1),  3),
            ("RIGHTPADDING",  (0,0),(-1,-1),  3),
            ("FONTSIZE",      (0,1),(-1,-2),  8),
        ]))
        e.append(daily_tbl)
        e.append(Spacer(1, 2*mm))
        e.append(Paragraph(
            "<i>Somar total de dias e horas ao final de cada ficha.</i>", S["instruction"]))
        e.append(Spacer(1, 3*mm))
        e.append(_sig_block([
            {"name": d.get("student_name",""),   "role": "Assinatura do(a) aluno(a)", "cpf": d.get("student_cpf",""), "date": d.get("student_sign_date") or d.get("signed_date",""), "signed": d.get("student_signed", False)},
            {"name": d.get("supervisor_name",""), "role": "Visto e carimbo – Supervisor(a) (Empresa)", "cpf": d.get("supervisor_cpf",""), "date": d.get("company_sign_date") or d.get("signed_date",""), "signed": d.get("company_signed", False)},
        ]))
        e.append(PageBreak())

        # ═══════════════════════════════════
        # VI – AMOSTRAGEM DAS ATIVIDADES
        # ═══════════════════════════════════
        e += _make_header()
        e.append(_section_title("VI – AMOSTRAGEM DAS ATIVIDADES REALIZADAS"))
        e.append(Spacer(1, 2*mm))
        e.append(Paragraph(
            "Neste item é necessário que o aluno apresente material que comprove as atividades "
            "relacionadas em seu Registro Diário de Estágio, tais como: levantamentos, fotos, "
            "impressos utilizados e demais dados necessários para elaboração do relatório.",
            S["normal"]))
        e.append(Spacer(1, 2*mm))
        e.append(Paragraph(
            "<b>OBS.:</b> Para os alunos estagiários do curso de Informática, a comprovação "
            "se dará através de um <b>CD, DVD ou link</b> com a amostragem das atividades realizadas.",
            S["instruction"]))

        # Campo para URL / comprovante digital
        if d.get("portfolio_url"):
            e.append(Spacer(1, 2*mm))
            e.append(_field_row("Link / Repositório:", d["portfolio_url"],
                                label_w=4.0, value_w=13.0))
        e.append(PageBreak())

        # ═══════════════════════════════════
        # VII – BIBLIOGRAFIA
        # ═══════════════════════════════════
        e += _make_header()
        e.append(_section_title("VII – BIBLIOGRAFIA UTILIZADA DURANTE O PERÍODO DE ESTÁGIO"))
        e.append(Spacer(1, 2*mm))
        bib = d.get("bibliography","")
        if bib:
            e.append(Paragraph(bib, S["normal"]))
        else:
            for _ in range(8):
                e.append(HRFlowable(width="100%", thickness=0.4,
                                    color=colors.HexColor("#CCCCCC"), spaceAfter=8))
        e.append(Spacer(1, 3*mm))

        # Rodapé de autenticidade digital
        e.append(HRFlowable(width="100%", thickness=0.5, color=C_LGRAY, spaceBefore=4))
        e.append(Paragraph(
            f"Documento gerado eletronicamente pelo Estagify. "
            f"Código: <b>{doc_code}</b>. "
            f"Autentique em: {val_url}",
            S["small"]))

        # Build
        doc.build(e, canvasmaker=_FooterCanvas)
        pdf_bytes = buf.getvalue()
        with open(path,"wb") as f:
            f.write(pdf_bytes)
        return path, pdf_bytes

    # ──────────────────────────────────────────────────────────────────────────
    # RELATÓRIO PARCIAL  (mesmo cabeçalho + registro diário obrigatório)
    # ──────────────────────────────────────────────────────────────────────────
    def generate_partial_report(self, d: dict) -> tuple[str, bytes]:
        S   = _S()
        doc_code = f"RP-{d['report_id'][:8].upper()}"
        val_url  = f"https://estagify.com.br/validar/{doc_code}"
        path     = self._path(f"relatorio_parcial_{doc_code}.pdf")
        buf      = io.BytesIO()
        doc      = self._new_doc(buf)
        e        = []

        # Capa
        e += _make_header()
        e.append(_section_title("I – CAPA"))
        capa = [
            ("NOME DO(A) ALUNO(A):",      d.get("student_name","")),
            ("CURSO:",                    d.get("course","Técnico em Informática para Internet")),
            ("RELATÓRIO Nº:",             "02 – PARCIAL"),
            ("PERÍODO:",                  f'De {d.get("period_start","")} a {d.get("period_end","")}'),
            ("TOTAL DE HORAS DO PERÍODO:",f'{d.get("total_period_hours","")} horas'),
            ("EMPRESA:",                  d.get("company_name","")),
            ("DEPARTAMENTO / SETOR:",     d.get("sector","")),
        ]
        for lbl, val in capa:
            e.append(_field_row(lbl, val, label_w=5.5, value_w=11.5))

        qr = _make_qr(val_url, size_cm=2.2)
        vb = Table([[qr, Paragraph(
            f"<b>Estagify</b> · Código: <font name='Courier'>{doc_code}</font><br/>"
            f"Hash: <font name='Courier' size='7'>{d.get('document_hash','')[:32]}...</font>",
            S["small_left"])]],
            colWidths=[2.5*cm, CONTENT_W-2.5*cm])
        vb.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#AAAAAA")),
            ("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),
            ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]))
        e.append(Spacer(1,3*mm))
        e.append(vb)
        e.append(PageBreak())

        # Relatório de atividades
        e += _make_header()
        e.append(_section_title("IV – RELATÓRIO DAS ATIVIDADES DE ESTÁGIO"))
        e.append(Spacer(1,2*mm))
        summary = d.get("activities_summary","")
        if summary:
            e.append(Paragraph(summary, S["normal"]))
        else:
            for _ in range(14):
                e.append(HRFlowable(width="100%",thickness=0.4,
                    color=colors.HexColor("#CCCCCC"),spaceAfter=8))
        if d.get("observations"):
            e.append(Spacer(1,2*mm))
            e.append(Paragraph(f"<b>Observações:</b> {d['observations']}", S["normal"]))
        e.append(Spacer(1,4*mm))
        student_signed_piv = d.get("student_signed", False)
        student_date_piv = (d.get("student_sign_date") or d.get("signed_date","")) if student_signed_piv else ""
        e.append(_sig_block([
            {"name": d.get("student_name",""), "role": "Nome do(a) aluno(a)", "cpf": d.get("student_cpf",""), "date": student_date_piv, "signed": student_signed_piv},
        ]))
        e.append(PageBreak())

        # Registro diário
        e += _make_header()
        e.append(_section_title("V – REGISTRO DIÁRIO DO ESTÁGIO"))
        e.append(Spacer(1,2*mm))
        for lbl, val in [
            ("Nome do(a) Estagiário(a):", d.get("student_name","")),
            ("Curso:", d.get("course","Técnico em Informática para Internet")),
            ("Nome da Empresa:", d.get("company_name","")),
            ("Supervisor(a) de Estágio (Empresa):", d.get("supervisor_name","")),
        ]:
            e.append(_field_row(lbl, val, label_w=5.5, value_w=11.5))
        e.append(Spacer(1,2*mm))

        entries = d.get("daily_entries",[])
        tbl_data = [[
            Paragraph("<b>[1] DATA</b>",       S["bold_center"]),
            Paragraph("<b>[2] ATIVIDADES</b>", S["bold_center"]),
            Paragraph("<b>[3] HORÁRIO</b>",    S["bold_center"]),
            Paragraph("<b>[4] Nº HORAS</b>",   S["bold_center"]),
        ]]
        total_days = 0; total_hours = 0.0
        for en in (entries or [{}]*15):
            if not entries:
                tbl_data.append(["","","",""])
            else:
                tbl_data.append([
                    Paragraph(str(en.get("entry_date","")), S["small"]),
                    Paragraph(str(en.get("activities","")), S["small_left"]),
                    Paragraph(f'{en.get("entry_time","")}\n{en.get("exit_time","")}', S["small"]),
                    Paragraph(str(en.get("hours_worked","")), S["small"]),
                ])
                total_days += 1
                total_hours += float(en.get("hours_worked") or 0)

        tbl_data.append([
            Paragraph(f"<b>TOTAL DE DIAS: {total_days if entries else '____'}</b>", S["bold_center"]),
            "",
            Paragraph(f"<b>TOTAL DE HORAS: {total_hours:.1f}h</b>" if entries else "<b>TOTAL: ____</b>", S["bold_center"]),
            "",
        ])
        daily_tbl = Table(tbl_data, colWidths=[2.5*cm,9.5*cm,3.0*cm,2.0*cm], repeatRows=1)
        daily_tbl.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),C_LGRAY), ("BACKGROUND",(0,-1),(-1,-1),C_LGRAY),
            ("SPAN",(0,-1),(1,-1)), ("SPAN",(2,-1),(3,-1)),
            ("GRID",(0,0),(-1,-1),0.5,C_BLACK),
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("ALIGN",(0,0),(0,-1),"CENTER"), ("ALIGN",(2,0),(3,-1),"CENTER"),
            ("TOPPADDING",(0,0),(-1,-1),3), ("BOTTOMPADDING",(0,0),(-1,-1),3),
            ("LEFTPADDING",(0,0),(-1,-1),3), ("RIGHTPADDING",(0,0),(-1,-1),3),
            ("FONTSIZE",(0,1),(-1,-2),8),
        ]))
        e.append(daily_tbl)
        e.append(Spacer(1,3*mm))
        e.append(_sig_block([
            {"name": d.get("student_name",""), "role": "Assinatura do(a) aluno(a)", "cpf": d.get("student_cpf",""), "date": d.get("student_sign_date") or d.get("signed_date",""), "signed": d.get("student_signed", False)},
            {"name": d.get("supervisor_name",""), "role": "Visto e carimbo – Supervisor(a) (Empresa)", "cpf": d.get("supervisor_cpf",""), "date": d.get("company_sign_date") or d.get("signed_date",""), "signed": d.get("company_signed", False)},
        ]))

        doc.build(e, canvasmaker=_FooterCanvas)
        pdf_bytes = buf.getvalue()
        with open(path,"wb") as f: f.write(pdf_bytes)
        return path, pdf_bytes

    # ──────────────────────────────────────────────────────────────────────────
    # RELATÓRIO FINAL
    # ──────────────────────────────────────────────────────────────────────────
    def generate_final_report(self, d: dict) -> tuple[str, bytes]:
        S        = _S()
        doc_code = f"RF-{d['report_id'][:8].upper()}"
        val_url  = f"https://estagify.com.br/validar/{doc_code}"
        path     = self._path(f"relatorio_final_{doc_code}.pdf")
        buf      = io.BytesIO()
        doc      = self._new_doc(buf)
        e        = []

        e += _make_header()
        e.append(_section_title("I – CAPA"))
        for lbl, val in [
            ("NOME DO(A) ALUNO(A):",       d.get("student_name","")),
            ("CURSO:",                     d.get("course","Técnico em Informática para Internet")),
            ("RELATÓRIO Nº:",              "03 – FINAL"),
            ("PERÍODO TOTAL DE ESTÁGIO:",  f'{d.get("period_start","")} a {d.get("period_end","")}'),
            ("CARGA HORÁRIA TOTAL:",       f'{d.get("total_period_hours","____")} horas'),
            ("EMPRESA:",                   d.get("company_name","")),
        ]:
            e.append(_field_row(lbl, val, label_w=5.5, value_w=11.5))
        e.append(Spacer(1,3*mm))
        qr = _make_qr(val_url, 2.2)
        vb = Table([[qr, Paragraph(
            f"<b>Estagify</b> · Código: <font name='Courier'>{doc_code}</font><br/>"
            f"Hash: <font name='Courier' size='7'>{d.get('document_hash','')[:32]}...</font>",
            S["small_left"])]],
            colWidths=[2.5*cm, CONTENT_W-2.5*cm])
        vb.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#AAAAAA")),
            ("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),
            ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]))
        e.append(vb)
        e.append(PageBreak())

        e += _make_header()
        e.append(_section_title("IV – RELATÓRIO DAS ATIVIDADES DE ESTÁGIO"))
        e.append(Spacer(1,2*mm))
        e.append(Paragraph(
            "O <b>RELATÓRIO FINAL</b> deve conter: resumo das atividades desenvolvidas, "
            "avaliação crítica do estágio e considerações finais.", S["field_label"]))
        e.append(Spacer(1,2*mm))
        for section_name, key in [
            ("Resumo das Atividades Realizadas:", "activities_summary"),
            ("Avaliação do Estágio:", "evaluation"),
            ("Considerações Finais:", "final_considerations"),
        ]:
            e.append(Paragraph(f"<b>{section_name}</b>", S["subsection"]))
            val = d.get(key,"")
            if val:
                e.append(Paragraph(val, S["normal"]))
            else:
                for _ in range(5):
                    e.append(HRFlowable(width="100%",thickness=0.4,
                        color=colors.HexColor("#CCCCCC"),spaceAfter=8))
            e.append(Spacer(1,3*mm))

        e.append(_sig_block([
            {"name": d.get("student_name",""), "role": "Nome do(a) aluno(a)", "cpf": d.get("student_cpf",""), "date": d.get("student_sign_date") or d.get("signed_date",""), "signed": d.get("student_signed", False)},
            {"name": d.get("supervisor_name",""), "role": "Supervisor(a) (Empresa)", "cpf": d.get("supervisor_cpf",""), "date": d.get("company_sign_date") or d.get("signed_date",""), "signed": d.get("company_signed", False)},
            {"name": d.get("school_responsible",""), "role": "Responsável Escolar", "cpf": d.get("school_responsible_cpf",""), "date": d.get("school_sign_date") or d.get("signed_date",""), "signed": d.get("school_signed", False)},
        ]))
        has_any_sig = (d.get("student_signed") or d.get("company_signed") or d.get("school_signed"))
        e.append(Paragraph(
            f'DATA: {d.get("signed_date") if has_any_sig and d.get("signed_date") else "___/___/___"}', S["small"]))
        e.append(HRFlowable(width="100%",thickness=0.5,color=C_LGRAY,spaceBefore=4))
        e.append(Paragraph(
            f"Documento gerado eletronicamente pelo Estagify. Código: <b>{doc_code}</b>. "
            f"Autentique em: {val_url}", S["small"]))

        doc.build(e, canvasmaker=_FooterCanvas)
        pdf_bytes = buf.getvalue()
        with open(path,"wb") as f: f.write(pdf_bytes)
        return path, pdf_bytes

    # ──────────────────────────────────────────────────────────────────────────
    # TERMO DE COMPROMISSO
    # ──────────────────────────────────────────────────────────────────────────
    def generate_commitment_term(self, d: dict) -> tuple[str, bytes]:
        S        = _S()
        doc_code = f"TC-{d['internship_id'][:8].upper()}"
        val_url  = f"https://estagify.com.br/validar/{doc_code}"
        path     = self._path(f"termo_{doc_code}.pdf")
        buf      = io.BytesIO()
        doc      = self._new_doc(buf)
        e        = []

        e += _make_header()
        e.append(_section_title("TERMO DE COMPROMISSO DE ESTÁGIO"))
        e.append(Spacer(1,2*mm))

        for lbl, val in [
            ("Aluno(a):",                     d.get("student_name","")),
            ("CPF do(a) Aluno(a):",           d.get("student_cpf","")),
            ("Curso:",                        d.get("course","Técnico em Informática para Internet")),
            ("Empresa Concedente:",           d.get("company_name","")),
            ("CNPJ da Empresa:",              d.get("company_cnpj","")),
            ("Endereço da Empresa:",          d.get("company_address","")),
            ("Instituição de Ensino:",        d.get("institution_name","")),
            ("CNPJ da Instituição:",          d.get("institution_cnpj","")),
            ("Data de Início:",               d.get("start_date","")),
            ("Data de Término:",              d.get("end_date","")),
            ("Carga Horária Semanal:",        f'{d.get("weekly_hours","")}h'),
            ("Carga Horária Total:",          f'{d.get("total_hours","")}h'),
            ("Departamento / Setor:",         d.get("sector","")),
            ("Supervisor(a) (Empresa):",      d.get("supervisor_name","")),
            ("CPF do(a) Supervisor(a):",      d.get("supervisor_cpf","")),
            ("Formação do(a) Supervisor(a):", d.get("supervisor_role","")),
        ]:
            e.append(_field_row(lbl, val, label_w=5.5, value_w=11.5))

        e.append(Spacer(1,3*mm))
        clauses = [
            "O estagiário compromete-se a cumprir a carga horária acordada, respeitando as "
            "normas internas da empresa e da instituição de ensino.",
            "A empresa concorda em oferecer condições adequadas para o desenvolvimento das "
            "atividades de estágio, em conformidade com a Lei nº 11.788/2008.",
            "A instituição de ensino acompanhará e avaliará as atividades do estagiário "
            "por meio do orientador designado.",
            "Este termo é válido pelo período estabelecido, podendo ser rescindido por "
            "qualquer das partes mediante aviso prévio de 30 dias.",
        ]
        e.append(Paragraph("<b>CLÁUSULAS</b>", S["subsection"]))
        for i, cl in enumerate(clauses, 1):
            e.append(Paragraph(f"<b>Cláusula {i}ª:</b> {cl}", S["normal"]))

        e.append(Spacer(1,4*mm))
        e.append(_sig_block([
            {"name": d.get("student_name",""),       "role": "Aluno(a)", "cpf": d.get("student_cpf",""), "date": d.get("student_sign_date") or d.get("signed_date",""), "signed": d.get("student_signed", False)},
            {"name": d.get("supervisor_name",""),    "role": "Supervisor(a) (Empresa)", "cpf": d.get("supervisor_cpf",""), "date": d.get("company_sign_date") or d.get("signed_date",""), "signed": d.get("company_signed", False)},
            {"name": d.get("school_responsible",""), "role": "Responsável Escolar", "cpf": d.get("school_responsible_cpf",""), "date": d.get("school_sign_date") or d.get("signed_date",""), "signed": d.get("school_signed", False)},
        ]))
        e.append(Spacer(1,3*mm))
        qr = _make_qr(val_url,2.2)
        vb = Table([[qr, Paragraph(
            f"<b>Estagify</b> · Código: <font name='Courier'>{doc_code}</font><br/>"
            f"Valide em: {val_url}<br/>"
            f"Hash: <font name='Courier' size='7'>{d.get('document_hash','')[:32]}...</font>",
            S["small_left"])]],
            colWidths=[2.5*cm, CONTENT_W-2.5*cm])
        vb.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#AAAAAA")),
            ("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),
            ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]))
        e.append(vb)

        doc.build(e, canvasmaker=_FooterCanvas)
        pdf_bytes = buf.getvalue()
        with open(path,"wb") as f: f.write(pdf_bytes)
        return path, pdf_bytes

    # ──────────────────────────────────────────────────────────────────────────
    # RELATÓRIO ÚNICO (4)
    # ──────────────────────────────────────────────────────────────────────────
    def generate_single_report(self, d: dict) -> tuple[str, bytes]:
        """
        Gera o Relatório Único (modelo 4 da ETEVAV).
        Consolida Capa, Caracterização da Empresa, Declaração, Relatório de Atividades,
        Registro Diário, Amostragem e Bibliografia em um documento completo.
        """
        S        = _S()
        doc_code = f"RU-{d['report_id'][:8].upper()}"
        val_url  = f"https://estagify.com.br/validar/{doc_code}"
        filename = f"relatorio_unico_{doc_code}.pdf"
        path     = self._path(filename)
        buf      = io.BytesIO()
        doc      = self._new_doc(buf)
        e        = []

        # ── I – CAPA ──
        e += _make_header()
        e.append(_section_title("I – CAPA"))
        e.append(Spacer(1, 3*mm))

        capa_data = [
            ["NOME DO(A) ALUNO(A):", d.get("student_name","")],
            ["CURSO:", d.get("course", "Técnico em Informática para Internet")],
            ["TURNO:", d.get("turno", "")],
            ["ANO DA ÚLTIMA MATRÍCULA:", d.get("last_enrollment_year", "")],
            ["RELATÓRIO Nº:", "04 – ÚNICO"],
            ["PERÍODO TOTAL DO ESTÁGIO:", f'De {d.get("period_start","")} a {d.get("period_end","")}'],
            ["TOTAL DE HORAS DO ESTÁGIO:", f'{d.get("total_period_hours", "")} horas'],
            ["EMPRESA:", d.get("company_name","")],
            ["ENDEREÇO:", d.get("company_address","")],
            ["DEPARTAMENTO / SETOR:", d.get("sector","")],
        ]
        for label, val in capa_data:
            e.append(_field_row(label, val, label_w=5.5, value_w=11.5))
        e.append(Spacer(1, 3*mm))

        e.append(Paragraph("<b>SUPERVISOR(A) DE ESTÁGIO DA EMPRESA:</b>", S["field_label"]))
        e.append(_field_row("Nome:", d.get("supervisor_name",""), label_w=2.5, value_w=14.5))
        e.append(_field_row("Formação Profissional:", d.get("supervisor_role",""), label_w=4.5, value_w=12.5))
        e.append(Spacer(1, 4*mm))

        qr = _make_qr(val_url, size_cm=2.2)
        val_block = Table(
            [[qr, Paragraph(
                f"<b>Documento digital Estagify</b><br/>"
                f"Código: <font name='Courier'>{doc_code}</font><br/>"
                f"Valide em: {val_url}<br/>"
                f"Hash SHA-256 (primeiros 32 chars):<br/>"
                f"<font name='Courier' size='7'>{d.get('document_hash','')[:32]}...</font>",
                S["small_left"]
            )]],
            colWidths=[2.5*cm, CONTENT_W - 2.5*cm]
        )
        val_block.setStyle(TableStyle([
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#AAAAAA")),
            ("LEFTPADDING",(0,0),(-1,-1),4),
            ("RIGHTPADDING",(0,0),(-1,-1),4),
            ("TOPPADDING",(0,0),(-1,-1),4),
            ("BOTTOMPADDING",(0,0),(-1,-1),4),
        ]))
        e.append(val_block)
        e.append(PageBreak())

        # ── II – CARACTERIZAÇÃO DA EMPRESA ──
        e += _make_header()
        e.append(_section_title("II – CARACTERIZAÇÃO DA EMPRESA"))
        e.append(Spacer(1, 2*mm))
        e.append(Paragraph("<b>CARACTERIZAÇÃO DA INSTITUIÇÃO CONCEDENTE DE ESTÁGIO</b>", S["subsection"]))

        char_data = [
            ("Razão Social:", d.get("company_name","")),
            ("Endereço:", d.get("company_address","")),
            ("Telefone / Fax:", d.get("company_phone","")),
            ("Home-page / E-mail:", d.get("company_email","")),
            ("Atividade Principal da Empresa:", d.get("company_activity","")),
        ]
        for lbl, val in char_data:
            e.append(_field_row(lbl, val, label_w=5.0, value_w=12.0))

        e.append(Spacer(1, 3*mm))
        e.append(Paragraph("<b>CAMPO DE ESTÁGIO</b>", S["subsection"]))
        camp_data = [
            ("Departamento / Setor:", d.get("sector","")),
            ("Supervisor(a) do Estágio (Empresa):", d.get("supervisor_name","")),
            ("Formação Profissional do(a) Supervisor(a):", d.get("supervisor_role","")),
            ("E-mail do(a) Supervisor(a):", d.get("supervisor_email","")),
        ]
        for lbl, val in camp_data:
            e.append(_field_row(lbl, val, label_w=6.5, value_w=10.5))

        e.append(Spacer(1, 2*mm))
        e.append(Paragraph("<b>Principais atividades desenvolvidas:</b>", S["field_label"]))
        e.append(Paragraph(d.get("planned_activities","") or d.get("activities_summary","") or "_" * 120, S["normal"]))
        e.append(Spacer(1, 4*mm))
        e.append(_sig_block([
            {"name": d.get("student_name",""), "role": "Nome do(a) aluno(a)", "cpf": d.get("student_cpf",""), "date": d.get("student_sign_date") or d.get("signed_date",""), "signed": d.get("student_signed", False)},
            {"name": d.get("supervisor_name",""), "role": "Supervisor(a) do Estágio (EMPRESA)", "cpf": d.get("supervisor_cpf",""), "date": d.get("company_sign_date") or d.get("signed_date",""), "signed": d.get("company_signed", False)},
        ]))
        e.append(PageBreak())

        # ── III – DECLARAÇÃO DA EMPRESA ──
        e += _make_header()
        e.append(_section_title("III – DECLARAÇÃO DA EMPRESA"))
        e.append(Spacer(1, 2*mm))
        e.append(Paragraph("<b>DECLARAÇÃO</b>", S["bold_center"]))
        e.append(Spacer(1, 2*mm))
        e.append(Paragraph("Ao Setor de Supervisão de Estágios da <b>Escola Técnica Estadual Vasco Antônio Venchiarutti</b>", S["normal"]))
        e.append(Spacer(1, 2*mm))

        decl_text = (
            f"Declaramos que o(a) aluno(a) <b>{d.get('student_name','_'*30)}</b>, "
            f"do curso da Habilitação Profissional <b>{d.get('course','Técnico em Informática para Internet')}</b>, "
            f"realizou estágio nesta empresa no período de <b>{d.get('period_start','__/__/____')}</b> a "
            f"<b>{d.get('period_end','__/__/____')}</b>, totalizando <b>{d.get('total_period_hours','____')}</b> horas."
        )
        e.append(Paragraph(decl_text, S["normal"]))
        e.append(Spacer(1, 4*mm))

        e.append(_sig_block([
            {"name": d.get("student_name",""), "role": "Nome do(a) aluno(a)", "cpf": d.get("student_cpf",""), "date": d.get("student_sign_date") or d.get("signed_date",""), "signed": d.get("student_signed", False)},
            {"name": d.get("supervisor_name",""), "role": "Nome do(a) supervisor(a) de estágio (empresa)", "cpf": d.get("supervisor_cpf",""), "date": d.get("company_sign_date") or d.get("signed_date",""), "signed": d.get("company_signed", False)},
        ]))
        e.append(Spacer(1, 3*mm))

        info_sup = [
            ("RG:", d.get("supervisor_rg","")),
            ("CPF:", d.get("supervisor_cpf","")),
            ("Formação Profissional:", d.get("supervisor_role","")),
            ("Registro em Conselho da Área (se houver):", d.get("supervisor_council","")),
            ("LOCAL:", d.get("company_city","")),
            ("DATA:", (d.get("company_sign_date") or d.get("signed_date")) if d.get("company_signed") else "__/__/____"),
        ]
        for lbl, val in info_sup:
            e.append(_field_row(lbl, val, label_w=6.0, value_w=11.0))
        e.append(PageBreak())

        # ── IV – RELATÓRIO DAS ATIVIDADES ──
        e += _make_header()
        e.append(_section_title("IV – RELATÓRIO DAS ATIVIDADES DE ESTÁGIO"))
        e.append(Spacer(1, 2*mm))
        rel_text = d.get("activities_text") or d.get("activities_summary") or d.get("objectives") or ""
        if rel_text:
            e.append(Paragraph(rel_text, S["normal"]))
        else:
            for _ in range(12):
                e.append(HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#CCCCCC"), spaceAfter=8))
        if d.get("evaluation"):
            e.append(Spacer(1, 2*mm))
            e.append(Paragraph(f"<b>Avaliação do Estágio:</b> {d['evaluation']}", S["normal"]))
        if d.get("final_considerations"):
            e.append(Spacer(1, 2*mm))
            e.append(Paragraph(f"<b>Considerações Finais:</b> {d['final_considerations']}", S["normal"]))
        e.append(Spacer(1, 4*mm))

        e.append(_sig_block([
            {"name": d.get("student_name",""), "role": "Nome do(a) aluno(a)", "cpf": d.get("student_cpf",""), "date": d.get("student_sign_date") or d.get("signed_date",""), "signed": d.get("student_signed", False)},
            {"name": d.get("supervisor_name",""), "role": "Supervisor(a) (Empresa)", "cpf": d.get("supervisor_cpf",""), "date": d.get("company_sign_date") or d.get("signed_date",""), "signed": d.get("company_signed", False)},
            {"name": d.get("school_responsible",""), "role": "Responsável Escolar", "cpf": d.get("school_responsible_cpf",""), "date": d.get("school_sign_date") or d.get("signed_date",""), "signed": d.get("school_signed", False)},
        ]))
        e.append(PageBreak())

        # ── V – REGISTRO DIÁRIO ──
        e += _make_header()
        e.append(_section_title("V – REGISTRO DIÁRIO DO ESTÁGIO"))
        e.append(Spacer(1, 2*mm))
        for lbl, val in [
            ("Nome do(a) Estagiário(a):", d.get("student_name","")),
            ("Curso:", d.get("course","Técnico em Informática para Internet")),
            ("Nome da Empresa:", d.get("company_name","")),
            ("Supervisor(a) de Estágio (Empresa):", d.get("supervisor_name","")),
        ]:
            e.append(_field_row(lbl, val, label_w=5.5, value_w=11.5))
        e.append(Spacer(1, 2*mm))

        entries = d.get("daily_entries", [])
        tbl_data = [[
            Paragraph("<b>[1] DATA</b>", S["bold_center"]),
            Paragraph("<b>[2] ATIVIDADES</b>", S["bold_center"]),
            Paragraph("<b>[3] HORÁRIO</b>", S["bold_center"]),
            Paragraph("<b>[4] Nº HORAS</b>", S["bold_center"]),
        ]]
        total_days = 0; total_hours = 0.0
        for en in (entries or [{}]*15):
            if not entries:
                tbl_data.append(["","","",""])
            else:
                tbl_data.append([
                    Paragraph(str(en.get("entry_date","")), S["small"]),
                    Paragraph(str(en.get("activities","")), S["small_left"]),
                    Paragraph(f'{en.get("entry_time","")}\n{en.get("exit_time","")}', S["small"]),
                    Paragraph(str(en.get("hours_worked","")), S["small"]),
                ])
                total_days += 1
                total_hours += float(en.get("hours_worked") or 0)

        tbl_data.append([
            Paragraph(f"<b>TOTAL DE DIAS: {total_days if entries else '____'}</b>", S["bold_center"]),
            "",
            Paragraph(f"<b>TOTAL DE HORAS: {total_hours:.1f}h</b>" if entries else "<b>TOTAL: ____</b>", S["bold_center"]),
            "",
        ])
        daily_tbl = Table(tbl_data, colWidths=[2.5*cm, 9.5*cm, 3.0*cm, 2.0*cm], repeatRows=1)
        daily_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), C_LGRAY),
            ("BACKGROUND", (0,-1), (-1,-1), C_LGRAY),
            ("SPAN", (0,-1), (1,-1)), ("SPAN", (2,-1), (3,-1)),
            ("GRID", (0,0), (-1,-1), 0.5, C_BLACK),
            ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
            ("ALIGN", (0,0), (0,-1), "CENTER"), ("ALIGN", (2,0), (3,-1), "CENTER"),
            ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3),
            ("LEFTPADDING", (0,0), (-1,-1), 3), ("RIGHTPADDING", (0,0), (-1,-1), 3),
            ("FONTSIZE", (0,1), (-1,-2), 8),
        ]))
        e.append(daily_tbl)
        e.append(Spacer(1, 3*mm))
        e.append(_sig_block([
            {"name": d.get("student_name",""), "role": "Assinatura do(a) aluno(a)", "cpf": d.get("student_cpf",""), "date": d.get("student_sign_date") or d.get("signed_date",""), "signed": d.get("student_signed", False)},
            {"name": d.get("supervisor_name",""), "role": "Visto e carimbo – Supervisor(a) (Empresa)", "cpf": d.get("supervisor_cpf",""), "date": d.get("company_sign_date") or d.get("signed_date",""), "signed": d.get("company_signed", False)},
        ]))

        doc.build(e, canvasmaker=_FooterCanvas)
        pdf_bytes = buf.getvalue()
        with open(path, "wb") as f:
            f.write(pdf_bytes)
        return path, pdf_bytes
