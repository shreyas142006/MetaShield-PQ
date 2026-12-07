"""Build MetaShield-PQ_Report_Final.docx technical report from verified data/eval/*.json artifacts.

Document styling:
- A4 page (8.27 in x 11.69 in), margins (0.90, 0.83, 0.90, 0.90), 3 pt solid black page border
- Default font: Times New Roman 12 pt, justified body text; Courier New for code
- Top header: dynamic Word PAGE field + ' | Page' with #A6A6A6 bottom border
- Bottom footer: 'MetaShield-PQ' (10 pt)
- Headings: H1 16 pt Bold black, H2 13 pt Bold black, H3 11.5 pt Bold #1F4D78
- Tables: 9 pt Times New Roman, #DCE6F1 shaded header row, solid single borders
- Captions: Centered 10 pt with bold 'Figure X.Y:' / 'Table X.Y:' prefix
- Sections 1-12 + Abstract + References + Appendices A-D populated from data/eval/*.json
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
EVAL_DIR = PROJECT_ROOT / "data" / "eval"
FIG_DIR = PROJECT_ROOT / "docs" / "figures"
OUT_DOCX = PROJECT_ROOT / "docs" / "MetaShield-PQ_Report_Final.docx"


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _set_doc_defaults(doc: docx.Document) -> None:
    """Configure A4 margins, 3pt black page border (w:pgBorders), Times New Roman 12pt, and exact heading styles."""
    sec = doc.sections[0]
    sec.page_width = Inches(11906 / 1440)
    sec.page_height = Inches(16838 / 1440)
    sec.top_margin = Inches(1300 / 1440)
    sec.bottom_margin = Inches(1200 / 1440)
    sec.left_margin = Inches(1300 / 1440)
    sec.right_margin = Inches(1300 / 1440)
    sec.header_distance = Inches(600 / 1440)
    sec.footer_distance = Inches(500 / 1440)
    sec.different_first_page_header_footer = False

    # 3 pt (sz="24") solid black page border around every page
    sect_pr = sec._sectPr
    existing_bdr = sect_pr.find(qn("w:pgBorders"))
    if existing_bdr is not None:
        sect_pr.remove(existing_bdr)
    pg_borders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page">'
        '<w:top w:val="single" w:sz="24" w:space="24" w:color="000000"/>'
        '<w:left w:val="single" w:sz="24" w:space="24" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="24" w:space="24" w:color="000000"/>'
        '<w:right w:val="single" w:sz="24" w:space="24" w:color="000000"/>'
        "</w:pgBorders>"
    )
    pg_mar = sect_pr.find(qn("w:pgMar"))
    if pg_mar is not None:
        pg_mar.addnext(pg_borders)
    else:
        sect_pr.append(pg_borders)

    # Normal style: Times New Roman 12 pt, 1.10x line spacing, 5.5 pt after
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    normal.paragraph_format.space_after = Pt(5.5)
    normal.paragraph_format.line_spacing = 1.10

    # Ensure rFonts sets ascii/hAnsi/cs/eastAsia
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        rfonts.set(qn(f"w:{attr}"), "Times New Roman")

    # Heading 1: 16 pt Bold Black
    h1 = doc.styles["Heading 1"]
    h1.font.name = "Times New Roman"
    h1.font.size = Pt(16)
    h1.font.bold = True
    h1.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(6)
    h1.paragraph_format.keep_with_next = True

    # Heading 2: 13 pt Bold Black
    h2 = doc.styles["Heading 2"]
    h2.font.name = "Times New Roman"
    h2.font.size = Pt(13)
    h2.font.bold = True
    h2.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    h2.paragraph_format.space_before = Pt(8)
    h2.paragraph_format.space_after = Pt(4)
    h2.paragraph_format.keep_with_next = True

    # Heading 3: 11.5 pt Bold #1F4D78
    h3 = doc.styles["Heading 3"]
    h3.font.name = "Times New Roman"
    h3.font.size = Pt(11.5)
    h3.font.bold = True
    h3.font.color.rgb = RGBColor(0x1F, 0x4D, 0x78)
    h3.paragraph_format.space_before = Pt(6)
    h3.paragraph_format.space_after = Pt(3)
    h3.paragraph_format.keep_with_next = True

    # Header: dynamic PAGE field + " | Page" with bottom #A6A6A6 rule
    hdr = sec.header
    hp = hdr.paragraphs[0]
    hp.paragraph_format.space_after = Pt(6)
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="2" w:color="A6A6A6"/></w:pBdr>'
    )
    hp._p.get_or_add_pPr().append(pBdr)

    def _add_page_field(paragraph):
        r_begin = paragraph.add_run()
        r_begin.font.name = "Times New Roman"
        r_begin.font.size = Pt(10)
        r_begin.font.color.rgb = RGBColor(0x59, 0x59, 0x59)
        fld1 = OxmlElement("w:fldChar")
        fld1.set(qn("w:fldCharType"), "begin")
        r_begin._r.append(fld1)

        r_instr = paragraph.add_run()
        r_instr.font.name = "Times New Roman"
        r_instr.font.size = Pt(10)
        r_instr.font.color.rgb = RGBColor(0x59, 0x59, 0x59)
        instr = OxmlElement("w:instrText")
        instr.text = "PAGE"
        r_instr._r.append(instr)

        r_sep = paragraph.add_run()
        fld2 = OxmlElement("w:fldChar")
        fld2.set(qn("w:fldCharType"), "separate")
        r_sep._r.append(fld2)

        r_num = paragraph.add_run("1")
        r_num.font.name = "Times New Roman"
        r_num.font.size = Pt(10)
        r_num.font.color.rgb = RGBColor(0x59, 0x59, 0x59)

        r_end = paragraph.add_run()
        fld3 = OxmlElement("w:fldChar")
        fld3.set(qn("w:fldCharType"), "end")
        r_end._r.append(fld3)

    _add_page_field(hp)
    r_pipe = hp.add_run(" | Page")
    r_pipe.font.name = "Times New Roman"
    r_pipe.font.size = Pt(9)
    r_pipe.font.color.rgb = RGBColor(0x7F, 0x7F, 0x7F)

    # Footer: MetaShield-PQ (10 pt black)
    ftr = sec.footer
    fp = ftr.paragraphs[0]
    rf = fp.add_run("MetaShield-PQ")
    rf.font.name = "Times New Roman"
    rf.font.size = Pt(10)
    rf.font.color.rgb = RGBColor(0x00, 0x00, 0x00)


def add_body(doc: docx.Document, text: str, *, bold_prefix: str | None = None) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
    p.add_run(text)


def add_bullet(doc: docx.Document, text: str, *, bold_prefix: str | None = None) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
    p.add_run(text)


def add_equation(doc: docx.Document, eq_text: str, eq_num: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(f"{eq_text}        ({eq_num})")
    r.font.name = "Courier New"
    r.font.size = Pt(10)


def add_code_block(doc: docx.Document, lines: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.02
    r = p.add_run(lines.strip("\n"))
    r.font.name = "Courier New"
    r.font.size = Pt(8.5)


def add_figure(doc: docx.Document, filename: str, label: str, caption: str, width_in: float = 6.15) -> None:
    img_path = FIG_DIR / filename
    if not img_path.exists():
        raise FileNotFoundError(f"Missing figure: {img_path}")
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    r1 = p_cap.add_run(f"{label}: ")
    r1.bold = True
    r1.font.size = Pt(10)
    r2 = p_cap.add_run(caption)
    r2.font.size = Pt(10)


def add_styled_table(
    doc: docx.Document,
    table_label: str,
    table_caption: str,
    headers: list[str],
    rows: Iterable[list[str]],
    col_widths_in: list[float] | None = None,
) -> None:
    # Caption above table
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(6)
    p_cap.paragraph_format.space_after = Pt(3)
    p_cap.paragraph_format.keep_with_next = True
    r1 = p_cap.add_run(f"{table_label}: ")
    r1.bold = True
    r1.font.size = Pt(10)
    r2 = p_cap.add_run(table_caption)
    r2.font.size = Pt(10)

    row_list = list(rows)
    table = doc.add_table(rows=1 + len(row_list), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    # Full-width (9306 dxa) + solid black borders + cell margins
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is not None:
        tbl_pr.remove(tbl_w)
    tbl_pr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="9306" w:type="dxa"/>'))
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        '<w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
        "</w:tblBorders>"
    )
    tbl_pr.append(borders)
    cell_mar = parse_xml(
        f'<w:tblCellMar {nsdecls("w")}>'
        '<w:top w:w="55" w:type="dxa"/>'
        '<w:bottom w:w="55" w:type="dxa"/>'
        '<w:left w:w="80" w:type="dxa"/>'
        '<w:right w:w="80" w:type="dxa"/>'
        "</w:tblCellMar>"
    )
    tbl_pr.append(cell_mar)

    # Header row shaded #DCE6F1
    hdr_cells = table.rows[0].cells
    # Mark header row as repeat header across page breaks
    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    tr_pr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

    for idx, text in enumerate(headers):
        cell = hdr_cells[idx]
        if col_widths_in:
            cell.width = Inches(col_widths_in[idx])
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="DCE6F1"/>')
        cell._tc.get_or_add_tcPr().append(shd)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        r = p.add_run(text)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(9)

    for r_idx, row_vals in enumerate(row_list):
        cells = table.rows[r_idx + 1].cells
        for c_idx, val in enumerate(row_vals):
            cell = cells[c_idx]
            if col_widths_in:
                cell.width = Inches(col_widths_in[c_idx])
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            r = p.add_run(str(val))
            r.font.name = "Times New Roman"
            r.font.size = Pt(9)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def build_report() -> Path:
    ablation = json.loads((EVAL_DIR / "ablation_report.json").read_text(encoding="utf-8"))
    bench = json.loads((EVAL_DIR / "performance_benchmarks.json").read_text(encoding="utf-8"))
    qload = json.loads((EVAL_DIR / "queue_load_report.json").read_text(encoding="utf-8"))

    sha_ablation = _file_sha256(EVAL_DIR / "ablation_report.json")
    sha_bench = _file_sha256(EVAL_DIR / "performance_benchmarks.json")
    sha_qload = _file_sha256(EVAL_DIR / "queue_load_report.json")

    cfgA = ablation["configs"]["A"]
    cfgB = ablation["configs"]["B"]
    cfgC = ablation["configs"]["C"]
    cfgD = ablation["configs"]["D"]
    cfgE = ablation["configs"]["E"]

    doc = docx.Document()
    doc.core_properties.author = "Shreyas Sreedhara"
    doc.core_properties.title = "MetaShield-PQ: Post-Quantum Metadata-Private Messaging and Empirical Side-Channel Evaluation Platform"
    doc.core_properties.comments = ""
    _set_doc_defaults(doc)

    # =========================================================================
    # TITLE BLOCK & ABSTRACT
    # =========================================================================
    p0 = doc.add_paragraph()
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_after = Pt(4)
    r0 = p0.add_run("MetaShield-PQ")
    r0.bold = True
    r0.font.size = Pt(11)
    r0.font.color.rgb = RGBColor(0x40, 0x40, 0x40)

    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.space_after = Pt(12)
    r1 = p1.add_run(
        "MetaShield-PQ: A Post-Quantum Metadata-Private Messaging and Empirical Side-Channel Evaluation Platform"
    )
    r1.bold = True
    r1.font.size = Pt(18)

    p_abs_h = doc.add_paragraph()
    p_abs_h.paragraph_format.space_before = Pt(4)
    p_abs_h.paragraph_format.space_after = Pt(4)
    r_ah = p_abs_h.add_run("Abstract")
    r_ah.bold = True
    r_ah.font.size = Pt(14)

    add_body(
        doc,
        "Modern end-to-end encrypted (E2EE) messaging protocols protect message confidentiality against passive wiretappers "
        "and, with recent post-quantum upgrades, against future quantum adversaries. However, ciphertext byte lengths, "
        "inter-arrival timing, packet bursts, and unencrypted relay routing headers continue to expose who communicates with "
        "whom, when, and what activity is taking place—and individual metadata defenses are rarely evaluated quantitatively "
        "against adaptive classifiers. This report presents MetaShield-PQ (release v2.0.0), a post-quantum metadata-private "
        "messaging and empirical side-channel evaluation platform built with a Python FastAPI zero-knowledge relay and a "
        "React 19 + TypeScript client. All key generation, hybrid post-quantum key agreement (ML-KEM-768 NIST FIPS 203 + "
        "X25519 PQXDH), Double Ratchet state transitions, AES-256-GCM authenticated encryption, Padmé/fixed-cell padding, and "
        "Post-Quantum Sealed Sender wrapping execute strictly within the client trust boundary. On the relay, admission is "
        "decoupled from delivery via a bounded asynchronous queue with a 100,000-entry two-key LRU deduplicator, HTTP 429 "
        "back-pressure, 400 ms mix-window batch shuffling, credential-redacted dead-letter handling, and constant-time "
        "administrative authentication.",
    )
    add_body(
        doc,
        f"The platform was evaluated across five progressive privacy configurations (Configs A–E) on a session-grouped "
        f"synthetic communication benchmark of {ablation['num_sessions']} independent sessions ({ablation['total_real_messages']:,} "
        f"messages across five activity archetypes), with zero session overlap between training and test partitions across five "
        f"independent random seeds. Under raw post-quantum E2EE (Config A), a passive Random Forest traffic-analysis adversary "
        f"reached {cfgA['five_seed_mean_accuracy']*100:.1f}% classification accuracy, 100% relay sender attribution, and "
        f"{cfgA['mi_size_bits']:.4f} bits of wire-size Mutual Information (out of {ablation['max_entropy_bits']:.4f} bits "
        f"maximum entropy). Partial defenses proved insufficient: Padmé padding alone (Config B) reduced wire-size Mutual "
        f"Information to {cfgB['mi_size_bits']:.4f} bits at {cfgB['bandwidth_overhead_x']:.2f}x bandwidth but left adversary "
        f"accuracy at {cfgB['five_seed_mean_accuracy']*100:.1f}% via timing cues, while Poisson cover traffic without uniform "
        f"cells (Config D) reduced accuracy only to {cfgD['five_seed_mean_accuracy']*100:.2f}% ± {cfgD['five_seed_std_accuracy']*100:.2f}%. "
        f"Composing all layers in Config E (4 KB uniform cells, PQ Sealed Sender, 1.25 Hz Poisson cover traffic, and 400 ms "
        f"mix batching) collapsed adversary accuracy to {cfgE['five_seed_mean_accuracy']*100:.2f}% ± {cfgE['five_seed_std_accuracy']*100:.2f}% "
        f"(statistically matching the 20.0% random-chance floor), reduced wire-size Mutual Information to {cfgE['mi_size_bits']:.4f} bits, "
        f"and lowered relay sender attribution to 20.0%, at a quantified trade-off of {cfgE['bandwidth_overhead_x']:.2f}x bandwidth "
        f"and +{cfgE['mean_added_latency_ms']:.1f} ms shaping delay. Bounded-queue admission sustained 39,566 to 50,958 events per "
        f"second with zero unexplained event loss in every workload, and all 20 automated tests (14 Python, 6 TypeScript) plus "
        f"live 11/11 browser functional checks pass. The traffic-analysis results are synthetic and do not represent live enterprise "
        f"WAN captures; all limitations are stated openly.",
    )
    add_body(
        doc,
        "post-quantum cryptography, ML-KEM-768, PQXDH, Double Ratchet, Sealed Sender, Padmé padding, Loopix cover traffic, "
        "traffic analysis, side-channel leakage, Mutual Information, zero-knowledge relay, bounded async queue.",
        bold_prefix="Keywords: ",
    )

    # =========================================================================
    # 1. INTRODUCTION
    # =========================================================================
    doc.add_heading("1. Introduction", level=1)
    doc.add_heading("1.1 Problem Statement", level=2)
    add_body(
        doc,
        "Upgrading encrypted communication systems to post-quantum cryptography mitigates 'Harvest Now, Decrypt Later' (HNDL) "
        "confidentiality attacks by future quantum computers. Nevertheless, two structural weaknesses persist across modern "
        "networked messaging systems:",
    )
    add_bullet(
        doc,
        "even when payloads are encrypted with NIST FIPS 203 ML-KEM-768 and AES-256-GCM, an honest-but-curious relay or "
        "passive network observer still inspects unencrypted sender-to-recipient headers (exposing the complete social graph), "
        "exact ciphertext byte lengths (distinguishing brief confirmations from code snippets or bulk transfers), and "
        "inter-arrival timing bursts (distinguishing casual conversation from automated heartbeats or incident bursts).",
        bold_prefix="Metadata and traffic-analysis side channels: ",
    )
    add_bullet(
        doc,
        "cryptographic prototypes frequently deploy isolated mitigations—such as basic padding or encryption alone—without "
        "empirically measuring whether an adaptive machine-learning classifier can still fingerprint user behaviour, or "
        "quantifying the resulting privacy-versus-bandwidth/latency trade-off. Equally, active transport attacks (ciphertext "
        "bit flips, header modification, packet replay, and relay pre-key substitution) are seldom verifiable interactively.",
        bold_prefix="Unquantified partial defenses and verification gaps: ",
    )
    add_body(
        doc,
        "MetaShield-PQ addresses both the cryptographic metadata-privacy problem and the empirical side-channel verification "
        "problem within a single zero-knowledge engineering platform.",
    )

    doc.add_heading("1.2 Proposed Solution", level=2)
    add_body(
        doc,
        "MetaShield-PQ is a web-based post-quantum messaging and side-channel evaluation platform consisting of a Python "
        "FastAPI zero-knowledge relay and a React 19 + TypeScript client. Traffic traverses four engineered stages. "
        "(1) Client-side hybrid cryptography executes Ed25519 domain-separated pre-key signing, Hybrid PQXDH key agreement "
        "(3x X25519 + ML-KEM-768), and a rollback-safe Double Ratchet with AES-256-GCM AAD binding, replay protection, "
        "60-digit Safety Numbers, and mid-session PQ re-keying strictly inside browser memory. (2) A composable metadata-privacy "
        "shaper applies Padmé or uniform 4 KB fixed-cell padding, wraps envelopes in a Post-Quantum Sealed Sender outer shell "
        "(sender = null on the wire), and emits cryptographically indistinguishable Poisson decoy chaff packets. "
        "(3) A hardened FastAPI relay decouples fast admission from delivery using a bounded asyncio.Queue (HTTP 429 "
        "back-pressure), 100,000-entry two-key LRU deduplication, 400 ms mix-window batch shuffling, per-recipient locks, "
        "redacted dead-letter queueing, constant-time admin auth, and opt-in active attack hooks. (4) A leakage-free "
        "evaluation suite and four-view operational dashboard expose live wiretap inspection, Config A–E traffic-analysis "
        "ablations, isometric social-graph telemetry, and exportable JSON/CSV audit reports.",
    )
    add_body(
        doc,
        "All side-channel classification metrics in this report come from a controlled, session-grouped synthetic benchmark "
        "(300 sessions, 1,658 messages) and demonstrate the comparative behaviour of composed metadata defenses rather than "
        "empirical leakage on a production WAN. Client private keys reside in volatile browser memory for interactive "
        "demonstration, and single-relay routing cannot conceal recipient sockets from the relay without multi-hop onion mixing.",
        bold_prefix="Scope of the evidence. ",
    )

    # =========================================================================
    # 2. PROJECT OBJECTIVES AND SCOPE
    # =========================================================================
    doc.add_heading("2. Project Objectives and Scope", level=1)
    doc.add_heading("2.1 Objectives", level=2)
    add_body(doc, "The development of MetaShield-PQ is guided by the following objectives:")
    for obj in [
        "Implement standards-compliant Hybrid PQXDH (ML-KEM-768 FIPS 203 + X25519) and Double Ratchet identically in TypeScript (browser client) and Python (reference verification suite).",
        "Guarantee forward secrecy, post-compromise healing (DH ratcheting + on-demand ML-KEM-768 PQ re-keying), atomic state rollback on AES-256-GCM tag failure, strict replay blocking, and local Ed25519 MITM signature detection.",
        "Implement composable metadata-privacy defenses—Padmé padding, 4 KB fixed-cell padding, PQ Sealed Sender (sender = null), Poisson cover traffic, and 400 ms mix-window batching—switchable live across Configs A–E.",
        "Quantify side-channel leakage empirically across Configs A–E via session-grouped Random Forest classifiers, Mutual Information I(Y; Size) and I(Y; Count), relay sender attribution, and Pareto overhead curves.",
        "Harden the relay admission pipeline with bounded async queues, HTTP 429 back-pressure, 100,000-entry two-key LRU deduplication, per-recipient locks, exponential retries, redacted dead-letter storage, and constant-time admin auth.",
        "Deliver a four-view architectural dashboard (Live Studio, Traffic-Analysis Lab, Metadata & Ratchet Graph, Audit Reports) with interactive active attack simulations and JSON/CSV audit exports.",
        "Profile per-stage cryptographic latencies and confirm zero unexplained event loss under sustained and burst queue loads.",
        "Validate all security invariants through automated Python/TypeScript suites, reproducible JSON artifacts, and live browser testing.",
    ]:
        add_bullet(doc, obj)

    doc.add_heading("2.2 Scope", level=2)
    add_body(
        doc,
        "client-side Hybrid PQXDH and Double Ratchet; Padmé and 4 KB fixed-cell padding; PQ Sealed Sender; decoy chaff "
        "generation; zero-knowledge FastAPI REST/WebSocket relay; bounded async queue with HTTP 429 back-pressure and redacted "
        "DLQ; constant-time admin authentication; opt-in Active Attacker Simulator (Bit-Flip, AAD Tamper, Replay, MITM Swap); "
        "5-config session-grouped traffic-analysis ablation suite; per-stage crypto and queue load benchmarks; four-view React 19 "
        "SPA with JSON/CSV exports; Docker/Render/Vercel deployment manifests; and 20 automated tests. ",
        bold_prefix="In scope: ",
    )
    add_body(
        doc,
        "multi-hop decentralized onion mixnets (Tor/Nym across independent administrative domains); post-quantum identity "
        "signatures (ML-DSA FIPS 204—currently Ed25519 signs pre-keys); hardware enclave key storage; durable external brokers "
        "(Kafka/RabbitMQ); multi-node relay clustering; and live enterprise WAN packet captures.",
        bold_prefix="Out of scope: ",
    )

    doc.add_heading("2.3 Existing System and Its Limitations", level=2)
    add_body(
        doc,
        "Leading production messengers such as Signal (PQXDH [2] and Sealed Sender [7]) and Apple iMessage (PQ3) protect "
        "message content against quantum adversaries. However, typical academic and portfolio cryptography projects exhibit "
        "three persistent gaps: (1) reliance on classical static RSA/AES without forward secrecy or post-quantum KEMs; "
        "(2) absence of padding, Sealed Sender, and constant-rate traffic shaping, leaving conversations exposed to trivial "
        "size and timing fingerprinting; and (3) lack of integrated empirical evaluation harnesses or live attack simulators "
        "to verify security claims quantitatively.",
    )

    doc.add_heading("2.4 Proposed System", level=2)
    add_body(
        doc,
        "MetaShield-PQ unifies post-quantum content encryption, composable metadata defenses, hardened relay engineering, and "
        "an empirical evaluation loop in one platform. Rather than asserting privacy qualitatively, it proves via a five-config "
        "ablation study that partial defenses leave adversary accuracy at 79.8%–100.0%, whereas composing uniform 4 KB cells, "
        "PQ Sealed Sender, Poisson cover traffic, and 400 ms mix batching reduces adversary accuracy to 18.9% (matching 20% "
        "random chance) and wire-size Mutual Information to 0.000 bits. Its boundaries—synthetic traffic traces, volatile "
        "in-memory queue, single-relay topology, and browser-memory keys—are documented explicitly.",
    )

    # =========================================================================
    # 3. SYSTEM DESIGN AND METHODOLOGY
    # =========================================================================
    doc.add_heading("3. System Design and Methodology", level=1)
    doc.add_heading("3.1 Proposed System Architecture", level=2)
    add_body(
        doc,
        "Figure 3.1 presents the four-stage architecture of MetaShield-PQ. The browser hosts a React 19 + TypeScript "
        "application that executes all secret cryptographic operations locally inside the client trust boundary. The FastAPI "
        "relay process operates strictly as an untrusted zero-knowledge router: it verifies Ed25519 signatures on uploaded "
        "public pre-key bundles, admits envelopes onto a bounded asyncio.Queue, applies optional 400 ms mix-window batch "
        "shuffling, routes standard or PQ Sealed Sender frames over WebSockets, and streams relay-view telemetry to the Live "
        "Wire Inspector.",
    )
    add_figure(
        doc,
        "fig_3_1_architecture.png",
        "Figure 3.1",
        "System architecture of MetaShield-PQ separating the zero-trust client boundary from the untrusted relay",
        width_in=5.83,
    )
    add_body(
        doc,
        "Three architectural choices merit emphasis. First, all private keys and plaintext stay strictly inside the client "
        "boundary; clients re-verify peer Ed25519 pre-key signatures locally so a compromised relay cannot mount a silent MITM "
        "swap. Second, HTTP admission (~40k–51k EPS) is decoupled from worker routing (~127 EPS) via a bounded asyncio.Queue "
        "with per-recipient locks and explicit HTTP 429 back-pressure. Third, both TypeScript and Python share the exact same "
        "canonical protocol specification (domain-separated signatures, HKDF info labels, AAD string format, and Padmé math).",
    )

    doc.add_heading("3.2 System Components", level=2)
    add_styled_table(
        doc,
        "Table 3.1",
        "Main components and responsibilities of MetaShield-PQ",
        ["Component", "File(s) / Technology", "Responsibility"],
        [
            ["Protocol schemas", "backend/app/models.py (Pydantic v2)", "PreKeyBundleUpload, EncryptedEnvelope, SealedEnvelope, WirePacketEvent, AttackState"],
            ["PKI bundle verifier", "backend/app/verify.py (cryptography)", "Domain-separated Ed25519 signature checks and exact key-length validation (32 B / 1,184 B / 64 B)"],
            ["Key directory DB", "backend/app/database.py (SQLite)", "Persists signed public pre-key bundles and queued offline encrypted envelopes"],
            ["Admin auth & DLQ", "backend/app/security.py", "Constant-time hmac.compare_digest admin key (401/403 fail-closed) and recursive DLQ redaction"],
            ["Bounded async queue", "backend/app/queue.py (asyncio)", "Bounded asyncio.Queue, 100k two-key LRU dedup, HTTP 429 back-pressure, 400 ms mix shuffle, retries"],
            ["Relay hub & attacks", "backend/app/relay.py", "Standard + PQ Sealed Sender WebSocket router, social-graph telemetry, Tamper/Replay/MITM simulator"],
            ["FastAPI server", "backend/app/main.py (Uvicorn)", "REST endpoints, /ws/chat/{user} & /ws/wiretap, CORS, security headers, async lifespan"],
            ["Python ref. crypto", "backend/crypto_suite/protocol.py (kyber-py)", "Reference Hybrid PQXDH (ML-KEM-768 + X25519) + rollback-safe Double Ratchet + Safety Numbers"],
            ["Metadata privacy", "backend/privacy/ (padding, sealed_sender, shaper)", "Padmé / 4 KB fixed-cell padding, PQ Sealed Sender, Defense Configs A–E, Poisson scheduler"],
            ["Evaluation suite", "backend/evaluation/ (scikit-learn, matplotlib)", "5-config session-grouped traffic-analysis ablation, crypto profiler, queue load harness, figure scripts"],
            ["Browser E2EE engine", "frontend/src/crypto/ (@noble/post-quantum, WebCrypto)", "Zero-trust TypeScript PQXDH, Double Ratchet, Padmé, PQ Sealed Sender, chaff & WS client"],
            ["4-View React SPA", "frontend/src/components/ (React 19, Vite 6)", "Live Studio, Traffic-Analysis Lab, Metadata & Ratchet Graph, Audit Reports (JSON/CSV export)"],
        ],
        col_widths_in=[1.35, 2.15, 2.97],
    )

    doc.add_heading("3.3 Project Methodology", level=2)
    add_body(
        doc,
        "MetaShield-PQ was constructed incrementally across layered milestones: (1) core Hybrid PQXDH and Double Ratchet "
        "primitives validated by security property tests in Python and TypeScript; (2) Padmé padding, PQ Sealed Sender, and "
        "Poisson traffic shaping validated for real-vs-chaff indistinguishability; (3) relay hardening (bounded queue, LRU "
        "dedup, HTTP 429 back-pressure, redacted DLQ, constant-time admin auth); (4) leakage-free 5-config adversarial "
        "evaluation; and (5) four-view architectural UI integration with end-to-end live browser verification.",
    )
    add_body(
        doc,
        "The empirical evaluation enforces strict leakage prevention: all 300 synthetic communication sessions (60 per class) "
        "are partitioned 70/30 strictly by session identifier across five random seeds (42, 101, 202, 303, 404) so that no "
        "session appears in both training and test partitions. Every evaluation script writes a reproducible JSON artifact to "
        "data/eval/ together with the dataset SHA-256 digest and configuration metadata.",
    )

    # =========================================================================
    # 4. SYSTEM FEATURES AND APPLICATIONS
    # =========================================================================
    h4 = doc.add_heading("4. System Features and Applications", level=1)
    h4.paragraph_format.page_break_before = True
    doc.add_heading("4.1 Key Features", level=2)
    for feat_b, feat_t in [
        ("Hybrid Post-Quantum Key Agreement (PQXDH): ", "combines 3x X25519 DH exchanges with ML-KEM-768 (NIST FIPS 203) encapsulation via HKDF-SHA256, verified locally with domain-separated Ed25519 signatures and 60-digit Safety Numbers."),
        ("Rollback-Safe Double Ratchet & PQ Re-Key: ", "per-message symmetric KDF erasure (forward secrecy), per-turn X25519 DH ratcheting (PCS), on-demand mid-session ML-KEM-768 re-keying, out-of-order buffering, replay guard, and atomic GCM rollback."),
        ("Live Switchable Metadata Defenses (Configs A–E): ", "switch live between Raw E2EE (A), Padmé (B), PQ Sealed Sender (C), Poisson Chaff + Mix (D), and 4 KB Uniform Sealed + Chaff (E), plus one-click decoy chaff emission."),
        ("Interactive Active Attacker Simulator: ", "trigger real-time Ciphertext Bit-Flip, AAD Header Tamper, Replay Last Packet, and MITM Pre-Key Swap attacks and verify client defenses live."),
        ("Hardened Bounded-Queue Relay: ", "decoupled admission with 100k two-key LRU deduplication, HTTP 429 back-pressure, 400 ms mix-window batching, redacted dead-letter queue, and constant-time admin key authentication."),
        ("Four-View Architectural Dashboard: ", "Live Studio, Traffic-Analysis Lab (ablations & confusion matrices), Metadata & Ratchet Graph (isometric social topology & key schedule), and Audit Reports (JSON/CSV export)."),
    ]:
        add_bullet(doc, feat_t, bold_prefix=feat_b)

    doc.add_heading("4.2 Use-Case Diagram", level=2)
    add_body(
        doc,
        "Four actors interact with MetaShield-PQ (Figure 4.1): communicating users (Alice and Bob) who manage local keys and "
        "encrypted sessions; the security analyst/evaluator who switches defense configs, inspects wiretap telemetry, and "
        "exports audit reports; the relay administrator holding METASHIELD_ADMIN_KEY for privileged dead-letter and queue "
        "operations; and the opt-in active adversary simulator.",
    )
    add_figure(doc, "fig_4_1_use_case.png", "Figure 4.1", "Use-case diagram of MetaShield-PQ", width_in=5.83)

    doc.add_heading("4.3 Sequence Diagram", level=2)
    add_body(
        doc,
        "Figure 4.2 traces the complete lifecycle from Ed25519-signed pre-key registration through local signature "
        "verification, Hybrid PQXDH + PQ Sealed Sender wrapping, bounded relay admission, mix-window shuffling, wiretap "
        "broadcast, and zero-trust client unsealing and Double Ratchet decryption.",
    )
    add_figure(doc, "fig_4_2_sequence.png", "Figure 4.2", "Sequence diagram of registration, PQ Sealed Sender routing, and Double Ratchet decryption", width_in=6.2)

    doc.add_heading("4.4 Activity Diagram", level=2)
    add_body(
        doc,
        "Figure 4.3 contrasts the success and failure branches of (a) relay admission and mix-window routing (schema check, "
        "LRU deduplication, HTTP 429 back-pressure, 400 ms shuffling) and (b) client zero-trust unsealing and Double Ratchet "
        "decryption (outer GCM check, silent chaff discard, replay guard, atomic rollback on InvalidTag).",
    )
    add_figure(doc, "fig_4_3_activity.png", "Figure 4.3", "Activity diagrams: (a) relay admission and mix routing, (b) client unseal and Double Ratchet", width_in=5.85)

    doc.add_heading("4.5 Data-Flow Diagram", level=2)
    add_body(
        doc,
        "Figure 4.4 illustrates the Level-1 data flow. Public pre-key bundles persist in SQLite (D1); inbound envelopes pass "
        "through bounded queue admission and 100k LRU deduplication (D2); live wiretap telemetry and social-graph edges populate "
        "in-memory wire buffers (D3); reproducible evaluation artifacts (D4) feed the analyst dashboard over REST and WebSocket; "
        "and failed worker deliveries are credential-redacted into the dead-letter queue (D5).",
    )
    add_figure(doc, "fig_4_4_dfd.png", "Figure 4.4", "Level-1 data-flow diagram of MetaShield-PQ", width_in=6.15)

    doc.add_heading("4.6 Database Design", level=2)
    add_body(
        doc,
        "MetaShield-PQ persists only public cryptographic pre-key bundles and offline opaque envelopes in SQLite "
        "(metashield_relay.db). All operational queue structures, LRU caches, and wiretap telemetry live in process memory "
        "(explicitly reporting is_durable = False) and are validated via Pydantic v2 models and Python dataclasses (Figure 4.5).",
    )
    add_figure(doc, "fig_4_5_data_model.png", "Figure 4.5", "Data model of SQLite public key store and in-memory relay entities", width_in=6.05)

    doc.add_heading("4.7 API Design", level=2)
    add_styled_table(
        doc,
        "Table 4.1",
        "REST and WebSocket API endpoints (from backend/app/main.py)",
        ["Method", "Route", "Auth", "Purpose"],
        [
            ["GET", "/health, /api/health", "None", "Liveness, active defense config, online users, queue depth"],
            ["POST", "/api/users/register", "None", "Verify domain-separated Ed25519 signatures and persist public bundle"],
            ["GET", "/api/users, /api/users/{u}/bundle", "None", "List users; fetch signed bundle (applies MITM swap hook if armed)"],
            ["GET/POST", "/api/privacy/config", "None", "Query or switch active Defense Config (A–E) and relay mix window"],
            ["GET", "/api/privacy/telemetry", "None", "Live social-graph edges, sealed/unsealed counts, Shannon size entropy"],
            ["POST", "/api/relay/enqueue", "None", "Async bounded-queue admission (LRU dedup; HTTP 429 when saturated)"],
            ["GET", "/api/relay/queue/metrics", "None", "Queue depth, accounting counts, unexplained loss, p50/p95 latency"],
            ["GET", "/api/admin/dead-letter", "Admin key", "Inspect credential-redacted dead-letter items (401/403 fail-closed)"],
            ["POST", "/api/admin/queue/reset", "Admin key", "Reset queue metrics, LRU dedup cache, and dead-letter store"],
            ["GET/POST", "/api/wiretap/events, /clear", "None", "Retrieve or clear server-observed wiretap event buffer"],
            ["GET/POST", "/api/attacks/state, /arm, /replay", "None", "Inspect or trigger Bit-Flip, AAD Tamper, MITM Swap, and Replay attacks"],
            ["GET", "/api/evaluation/report", "None", "Serve reproducible ablation, latency, and queue-load JSON artifacts"],
            ["WS", "/ws/chat/{username}", "None", "Real-time standard and PQ Sealed Sender encrypted envelope relay"],
            ["WS", "/ws/wiretap", "None", "Live telemetry stream: snapshot, wire_event, attack_state, privacy_config"],
        ],
        col_widths_in=[0.75, 2.05, 0.78, 2.89],
    )

    # =========================================================================
    # 5. CRYPTOGRAPHIC AND METADATA-PRIVACY DESIGN
    # =========================================================================
    h5 = doc.add_heading("5. Cryptographic and Metadata-Privacy Design", level=1)
    h5.paragraph_format.page_break_before = True
    doc.add_heading("5.1 Hybrid PQXDH Key Agreement & Domain-Separated Signatures", level=2)
    add_body(
        doc,
        "Each user generates a long-term Ed25519 signing keypair (IK_sign), an X25519 identity DH keypair (IK_dh), an X25519 "
        "signed pre-key (SPK_dh), and an ML-KEM-768 (NIST FIPS 203 [1]) encapsulation keypair (SPK_pq: 1,184 B public, 2,400 B "
        "secret). All three pre-keys are signed with explicit domain separation prefixes (AegisPQ-v1-IK-DH:, AegisPQ-v1-SPK-DH:, "
        "AegisPQ-v1-SPK-PQ:) to prevent cross-key signature replay. Before trusting any downloaded bundle, the initiator verifies "
        "all three Ed25519 signatures locally and derives the hybrid root key via HKDF-SHA256 [8]:",
    )
    add_equation(doc, "IKM = DH(IK_A, SPK_B) || DH(EK_A, IK_B) || DH(EK_A, SPK_B) || SS_MLKEM768", "1")
    add_equation(doc, "RK_0 = HKDF-SHA256(salt=0^32, ikm=IKM, info='AegisPQ-v1-PQXDH-RK', L=32)", "2")

    doc.add_heading("5.2 Double Ratchet, On-Demand PQ Re-Keying & Rollback-Safe AEAD", level=2)
    add_body(
        doc,
        "Following Signal's Double Ratchet [3], each message advances a symmetric HMAC-SHA256/HKDF-SHA256 chain to derive a "
        "single-use 32-byte AES-256 key and 12-byte GCM nonce, erasing the previous key immediately (forward secrecy). Every "
        "turn reversal performs an ephemeral X25519 DH ratchet step (post-compromise security). Additionally, users may trigger "
        "an on-demand ML-KEM-768 PQ Re-Key mid-session, mixing a fresh 32-byte post-quantum shared secret into the Root Key "
        "(at turn boundaries) or active Chain Key (mid-burst). Plaintext is encrypted under AES-256-GCM [9] with canonical "
        "Associated Data (AAD) binding session_id, sender, recipient, envelope_type, dh_pub, prev_chain_len, msg_num, "
        "pq_rekey_pub, and SHA-256(pq_ciphertext). Mutable ratchet state is snapshotted before decryption and rolled back "
        "atomically on InvalidTag so tampered packets cannot desynchronize an active session.",
    )

    doc.add_heading("5.3 Metadata-Privacy Layers (Padmé, PQ Sealed Sender & Poisson Chaff)", level=2)
    add_body(
        doc,
        "Figure 5.1 illustrates the four-layer pipeline combining content cryptography with metadata-privacy shaping. "
        "Padmé padding [4] rounds length L using E = floor(log2 L), S = floor(log2 E) + 1, and bit-mask (1 << (E - S)) - 1, "
        "bounding bandwidth overhead to <=12% while leaking at most O(log log L) bits. Under Config E, Fixed-Cell mode pads "
        "every inner envelope to uniform 4,096-byte multiples. PQ Sealed Sender wraps the inner envelope (or is_chaff: true) "
        "inside an outer AES-256-GCM shell keyed by X25519(EK_seal, SPK_dh_B) || ML-KEM-768(SPK_pq_B), setting sender = None "
        "on the wire. Finally, Loopix-inspired Poisson shaping [5] on an Exp(1.25 Hz) cover-traffic schedule (800 ms mean "
        "inter-arrival time) with 4 KB PQ Sealed decoy chaff is implemented both in the Python evaluation engine "
        "(backend/privacy/shaper.py, traffic_benchmark.py) and live in the React 01 Live Studio via the Auto Chaff (1.25 Hz) "
        "exponential scheduler (samplePoissonDelayMs in frontend/src/crypto/privacy.ts) alongside the manual Emit Decoy Chaff "
        "control and the relay's live 400 ms mix-window batch shuffler (BoundedRelayQueue):",
    )
    add_equation(doc, "K_seal || N_seal = HKDF-SHA256(0^32, DH(EK_seal, SPK_dh) || SS_MLKEM768, 'MetaShield-v1-PQ-SEALED-SENDER', 44)", "3")
    add_figure(doc, "fig_5_1_crypto_pipeline.png", "Figure 5.1", "Four-layer Hybrid PQXDH, Double Ratchet, AEAD/Padmé, and PQ Sealed Sender pipeline", width_in=6.2)

    add_styled_table(
        doc,
        "Table 5.1",
        "Five progressive privacy defense configurations (Configs A–E)",
        ["Config", "Padding", "PQ Sealed Sender", "Poisson Chaff", "Mix Window", "Primary Threat Mitigated"],
        [
            ["A: Raw E2EE", "None", "No", "No", "0 ms", "Baseline quantum-safe confidentiality only"],
            ["B: +Padmé", "Padmé (>=128 B)", "No", "No", "0 ms", "Exact plaintext length leakage (<=12% overhead)"],
            ["C: +Sealed", "Padmé (>=1024 B)", "Yes (sender=null)", "No", "0 ms", "Relay social-graph & sender attribution"],
            ["D: +Chaff/Mix", "Padmé (>=128 B)", "No", "Yes (1.25 Hz)", "400 ms", "Inter-arrival timing & burst-rate fingerprinting"],
            ["E: Full Stack", "4 KB Fixed-Cell", "Yes (sender=null)", "Yes (1.25 Hz)", "400 ms", "Combined length, identity, and timing side channels"],
        ],
        col_widths_in=[0.95, 1.05, 1.15, 0.90, 0.72, 1.70],
    )

    add_styled_table(
        doc,
        "Table 5.2",
        "Cryptographic primitives and artifact sizes in MetaShield-PQ v2.0.0",
        ["Layer", "Algorithm / Standard", "Artifact Size", "Role"],
        [
            ["Identity signing", "Ed25519", "32 B pub / 64 B sig", "Authenticates IK_dh, SPK_dh, and SPK_pq bundles"],
            ["Classical DH", "X25519", "32 B pub / 32 B SS", "PQXDH classical component, DH Ratchet, Sealed Sender"],
            ["Post-Quantum KEM", "ML-KEM-768 (NIST FIPS 203)", "1,184 B pub / 1,088 B CT", "HNDL-resistant handshake, PQ re-key, Sealed Sender"],
            ["Key derivation", "HKDF-SHA256 / HMAC-SHA256", "32 B keys / 12 B nonces", "Root keys, chain keys, single-use AEAD message keys"],
            ["Authenticated enc.", "AES-256-GCM", "32 B key / 16 B tag", "Plaintext + canonical AAD integrity & confidentiality"],
            ["Safety Numbers", "SHA-256 (sorted IK_sign)", "60 numeric digits", "Out-of-band MITM identity verification"],
        ],
        col_widths_in=[1.15, 1.65, 1.45, 2.22],
    )

    doc.add_heading("5.4 Hashing and Integrity", level=2)
    add_body(
        doc,
        "SHA-256 provides four distinct integrity guarantees across MetaShield-PQ: (1) deterministic 60-digit Safety Numbers "
        "derived over lexicographically sorted Ed25519 identity public keys; (2) cryptographic binding of ML-KEM-768 "
        "ciphertexts into AES-256-GCM AAD; (3) two-key LRU deduplication fingerprints on relay admission; and (4) reproducible "
        "verification digests for the benchmark dataset (e5d97a05…a86b34d) and all three JSON evaluation artifacts (Appendix B).",
    )

    doc.add_heading("5.5 Authentication and Access Control", level=2)
    add_body(
        doc,
        "Privileged relay routes (/api/admin/dead-letter and /api/admin/queue/reset) require METASHIELD_ADMIN_KEY supplied "
        "via X-MetaShield-Admin-Key or Authorization: Bearer and verified using hmac.compare_digest in constant time. Invalid "
        "keys return HTTP 401; in production or staging (or when METASHIELD_REQUIRE_ADMIN_AUTH=1), an unconfigured key fails "
        "closed with HTTP 403. Failed payloads written to the dead-letter queue are scrubbed recursively by redact_sensitive_payload "
        "to mask credential-like fields (password, token, secret, api_key, private_key, cookie, authorization) as [REDACTED]. "
        "HTTP responses carry X-Content-Type-Options: nosniff, X-Frame-Options: DENY, Referrer-Policy: no-referrer, and "
        "X-Zero-Knowledge-Relay: true.",
    )

    doc.add_heading("5.6 Side-Channel Evaluation & Social-Graph Telemetry", level=2)
    add_body(
        doc,
        "The relay continuously computes live observable metadata statistics (/api/privacy/telemetry): counts of sealed versus "
        "unsealed envelopes, sender exposure rate, unique observed wire sizes, Shannon size entropy H(Size), and the relay's "
        "reconstructed social graph (explicit Alice -> Bob edges under Configs A/B/D versus opaque SEALED_ANONYMOUS -> Bob "
        "edges under Configs C/E). Offline, evaluation/traffic_benchmark.py extracts a 14-dimensional wire-only feature vector "
        "(packet count, size statistics, inter-arrival timing statistics, burstiness CV, rate) and evaluates a 200-tree Random "
        "Forest adversary [6] alongside empirical Mutual Information I(Class; WireSize) and I(Class; PacketCount).",
    )

    # =========================================================================
    # 6. IMPLEMENTATION
    # =========================================================================
    doc.add_heading("6. Implementation", level=1)
    doc.add_heading("6.1 Frontend Implementation", level=2)
    add_body(
        doc,
        "The client is a React 19 + TypeScript single-page application bundled with Vite 6 (115.9 KB gzipped JS, 5.0 KB CSS). "
        "It uses @noble/post-quantum (FIPS 203 ML-KEM-768), @noble/curves (Ed25519/X25519), @noble/hashes (HKDF/HMAC/SHA-256), "
        "and browser Web Crypto (crypto.subtle AES-256-GCM). Styled in a sharp 0px architectural HUD with an etched isometric "
        "drafting grid, a top-left 3-axis PQ logo box, a stepped 7-column NAV curtain overlay, and four operational views: "
        "(01) Live Studio (Dual Alice/Bob or Single-User multi-tab + Wire Inspector + Active Attack Bar), (02) Traffic-Analysis "
        "Lab (concentric hexagonal seam cutout config stepper, 5-config ablation table, confusion matrices), (03) Metadata & "
        "Ratchet Graph (isometric tower topology, micro-bar size histogram, Double Ratchet timeline), and (04) Audit Reports "
        "(latency matrix, queue accounting, JSON/CSV downloads).",
    )

    doc.add_heading("6.2 Backend Implementation", level=2)
    add_body(
        doc,
        "backend/app/main.py constructs the FastAPI service via create_app(), allowing tests to inject isolated in-memory "
        "SQLite databases and small bounded queues. Lifespan hooks start and gracefully drain BoundedRelayQueue workers "
        "(METASHIELD_QUEUE_MAX_SIZE=1000, METASHIELD_QUEUE_WORKERS=2). WebSockets handle /ws/chat/{username} (standard and "
        "PQ Sealed Sender frames) and /ws/wiretap (snapshot + incremental event/telemetry broadcast).",
    )

    doc.add_heading("6.3 Cryptographic & Routing Pipeline Implementation", level=2)
    add_code_block(
        doc,
        "Client Send -> Hybrid PQXDH / Double Ratchet (HKDF-SHA256 + AES-256-GCM + AAD)\n"
        "            -> Padme / 4 KB Fixed-Cell Padding -> PQ Sealed Sender (X25519 + ML-KEM-768, sender=null)\n"
        "Relay Admit -> Pydantic Validation -> 100k Two-Key LRU Dedup -> Bounded asyncio.Queue (HTTP 429)\n"
        "            -> 400 ms Mix-Window Shuffle (Config D/E) -> Per-Recipient Lock -> WS Forward + Wiretap\n"
        "Client Recv -> Unseal PQ Shell (Drop if Chaff) -> Replay Guard -> Snapshot State -> AES-GCM Decrypt\n"
        "            -> Atomic Rollback on InvalidTag | Erase Msg Key & Render Plaintext on Valid Tag",
    )

    doc.add_heading("6.4 Data and Artifact Storage", level=2)
    add_body(
        doc,
        "Public pre-key bundles and offline queued envelopes persist in SQLite (backend/metashield_relay.db). Reproducible "
        "evaluation artifacts are stored in data/eval/ (ablation_report.json, performance_benchmarks.json, queue_load_report.json) "
        "and served live via /api/evaluation/report. Queue buffers, LRU caches, and wiretap rings live in volatile process memory.",
    )

    doc.add_heading("6.5 Authentication and Administrative Access", level=2)
    add_body(
        doc,
        "Administrative controls follow Section 5.5 via METASHIELD_ADMIN_KEY, METASHIELD_ENV, and METASHIELD_REQUIRE_ADMIN_AUTH. "
        "User registration validates all three Ed25519 signatures at the relay and independently on every initiating client.",
    )

    doc.add_heading("6.6 Deployment and Runtime Configuration", level=2)
    add_body(
        doc,
        "Figure 6.1 shows the implemented local and cloud deployment topology. Locally, Vite 6 serves the React 19 SPA on "
        "127.0.0.1:5173 and proxies /api/* and /ws/* (frontend/vite.config.ts) to Uvicorn on 127.0.0.1:8010. For containerized "
        "and GitHub-connected cloud deployment, the repository ships backend/Dockerfile (non-root user, HEALTHCHECK /api/health), "
        "frontend/Dockerfile + frontend/nginx.conf, docker-compose.yml, render.yaml (Render backend blueprint with auto-generated "
        "METASHIELD_ADMIN_KEY), and frontend/vercel.json (SPA rewrite and security headers), wired via VITE_API_BASE / "
        "VITE_WS_BASE and backend METASHIELD_CORS_ORIGINS.",
    )
    add_figure(doc, "fig_6_1_deployment.png", "Figure 6.1", "Deployment and runtime topology of MetaShield-PQ (Local Vite/Uvicorn + Docker, Vercel, and Render manifests)", width_in=6.1)

    # =========================================================================
    # 7. TESTING AND VALIDATION
    # =========================================================================
    doc.add_heading("7. Testing and Validation", level=1)
    doc.add_heading("7.1 Testing Objectives", level=2)
    add_body(
        doc,
        "Verification covers cryptographic correctness across Python and TypeScript, metadata-privacy indistinguishability "
        "(Padmé, PQ Sealed Sender, chaff), active-attack rejection (Tamper, AAD, Replay, MITM), bounded-queue accounting and "
        "back-pressure, constant-time admin auth, dead-letter redaction, leakage-free evaluation reproducibility, and live "
        "4-view browser usability. All runs were executed on Windows 11 (Python 3.14.5, FastAPI 0.165.2, cryptography 51.0.1, "
        "kyber-py 1.2.0, scikit-learn 1.9.1, Node.js 24.15.0, Vitest 3.2.7, Vite 6.4.6).",
    )
    add_styled_table(
        doc,
        "Table 7.1",
        "Verification and benchmark execution runs",
        ["Run", "Configuration / Command", "Result", "Duration"],
        [
            ["1", "Backend suite (PYTHONPATH=. pytest -v)", "14 passed, 0 failed", "0.95 s"],
            ["2", "Frontend crypto & Poisson suite (npm test / Vitest)", "6 passed, 0 failed", "1.29 s"],
            ["3", "Frontend TypeScript & Vite build (npm run build)", "Build succeeded (0 errors)", "2.13 s"],
            ["4", "5-Config Traffic-Analysis Ablation (evaluation.traffic_benchmark)", "300 sessions, 5 seeds complete", "~6 s"],
            ["5", "Crypto Latency & Queue Load Suite (evaluation.performance_suite)", "0 unexplained loss across 4 loads", "~9 s"],
            ["6", "Live Browser Functional & Auto-Chaff Audit (127.0.0.1:5173)", "11/11 flows PASS, 0 console errors", "Live"],
        ],
        col_widths_in=[0.45, 3.10, 2.15, 0.77],
    )

    doc.add_heading("7.2 Functional Testing", level=2)
    add_styled_table(
        doc,
        "Table 7.2",
        "Automated test suites across backend and frontend",
        ["Suite", "Tests", "Command", "Duration", "Result"],
        [
            ["Backend (Python pytest)", "14", "PYTHONPATH=. pytest -v", "0.95 s", "14 pass, 0 fail"],
            ["Frontend (TypeScript Vitest)", "6", "npm test", "1.29 s", "6 pass, 0 fail"],
            ["Live Browser E2E + Auto-Chaff Audit", "11", "Automated browser inspection (4 views + 1.25 Hz chaff)", "Live", "11/11 pass, 0 console errors"],
            ["Total Verified Checks", "31", "—", "—", "31/31 pass"],
        ],
        col_widths_in=[1.65, 0.55, 2.05, 0.75, 1.47],
    )

    doc.add_heading("7.3 Security and Robustness Testing", level=2)
    add_styled_table(
        doc,
        "Table 7.3",
        "Security and robustness verification matrix",
        ["ID", "Objective and Input", "Observed Behaviour", "Status"],
        [
            ["S01", "Hybrid PQXDH + bidirectional Double Ratchet + out-of-order burst", "Python & TypeScript decrypt out-of-order bursts; 60-digit Safety Numbers match identically", "Pass"],
            ["S02", "Mid-session ML-KEM-768 PQ Re-Key (turn boundary & mid-burst)", "Root/Chain keys rotate with 1,088 B ML-KEM CT; subsequent messages decrypt cleanly", "Pass"],
            ["S03", "Ciphertext 1-bit flip & AAD msg_num tamper in transit", "AES-256-GCM rejects packet; ratchet rolls back atomically; next genuine msg decrypts", "Pass"],
            ["S04", "Replay attack on previously decrypted envelope", "Double Ratchet seen_messages raises ReplayAttackError immediately", "Pass"],
            ["S05", "Compromised relay MITM ML-KEM-768 public-key swap", "Local Ed25519 check raises SignatureVerificationError before encapsulation", "Pass"],
            ["S06", "PQ Sealed Sender real vs. decoy chaff indistinguishability", "sender=None; identical 7,216–7,217 B cell; chaff silently dropped; tampered shell rejected", "Pass"],
            ["S07", "Admin routes without key / with invalid key in production", "HTTP 403 fail-closed when unconfigured; HTTP 401 on mismatch; HTTP 200 on valid key", "Pass"],
            ["S08", "Dead-letter payload credential scrubbing", "Recursive scrubber masks api_key, private_key, auth_token -> [REDACTED]", "Pass"],
            ["S09", "Sustained-load burst (1,049 streamed into 500-slot queue)", "500 completed, 49 LRU duplicates, 500 HTTP 429 rejected; 0 unexplained loss", "Pass"],
            ["S10", "Session-grouped split leakage check across 5 seeds", "Zero session overlap between 210 train and 90 held-out test sessions per seed", "Pass"],
        ],
        col_widths_in=[0.42, 2.18, 3.22, 0.65],
    )

    doc.add_heading("7.4 Test Results", level=2)
    add_body(
        doc,
        "All 20 automated unit/integration tests (14 backend, 6 frontend) pass cleanly in under 2.5 seconds, the TypeScript "
        "production build compiles with zero errors, and all 10 live interactive browser workflows (Reset Keys, Configs A/B/E, "
        "PQ Re-Key, matching Safety Numbers, decoy chaff, all 4 active attacks + post-tamper rollback, Wire Inspector JSON "
        "expansion, Single/Dual mode, stepped NAV curtain, and JSON/CSV exports) passed with zero browser console errors.",
    )

    # =========================================================================
    # 8. RESULTS AND DISCUSSION
    # =========================================================================
    doc.add_heading("8. Results and Discussion", level=1)
    doc.add_heading("8.1 Implemented Functionality", level=2)
    add_body(
        doc,
        "All core cryptographic primitives, metadata-privacy defenses (Configs A–E), bounded-queue reliability controls, "
        "active attack hooks, empirical evaluation scripts, and four operational UI views are implemented and verified. "
        "Evaluation on live WAN packet captures, multi-hop onion mixing, and ML-DSA post-quantum identity signatures remain "
        "explicitly outside the current release scope.",
    )

    doc.add_heading("8.2 Testing Outcomes", level=2)
    add_body(
        doc,
        f"Benchmark. The scenario-grouped benchmark (dataset_sha256: {ablation['dataset_sha256'][:16]}…) consists of "
        f"{ablation['num_sessions']} independent sessions ({ablation['sessions_per_class']} per class across short_ack, "
        f"casual_chat, urgent_incident_burst, code_snippet_share, and periodic_heartbeat; {ablation['total_real_messages']:,} "
        f"real messages) observed over a 14-second window. For each defense configuration, a 200-tree Random Forest adversary "
        f"receives strictly 14 wire-observable metadata features with zero plaintext access. Table 8.1 and Figures 8.1–8.3 "
        f"present the comparative results.",
    )

    add_styled_table(
        doc,
        "Table 8.1",
        "Five-configuration adversarial traffic-analysis ablation results (5-seed mean ± std; random floor = 20.0%)",
        ["Configuration", "Adv. Acc (5-seed)", "Macro F1", "Sender Attr.", "MI(Size)", "MI(Count)", "Avg Wire/Sess", "BW Mult.", "Latency"],
        [
            [
                ablation["configs"][cid]["short_label"],
                f"{ablation['configs'][cid]['five_seed_mean_accuracy']*100:.1f}% ± {ablation['configs'][cid]['five_seed_std_accuracy']*100:.1f}%",
                f"{ablation['configs'][cid]['five_seed_mean_macro_f1']:.4f}",
                f"{ablation['configs'][cid]['sender_attribution_rate']*100:.0f}%",
                f"{ablation['configs'][cid]['mi_size_bits']:.4f} b",
                f"{ablation['configs'][cid]['mi_packet_count_bits']:.4f} b",
                f"{ablation['configs'][cid]['avg_wire_bytes_per_session']:,.0f} B",
                f"{ablation['configs'][cid]['bandwidth_overhead_x']:.2f}x",
                f"+{ablation['configs'][cid]['mean_added_latency_ms']:.1f} ms",
            ]
            for cid in ("A", "B", "C", "D", "E")
        ],
        col_widths_in=[0.95, 1.00, 0.62, 0.62, 0.68, 0.68, 0.72, 0.55, 0.65],
    )

    add_figure(doc, "fig_8_1_confusion_matrices.png", "Figure 8.1", "Held-out confusion matrices (90 sessions): Config A (100.0% adversary accuracy) vs. Config E (15.6% held-out / 18.9% 5-seed mean)", width_in=6.25)
    add_figure(doc, "fig_8_2_ablation_comparison.png", "Figure 8.2", "Adversary accuracy, Macro F1, relay sender attribution, and Mutual Information across Configs A–E", width_in=6.25)
    add_figure(doc, "fig_8_3_per_class_leakage.png", "Figure 8.3", "Adversary per-class recall by activity archetype under Config A versus Config E", width_in=5.9)

    add_styled_table(
        doc,
        "Table 8.2",
        "Held-out per-class adversary recall (90 sessions, 18 per class): Config A vs. Config D vs. Config E",
        ["Activity Class", "Config A (Raw E2EE)", "Config D (+Chaff/Mix)", "Config E (Full Stack)", "Ideal Random Floor"],
        [
            [
                cls,
                f"{cfgA['heldout_per_class_recall'][cls]*100:.1f}%",
                f"{cfgD['heldout_per_class_recall'][cls]*100:.1f}%",
                f"{cfgE['heldout_per_class_recall'][cls]*100:.1f}%",
                "20.0%",
            ]
            for cls in ablation["activity_classes"]
        ],
        col_widths_in=[1.65, 1.25, 1.25, 1.25, 1.07],
    )

    add_body(
        doc,
        "The empirical takeaway is unambiguous: partial metadata defenses fail against an adaptive classifier. Padmé alone "
        "(Config B) adds just 1.07x bandwidth and reduces MI(Size) from 2.3019 to 1.8083 bits, yet leaves adversary accuracy "
        "at 100.0% because timing and packet counts remain intact. PQ Sealed Sender (Config C) eliminates direct sender "
        "attribution (100% -> 20% random guess across 5 peers) but leaves activity classification at 100.0%. Poisson chaff + "
        "400 ms mix batching without uniform cells (Config D) reduces MI(Count) from 1.5880 to 0.2555 bits and drops short_ack "
        "and periodic_heartbeat recall to 61.1%, yet Padmé bucket differences still yield 79.8% overall accuracy. Only Config E "
        "(4 KB uniform cells + PQ Sealed Sender + Poisson chaff + 400 ms mix batching) collapses accuracy to 18.89% ± 5.07% and "
        "eliminates wire-size Mutual Information (0.0000 bits), quantifying the privacy-cost trade-off at 33.16x bandwidth and "
        "+1,348.1 ms mean delay.",
    )

    add_body(
        doc,
        "Cryptographic Performance. Table 8.3 and Figure 8.4 profile per-stage cryptographic latencies over 30 runs. "
        "ML-KEM-768 operations (2.12–4.00 ms in pure-Python kyber-py) dominate session setup and PQ Sealed Sender sealing "
        "(3.04–4.16 ms), whereas steady-state Double Ratchet encryption + decryption completes in 0.025 ms (421 B JSON envelope).",
    )
    add_styled_table(
        doc,
        "Table 8.3",
        "Per-stage cryptographic latency profile (30 iterations, Python reference implementation)",
        ["Cryptographic Primitive / Stage", "Median (ms)", "Mean (ms)", "p95 (ms)", "Wire / Key Artifact Size"],
        [
            ["Padmé pad + unpad (180 B)", f"{bench['stages']['padme_pad_unpad']['median_ms']:.4f}", f"{bench['stages']['padme_pad_unpad']['mean_ms']:.4f}", f"{bench['stages']['padme_pad_unpad']['p95_ms']:.4f}", "<=1.12x payload"],
            ["Classical X25519 DH exchange", f"{bench['stages']['x25519_exchange']['median_ms']:.4f}", f"{bench['stages']['x25519_exchange']['mean_ms']:.4f}", f"{bench['stages']['x25519_exchange']['p95_ms']:.4f}", "32 B pubkey"],
            ["Double Ratchet round-trip", f"{bench['stages']['double_ratchet_roundtrip']['median_ms']:.4f}", f"{bench['stages']['double_ratchet_roundtrip']['mean_ms']:.4f}", f"{bench['stages']['double_ratchet_roundtrip']['p95_ms']:.4f}", f"{bench['sizes_bytes']['steady_state_ratchet_json']} B JSON"],
            ["Ed25519 signature verification", f"{bench['stages']['ed25519_sign_verify']['median_ms']:.4f}", f"{bench['stages']['ed25519_sign_verify']['mean_ms']:.4f}", f"{bench['stages']['ed25519_sign_verify']['p95_ms']:.4f}", "32 B pub / 64 B sig"],
            ["ML-KEM-768 KeyGen (FIPS 203)", f"{bench['stages']['mlkem768_keygen']['median_ms']:.4f}", f"{bench['stages']['mlkem768_keygen']['mean_ms']:.4f}", f"{bench['stages']['mlkem768_keygen']['p95_ms']:.4f}", "1,184 B pubkey"],
            ["ML-KEM-768 Encapsulate", f"{bench['stages']['mlkem768_encaps']['median_ms']:.4f}", f"{bench['stages']['mlkem768_encaps']['mean_ms']:.4f}", f"{bench['stages']['mlkem768_encaps']['p95_ms']:.4f}", "1,088 B ciphertext"],
            ["PQ Sealed Sender seal (4 KB)", f"{bench['stages']['pq_sealed_sender_seal']['median_ms']:.4f}", f"{bench['stages']['pq_sealed_sender_seal']['mean_ms']:.4f}", f"{bench['stages']['pq_sealed_sender_seal']['p95_ms']:.4f}", f"{bench['sizes_bytes']['pq_sealed_sender_4kb_json']:,} B JSON"],
            ["Hybrid PQXDH session initiate", f"{bench['stages']['pqxdh_initiate']['median_ms']:.4f}", f"{bench['stages']['pqxdh_initiate']['mean_ms']:.4f}", f"{bench['stages']['pqxdh_initiate']['p95_ms']:.4f}", f"{bench['sizes_bytes']['pqxdh_initial_envelope_json']:,} B initial JSON"],
            ["ML-KEM-768 Decapsulate", f"{bench['stages']['mlkem768_decaps']['median_ms']:.4f}", f"{bench['stages']['mlkem768_decaps']['mean_ms']:.4f}", f"{bench['stages']['mlkem768_decaps']['p95_ms']:.4f}", "32 B shared secret"],
            ["PQ Sealed Sender unseal (4 KB)", f"{bench['stages']['pq_sealed_sender_unseal']['median_ms']:.4f}", f"{bench['stages']['pq_sealed_sender_unseal']['mean_ms']:.4f}", f"{bench['stages']['pq_sealed_sender_unseal']['p95_ms']:.4f}", f"{bench['sizes_bytes']['pq_sealed_sender_4kb_json']:,} B JSON"],
        ],
        col_widths_in=[2.15, 0.90, 0.90, 0.90, 1.62],
    )
    add_figure(doc, "fig_8_4_pareto_and_latency.png", "Figure 8.4", "Privacy-vs-bandwidth Pareto frontier (Configs A–E) and per-stage cryptographic latency profile", width_in=6.25)

    add_body(
        doc,
        "Queue Reliability. Table 8.4 and Figure 8.5 report sustained-load and burst accounting across the 500-slot bounded "
        "queue (2 async workers, REJECT / HTTP 429 policy, ~5% duplicate injection). Admission sustained 39,566 to 50,958 EPS "
        "while completed delivery held ~127.5 EPS with peak memory under 0.75 MB. Every streamed envelope reached a verified "
        "terminal state with zero unexplained loss in every run.",
    )
    add_styled_table(
        doc,
        "Table 8.4",
        "Sustained-load bounded queue accounting (capacity = 500, 2 workers, REJECT / HTTP 429)",
        ["Workload", "Streamed", "Accepted", "Completed", "LRU Dup", "429 Rej", "Loss", "Admit EPS", "Comp. EPS", "Peak Mem"],
        [
            [
                r["workload_label"],
                str(r["streamed"]),
                str(r["accepted"]),
                str(r["completed"]),
                str(r["duplicates"]),
                str(r["rejected_429"]),
                str(r["unexplained_loss"]),
                f"{r['admission_eps']:,.0f}",
                f"{r['completed_eps']:.1f}",
                f"{r['peak_memory_mb']:.2f} MB",
            ]
            for r in qload["runs"]
        ],
        col_widths_in=[0.88, 0.62, 0.60, 0.65, 0.55, 0.55, 0.42, 0.78, 0.72, 0.70],
    )
    add_figure(doc, "fig_8_5_queue_accounting.png", "Figure 8.5", "Sustained-load bounded queue accounting confirming zero unexplained loss across all workloads", width_in=5.8)

    doc.add_heading("8.3 Security Observations", level=2)
    add_styled_table(
        doc,
        "Table 8.5",
        "Verified security properties versus explicit non-goals",
        ["Property", "Verified Behaviour", "Verdict"],
        [
            ["Post-quantum confidentiality (HNDL)", "Hybrid ML-KEM-768 (FIPS 203) + X25519 PQXDH & mid-session PQ re-keying", "Provided"],
            ["Forward secrecy & post-compromise healing", "Per-message KDF erasure + per-turn X25519 DH ratchet + atomic GCM rollback", "Provided"],
            ["Tamper, AAD, Replay & MITM rejection", "100% defeated in unit tests, API tests, and live browser active-attacker audit", "Provided"],
            ["Metadata & side-channel defense (Config E)", "Adversary acc 100% -> 18.9%; MI(Size) 2.30 -> 0.00 b; sender attr 100% -> 20%", "Provided"],
            ["Zero silent event loss under overload", "0 unexplained loss across 4 load runs; explicit HTTP 429 & 100k LRU dedup", "Provided"],
            ["Admin auth & DLQ credential redaction", "Constant-time HMAC (401/403 fail-closed); recursive secret masking", "Provided"],
            ["Multi-hop onion mixnet anonymity", "Single-relay topology observes recipient & client network socket", "Not provided"],
            ["Post-quantum identity signatures", "Pre-keys authenticated with classical Ed25519 (ML-DSA-65 planned)", "Not provided"],
            ["Durable crash-safe relay queue", "In-memory asyncio.Queue (is_durable = False); graceful drain on shutdown only", "Not provided"],
        ],
        col_widths_in=[1.85, 3.65, 0.97],
    )

    doc.add_heading("8.4 Limitations", level=2)
    add_body(
        doc,
        "All side-channel accuracy numbers come from a controlled 300-session synthetic benchmark rather than live WAN "
        "captures; real traffic exhibits richer multimodal burst structures and variable connection churn. Achieving Config E's "
        "near-random anonymity (18.9%) incurs 33.16x wire bandwidth and +1,348 ms mean shaping delay. Single-relay Sealed "
        "Sender conceals sender identities from the relay but still exposes recipient identities and client IP sockets. Full "
        "limitations are catalogued in Table 9.2.",
    )

    # =========================================================================
    # 9. SECURITY ANALYSIS AND FUTURE SCOPE
    # =========================================================================
    doc.add_heading("9. Security Analysis and Future Scope", level=1)
    doc.add_heading("9.1 Security Analysis", level=2)
    add_styled_table(
        doc,
        "Table 9.1",
        "Threat analysis: existing mitigations and recommended next-stage hardening",
        ["Threat", "Implemented Mitigation", "Gap / Recommendation"],
        [
            ["Quantum HNDL decryption", "Hybrid ML-KEM-768 + X25519 PQXDH & mid-session PQ re-key", "Dual-sign pre-keys with ML-DSA-65 (FIPS 204)"],
            ["Ciphertext / AAD header tamper", "128-bit AES-256-GCM over canonical AAD + atomic rollback", "—"],
            ["Packet replay attack", "Double Ratchet seen_messages set + per-message key erasure", "Persist replay window across reloads in encrypted IndexedDB"],
            ["Compromised relay MITM key swap", "Local client Ed25519 signature check + 60-digit Safety Numbers", "Enforce out-of-band Safety Number pinning for TOFU"],
            ["Length & timing traffic analysis", "Config E: 4 KB fixed cells + 1.25 Hz Poisson chaff + 400 ms mix", "Add adaptive Poisson rate control to reduce 33x BW overhead"],
            ["Relay social-graph reconstruction", "PQ Sealed Sender (sender = null) hides sender & chaff status", "Extend to 3-hop Sphinx onion mixnet across independent relays"],
            ["Relay flooding / DoS", "Bounded asyncio.Queue, HTTP 429, 100k two-key LRU dedup", "Add per-IP rate limits & external Kafka/Redis broker"],
            ["Unauthorised admin access", "Constant-time HMAC key (403 fail-closed); redacted DLQ", "Add mTLS / OIDC RBAC for multi-operator deployments"],
        ],
        col_widths_in=[1.65, 2.50, 2.32],
    )

    doc.add_heading("9.2 Existing Limitations", level=2)
    add_styled_table(
        doc,
        "Table 9.2",
        "Verified system limitations",
        ["ID", "Limitation", "Type"],
        [
            ["L1", "Traffic-analysis ablation metrics derive from a 300-session synthetic benchmark, not live WAN packet captures.", "Verified"],
            ["L2", "Config E full metadata defense requires 33.16x wire bandwidth and +1,348 ms mean shaping/mix latency.", "Verified"],
            ["L3", "Single-relay architecture hides sender via PQ Sealed Sender but still exposes recipient and client IP socket.", "Verified"],
            ["L4", "Client private keys reside in volatile browser memory and remain exposed to endpoint compromise or XSS.", "Verified"],
            ["L5", "Bounded relay queue is volatile in-memory (is_durable = False); abrupt crashes lose queued envelopes.", "Verified"],
            ["L6", "Pre-key authentication uses classical Ed25519 rather than post-quantum ML-DSA (FIPS 204).", "Verified"],
        ],
        col_widths_in=[0.45, 5.20, 0.82],
    )

    doc.add_heading("9.3 Future Enhancements", level=2)
    for enh in [
        "Adopt hybrid Ed25519 + ML-DSA-65 (NIST FIPS 204) identity signatures for quantum-resistant real-time pre-key authentication.",
        "Extend PQ Sealed Sender into a 3-hop Sphinx/PQ onion mixnet across independent relay operators to hide recipient and IP metadata.",
        "Implement adaptive Poisson rate shaping to narrow Config E bandwidth amplification from 33x toward 4–8x while bounding Mutual Information.",
        "Replace the in-memory asyncio.Queue with a durable broker (Redis Streams or Kafka) for crash-safe delivery.",
        "Port the TypeScript cryptographic engine into a native Rust/WASM hardware-enclave client immune to browser XSS.",
    ]:
        add_bullet(doc, enh)

    # =========================================================================
    # 10. RESULTS SCREENSHOTS (Strictly from Latest MetaShield-PQ v2.0 UI)
    # =========================================================================
    doc.add_heading("10. Results Screenshots", level=1)
    add_figure(
        doc,
        "ui_latest_01_studio.png",
        "Figure 10.1",
        "MetaShield-PQ v2.0 — 01 Live Studio: Alice <-> Bob Hybrid PQXDH & PQ Sealed Sender conversation, defeated Ciphertext Tamper attack alert, decoy chaff counters, and Live Wire Inspector (plaintext = null, sender = NULL)",
        width_in=6.2,
    )
    add_figure(
        doc,
        "ui_latest_02_traffic_lab.png",
        "Figure 10.2",
        "MetaShield-PQ v2.0 — 02 Traffic-Analysis Lab: 5-configuration ablation KPIs, concentric hexagonal Config E Privacy Gauge (81.1% adversary error), interactive Config A–E ablation table, and Config A vs. Config E confusion matrices",
        width_in=6.2,
    )
    add_figure(
        doc,
        "ui_latest_03_metadata_graph.png",
        "Figure 10.3",
        "MetaShield-PQ v2.0 — 03 Metadata & Ratchet Graph: Relay-Observed Isometric Topology (Alice, Bob, Relay, SEALED towers with dashed sealed vs. solid exposed edges), Shannon size entropy, packet size histogram, and Double Ratchet key evolution timeline",
        width_in=6.2,
    )
    add_figure(
        doc,
        "ui_latest_04_audit_reports.png",
        "Figure 10.4",
        "MetaShield-PQ v2.0 — 04 Audit Reports: Executive governance KPIs, per-stage cryptographic latency profile (30 runs), sustained-load bounded-queue accounting (0 unexplained loss), wire artifact sizes, and JSON/CSV evidence exports",
        width_in=6.2,
    )

    # =========================================================================
    # 11. CONCLUSION
    # =========================================================================
    doc.add_heading("11. Conclusion", level=1)
    add_body(
        doc,
        "MetaShield-PQ demonstrates empirically that upgrading encrypted messaging to post-quantum primitives (ML-KEM-768 + "
        "X25519 PQXDH and Double Ratchet) secures message confidentiality against quantum adversaries yet leaves communication "
        "metadata completely exposed: under raw post-quantum E2EE (Config A), a passive Random Forest traffic-analysis "
        "adversary achieved 100.0% accuracy and 2.3019 bits of wire-size Mutual Information while the relay observed 100% of "
        "sender-to-recipient edges. Partial defenses failed against adaptive classifiers (Config B Padmé left accuracy at "
        "100.0%; Config D Poisson chaff without uniform cells left accuracy at 79.8%). By composing uniform 4 KB fixed cells, "
        "Post-Quantum Sealed Sender (sender = null), 1.25 Hz Poisson cover traffic, and 400 ms mix-window batching (Config E), "
        "MetaShield-PQ collapsed adversary accuracy to 18.89% ± 5.07% (matching the 20.0% random-chance floor), reduced "
        "wire-size Mutual Information to 0.0000 bits, and lowered direct relay sender attribution to 20.0%, while quantifying "
        "the exact 33.16x bandwidth and +1,348 ms latency cost. Coupled with a hardened bounded-queue FastAPI relay "
        "(39.6k–51.0k admission EPS, 0 unexplained loss), 19 passing automated tests, and a verified 4-view operational "
        "dashboard, the project shows that trustworthy post-quantum communication requires empirical side-channel verification "
        "alongside strong cryptographic primitives.",
    )

    # =========================================================================
    # REFERENCES
    # =========================================================================
    h_ref = doc.add_heading("References", level=1)
    h_ref.paragraph_format.page_break_before = True
    refs = [
        '[1] National Institute of Standards and Technology (NIST), "Module-Lattice-Based Key-Encapsulation Mechanism Standard (ML-KEM)," FIPS PUB 203, Aug. 2024.',
        '[2] E. Kret and R. Schmidt, "The PQXDH Key Agreement Protocol," Signal Messenger Technical Specification, Rev. 3, 2023.',
        '[3] T. Perrin and M. Marlinspike, "The Double Ratchet Algorithm," Signal Messenger Technical Specification, Rev. 1, 2016.',
        '[4] K. Nikitin, L. Barman, W. Lueks, M. Underwood, J.-P. Hubaux, and B. Ford, "Reducing Metadata Leakage from Encrypted Files and Communication with PURBs," in Proc. IEEE Symp. Security and Privacy (S&P), 2019.',
        '[5] A. M. Piotrowska, J. Hayes, T. Elahi, S. Meiser, and G. Danezis, "The Loopix Anonymity System," in Proc. 26th USENIX Security Symp., 2017.',
        '[6] L. Breiman, "Random forests," Machine Learning, vol. 45, no. 1, pp. 5–32, 2001.',
        '[7] J. Lund, "Technology Preview: Sealed Sender for Signal," Signal Engineering Blog, 2018.',
        '[8] H. Krawczyk and P. Eronen, "HMAC-based Extract-and-Expand Key Derivation Function (HKDF)," IETF RFC 5869, 2010.',
        '[9] M. Dworkin, "Recommendation for Block Cipher Modes of Operation: Galois/Counter Mode (GCM) and GMAC," NIST SP 800-38D, 2007.',
        '[10] F. Pedregosa et al., "Scikit-learn: Machine learning in Python," J. Mach. Learn. Res., vol. 12, pp. 2825–2830, 2011.',
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.32)
        p.paragraph_format.first_line_indent = Inches(-0.32)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(ref)
        r.font.size = Pt(10.5)

    # =========================================================================
    # 12. APPENDIX
    # =========================================================================
    h_app = doc.add_heading("12. Appendix", level=1)
    h_app.paragraph_format.page_break_before = True

    doc.add_heading("Appendix A: Repository Structure", level=2)
    add_code_block(
        doc,
        "MetaShield-PQ/\n"
        "  README.md   SECURITY.md   .gitignore   docker-compose.yml   render.yaml\n"
        "  backend/\n"
        "    app/                 main.py, models.py, verify.py, database.py, security.py, queue.py, relay.py\n"
        "    crypto_suite/        protocol.py (Hybrid PQXDH + Double Ratchet), benchmarks.py\n"
        "    privacy/             padding.py (Padme/Fixed-Cell), sealed_sender.py, shaper.py (Configs A-E)\n"
        "    evaluation/          traffic_benchmark.py, performance_suite.py, render_publication_figures.py,\n"
        "                         build_docx_report.py\n"
        "    tests/               test_protocol.py, test_api.py, test_privacy_and_queue.py (14 tests)\n"
        "    Dockerfile           requirements.txt   .env.example\n"
        "  frontend/\n"
        "    src/crypto/          primitives.ts, pqxdh.ts, ratchet.ts, privacy.ts, client.ts, crypto.test.ts (6 tests)\n"
        "    src/components/      ChatPane, WireInspector, RatchetGraph, AttackBar, SafetyNumberModal,\n"
        "                         TrafficLabView, MetadataGraphView, AuditReportsView\n"
        "    src/App.tsx          4-View Architectural SPA + Stepped NAV Curtain + Auto Chaff (1.25 Hz)\n"
        "    Dockerfile           nginx.conf   vercel.json   vite.config.ts   .env.example\n"
        "  data/eval/             ablation_report.json, performance_benchmarks.json, queue_load_report.json\n"
        "  docs/                  METASHIELD_PQ_REPORT.md, MetaShield-PQ_Report_Final.docx, figures/*.png",
    )

    doc.add_heading("Appendix B: Setup and Verification", level=2)
    add_code_block(
        doc,
        "# 1. Backend FastAPI Zero-Knowledge Relay (port 8010)\n"
        "cd backend && python -m venv .venv\n"
        ".\\.venv\\Scripts\\pip install -r requirements.txt\n"
        "$env:PYTHONPATH=\".\"; .\\.venv\\Scripts\\uvicorn.exe app.main:app --host 127.0.0.1 --port 8010\n\n"
        "# 2. Frontend React 19 + TypeScript SPA (port 5173)\n"
        "cd frontend && npm install && npm run dev -- --host 127.0.0.1 --port 5173\n\n"
        "# 3. Automated Verification & Evaluation Reproduction\n"
        "cd backend; $env:PYTHONPATH=\".\"; .\\.venv\\Scripts\\pytest.exe -v\n"
        "cd frontend; npm test; npm run build\n"
        "cd backend; $env:PYTHONPATH=\".\"\n"
        ".\\.venv\\Scripts\\python.exe -m evaluation.traffic_benchmark\n"
        ".\\.venv\\Scripts\\python.exe -m evaluation.performance_suite\n"
        ".\\.venv\\Scripts\\python.exe -m evaluation.render_publication_figures\n"
        ".\\.venv\\Scripts\\python.exe -m evaluation.build_docx_report\n\n"
        "# 4. Published Artifact SHA-256 Digests\n"
        f"# ablation_report.json:        {sha_ablation}\n"
        f"# performance_benchmarks.json: {sha_bench}\n"
        f"# queue_load_report.json:      {sha_qload}\n"
        f"# Benchmark dataset SHA-256:   {ablation['dataset_sha256']}",
    )

    doc.add_heading("Appendix C: Glossary", level=2)
    add_styled_table(
        doc,
        "Table C.1",
        "Glossary of cryptographic and network security terms",
        ["Term", "Meaning"],
        [
            ["ML-KEM-768", "NIST FIPS 203 lattice-based Key Encapsulation Mechanism (1,184 B pubkey, 1,088 B CT)"],
            ["PQXDH", "Post-Quantum Extended Diffie-Hellman combining X25519 ECDH with ML-KEM"],
            ["Double Ratchet", "Key-evolution state machine combining symmetric KDF chains (FS) and DH ratchets (PCS)"],
            ["PQ Sealed Sender", "Ephemeral X25519 + ML-KEM-768 outer anonymous envelope hiding sender identity (sender=null)"],
            ["Padmé Padding", "Length-hiding padding scheme with <=12% overhead and O(log log L) information leakage"],
            ["Poisson Chaff", "Decoy encrypted packets emitted along an Exp(lambda) schedule to mask typing bursts"],
            ["Mutual Information", "Empirical bits shared between true activity class Y and observed wire feature X"],
            ["HNDL", "'Harvest Now, Decrypt Later' quantum adversary storing ciphertext today for future decryption"],
            ["AAD", "Additional Authenticated Data authenticated by AES-256-GCM without being encrypted"],
            ["Back-Pressure", "Rejecting excess work explicitly with HTTP 429 when a bounded queue reaches capacity"],
            ["Dead-Letter Queue", "Holding buffer storing credential-redacted failed envelopes for administrative inspection"],
        ],
        col_widths_in=[1.55, 4.92],
    )

    doc.add_heading("Appendix D: Feature-Verification Matrix", level=2)
    add_styled_table(
        doc,
        "Table D.1",
        "Feature-verification matrix mapping implemented features to test evidence",
        ["Feature", "File / Module", "Status", "Evidence"],
        [
            ["Hybrid PQXDH (ML-KEM-768 + X25519)", "pqxdh.ts, protocol.py", "Verified", "14 pytest + 6 Vitest + live browser handshake"],
            ["Double Ratchet + PQ Re-Key", "ratchet.ts, protocol.py", "Verified", "Turn & mid-burst tests; live UI PQ Re-Key"],
            ["Tamper / AAD / Replay / MITM", "ratchet.ts, relay.py", "Verified", "Atomic rollback tests + 4/4 live Attack Bar pass"],
            ["Padmé & 4 KB Fixed-Cell Padding", "padding.py, privacy.ts", "Verified", "Overhead bound & uniform-cell tests; Config B/E"],
            ["PQ Sealed Sender & Exp(1.25 Hz) Chaff", "sealed_sender.py, shaper.py, privacy.ts, App.tsx", "Verified", "sender=null; live Auto Chaff (Chaff ↑8/↓8) & 400 ms mix"],
            ["5-Config Traffic-Analysis Ablation", "evaluation/traffic_benchmark.py", "Verified", "Acc 100% -> 18.9%; MI(Size) 2.30 -> 0.00 b"],
            ["Bounded Queue, LRU & HTTP 429", "app/queue.py, performance_suite.py", "Verified", "39.6k–51.0k admit EPS; 0 unexplained loss"],
            ["Admin Auth & Redacted DLQ", "app/security.py", "Verified", "401/403 fail-closed & recursive redaction tests"],
            ["4-View Dashboard + JSON/CSV Export", "App.tsx, TrafficLab/Metadata/Audit views", "Verified", "11/11 live browser pass, 0 console errors"],
            ["Docker, Render & Vercel Manifests", "Dockerfile(s), docker-compose.yml, render.yaml, vercel.json", "Verified", "Env-driven CORS + VITE_API_BASE/WS_BASE + healthchecks"],
            ["Multi-hop Onion Mixnet", "—", "Not implemented", "Explicit non-goal (Section 9.2, L3)"],
            ["ML-DSA-65 PQ Signatures", "—", "Not implemented", "Planned future enhancement (Section 9.3)"],
        ],
        col_widths_in=[1.65, 1.55, 0.88, 2.39],
    )

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    candidates = [
        OUT_DOCX,
        OUT_DOCX.with_name("MetaShield-PQ_Report_v2.docx"),
        OUT_DOCX.with_name("MetaShield-PQ_Report_v3.docx"),
        OUT_DOCX.with_name("MetaShield-PQ_Report_v4.docx"),
    ]
    for target in candidates:
        try:
            doc.save(str(target))
            return target
        except PermissionError:
            continue
    raise PermissionError("All target DOCX paths are locked by another process (e.g. Microsoft Word).")


if __name__ == "__main__":
    out_path = build_report()
    print(f"Generated Word report: {out_path} ({out_path.stat().st_size:,} bytes)")
