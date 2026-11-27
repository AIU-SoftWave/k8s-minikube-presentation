#!/usr/bin/env python3
"""
Kubernetes (Minikube) — OOXML PowerPoint (.pptx) Generator
==========================================================
Pure Python 3 standard-library generator (ZERO third-party packages!).
Produces a standards-compliant 16:9 widescreen PowerPoint deck:
  - 15 visually rich, Kubernetes-themed dark slides
  - Native vector architecture & CI/CD diagrams
  - Graceful JPEG/PNG image embedding (pure-Python dimension parser)
  - Smooth ISO/IEC 29500 slide transitions on every slide
  - Complete timed Speaker Notes (notesSlides) for a 5-member team

Usage:
    python3 presentation/build_pptx.py
"""

from __future__ import annotations

import datetime
import os
import pathlib
import struct
import zipfile
from typing import Dict, List, Optional, Tuple
from xml.sax.saxutils import escape

# ---------------------------------------------------------------------------
# Constants & Theme Palette
# ---------------------------------------------------------------------------
EMU_PER_INCH = 914400
SLIDE_W = 12192000  # 13.3333" (16:9 widescreen)
SLIDE_H = 6858000   # 7.5000"

FONT_SANS = "Segoe UI"
FONT_MONO = "Consolas"

# Kubernetes Dark Space Palette (6-hex RGB strings, no leading '#')
BG_DARK      = "0B1120"
BG_CARD      = "131E35"
BG_CARD_ALT  = "111C33"
BG_PANEL     = "0F1A30"
BG_TERMINAL  = "070D19"
BG_BANNER    = "172554"

BORDER_SUBTLE = "1E293B"
BORDER_CARD   = "233554"
BORDER_MUTED  = "334155"

K8S_BLUE     = "326CE5"
CYAN         = "38BDF8"
EMERALD      = "10B981"
AMBER        = "F59E0B"
ROSE         = "F43F5E"
INDIGO       = "818CF8"

TEXT_PRIMARY = "F8FAFC"
TEXT_LIGHT   = "CBD5E1"
TEXT_MUTED   = "94A3B8"
TEXT_DIM     = "64748B"

# Paths
SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
ASSETS_DIR = SCRIPT_DIR / "assets"
OUTPUT_PPTX = SCRIPT_DIR / "Kubernetes_Minikube_Presentation.pptx"

# OOXML Namespaces
NS_A   = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_R   = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_P   = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_CT  = "http://schemas.openxmlformats.org/package/2006/content-types"

REL_OFFICE_DOC  = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"
REL_CORE_PROPS  = "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties"
REL_EXT_PROPS   = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties"
REL_SLIDE_MSTR  = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster"
REL_NOTES_MSTR  = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesMaster"
REL_SLIDE_LAY   = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout"
REL_THEME       = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme"
REL_SLIDE       = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"
REL_NOTES_SLIDE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide"
REL_PRES_PROPS  = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/presProps"
REL_VIEW_PROPS  = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/viewProps"
REL_TBL_STYLES  = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/tableStyles"
REL_IMAGE       = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"


def emu(inches: float) -> int:
    """Convert inches to integer EMU."""
    return int(round(inches * EMU_PER_INCH))


def xml_esc(text: str) -> str:
    """Escape XML text and quotes cleanly."""
    return escape(text, {'"': "&quot;", "'": "&apos;"})


# ---------------------------------------------------------------------------
# Pure-Python Image Loader & Dimension Parser (PNG + JPEG)
# ---------------------------------------------------------------------------
def get_image_dimensions(data: bytes) -> Tuple[int, int]:
    """Read (width, height) from PNG or JPEG binary data using stdlib only."""
    # PNG IHDR header
    if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", data[16:24])
        return w, h

    # JPEG SOF marker scan
    if len(data) >= 4 and data[:2] == b"\xff\xd8":
        i = 2
        n = len(data)
        sof_markers = {
            0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
            0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
        }
        while i < n:
            while i < n and data[i] != 0xFF:
                i += 1
            while i < n and data[i] == 0xFF:
                i += 1
            if i >= n:
                break
            marker = data[i]
            i += 1
            if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                continue
            if i + 2 > n:
                break
            seg_len = struct.unpack(">H", data[i : i + 2])[0]
            if marker in sof_markers and i + 7 <= n:
                h, w = struct.unpack(">HH", data[i + 3 : i + 7])
                return w, h
            i += seg_len
        # Fallback if SOF not found
        return 1600, 900

    return 1600, 900


def find_asset(stem: str) -> Optional[pathlib.Path]:
    """Find an asset by stem supporting .png, .jpg, .jpeg gracefully."""
    for ext in (".png", ".jpg", ".jpeg"):
        candidate = ASSETS_DIR / f"{stem}{ext}"
        if candidate.is_file():
            return candidate
    return None


def fit_box_aspect(
    box_x: float, box_y: float, box_w: float, box_h: float, img_w: int, img_h: int
) -> Tuple[float, float, float, float]:
    """Fit an image inside (box_x, box_y, box_w, box_h) preserving aspect ratio."""
    if img_w <= 0 or img_h <= 0:
        return box_x, box_y, box_w, box_h
    img_ratio = img_w / img_h
    box_ratio = box_w / box_h
    if img_ratio > box_ratio:
        w = box_w
        h = box_w / img_ratio
        x = box_x
        y = box_y + (box_h - h) / 2.0
    else:
        h = box_h
        w = box_h * img_ratio
        y = box_y
        x = box_x + (box_w - w) / 2.0
    return x, y, w, h


# ---------------------------------------------------------------------------
# Text & Paragraph Helpers
# ---------------------------------------------------------------------------
def make_run(
    text: str,
    size_pt: float = 12.0,
    color: str = TEXT_PRIMARY,
    bold: bool = False,
    italic: bool = False,
    font: str = FONT_SANS,
) -> str:
    sz = int(round(size_pt * 100))
    b_attr = ' b="1"' if bold else ' b="0"'
    i_attr = ' i="1"' if italic else ' i="0"'
    return (
        f'<a:r>'
        f'<a:rPr lang="en-US" sz="{sz}"{b_attr}{i_attr} dirty="0">'
        f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
        f'<a:latin typeface="{xml_esc(font)}"/>'
        f'<a:cs typeface="{xml_esc(font)}"/>'
        f'</a:rPr>'
        f'<a:t>{xml_esc(text)}</a:t>'
        f'</a:r>'
    )


def make_para(
    runs: List[str],
    align: str = "l",
    space_before_pt: float = 0.0,
    space_after_pt: float = 0.0,
    line_spacing_pct: int = 115000,
    end_size_pt: float = 12.0,
) -> str:
    ppr_children = []
    if line_spacing_pct:
        ppr_children.append(f'<a:lnSpc><a:spcPct val="{line_spacing_pct}"/></a:lnSpc>')
    if space_before_pt > 0:
        ppr_children.append(f'<a:spcBef><a:spcPts val="{int(round(space_before_pt * 100))}"/></a:spcBef>')
    if space_after_pt > 0:
        ppr_children.append(f'<a:spcAft><a:spcPts val="{int(round(space_after_pt * 100))}"/></a:spcAft>')
    ppr_children.append('<a:buNone/>')
    ppr = f'<a:pPr algn="{align}">{"".join(ppr_children)}</a:pPr>'
    end_sz = int(round(end_size_pt * 100))
    return f'<a:p>{ppr}{"".join(runs)}<a:endParaRPr lang="en-US" sz="{end_sz}" dirty="0"/></a:p>'


def simple_para(
    text: str,
    size_pt: float = 12.0,
    color: str = TEXT_PRIMARY,
    bold: bool = False,
    italic: bool = False,
    font: str = FONT_SANS,
    align: str = "l",
    space_before_pt: float = 0.0,
    space_after_pt: float = 0.0,
    line_spacing_pct: int = 115000,
) -> str:
    return make_para(
        [make_run(text, size_pt=size_pt, color=color, bold=bold, italic=italic, font=font)],
        align=align,
        space_before_pt=space_before_pt,
        space_after_pt=space_after_pt,
        line_spacing_pct=line_spacing_pct,
        end_size_pt=size_pt,
    )


def lead_bullet_para(
    lead: str,
    body: str,
    bullet_color: str = CYAN,
    size_pt: float = 11.0,
    lead_color: str = TEXT_PRIMARY,
    body_color: str = TEXT_LIGHT,
    space_after_pt: float = 5.5,
    line_spacing_pct: int = 116000,
    bullet_char: str = "▸ ",
) -> str:
    runs = [
        make_run(bullet_char, size_pt=size_pt, color=bullet_color, bold=True),
        make_run(lead, size_pt=size_pt, color=lead_color, bold=True),
        make_run(body, size_pt=size_pt, color=body_color, bold=False),
    ]
    return make_para(
        runs,
        align="l",
        space_after_pt=space_after_pt,
        line_spacing_pct=line_spacing_pct,
        end_size_pt=size_pt,
    )


# ---------------------------------------------------------------------------
# Slide Builder Class (tracks unique shape IDs & image rels per slide)
# ---------------------------------------------------------------------------
class SlideBuilder:
    def __init__(self, slide_num: int, total_slides: int, transition: str = "fade") -> None:
        self.slide_num = slide_num
        self.total_slides = total_slides
        self.transition = transition
        self.shapes: List[str] = []
        self.next_id: int = 2  # id="1" reserved for grpSpPr
        self.image_rels: List[Tuple[str, str]] = []  # (rId, target_media_rel_path)
        self.next_rid: int = 3  # rId1=slideLayout, rId2=notesSlide
        self.notes_lines: List[str] = []

    def _alloc_id(self) -> int:
        sid = self.next_id
        self.next_id += 1
        return sid

    def set_notes(self, lines: List[str]) -> None:
        self.notes_lines = lines

    def add_shape(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        prst: str = "rect",
        fill: Optional[str] = None,
        fill_alpha: Optional[int] = None,
        border: Optional[str] = None,
        border_pt: float = 1.0,
        dash: Optional[str] = None,
        adj: Optional[int] = None,
        paragraphs: Optional[List[str]] = None,
        anchor: str = "t",
        pad_l: float = 0.10,
        pad_r: float = 0.10,
        pad_t: float = 0.06,
        pad_b: float = 0.06,
        name: str = "Shape",
        tx_box: bool = False,
    ) -> int:
        sid = self._alloc_id()
        # Geometry & avLst
        if adj is not None:
            av_lst = f'<a:avLst><a:gd name="adj" fmla="val {adj}"/></a:avLst>'
        else:
            av_lst = "<a:avLst/>"

        # Fill
        if fill is None:
            fill_xml = "<a:noFill/>"
        elif fill_alpha is not None:
            fill_xml = (
                f'<a:solidFill><a:srgbClr val="{fill}">'
                f'<a:alpha val="{fill_alpha}"/></a:srgbClr></a:solidFill>'
            )
        else:
            fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>'

        # Line
        if border is None:
            ln_xml = '<a:ln><a:noFill/></a:ln>'
        else:
            w_emu = int(round(border_pt * 12700))
            dash_xml = f'<a:prstDash val="{dash}"/>' if dash else ""
            ln_xml = (
                f'<a:ln w="{w_emu}">'
                f'<a:solidFill><a:srgbClr val="{border}"/></a:solidFill>'
                f'{dash_xml}'
                f'</a:ln>'
            )

        # Text body (always include valid txBody with >=1 <a:p> if paragraphs provided, or omit for pure shapes)
        tx_xml = ""
        if paragraphs is not None:
            p_list = paragraphs if paragraphs else [simple_para("", size_pt=10)]
            tx_xml = (
                f'<p:txBody>'
                f'<a:bodyPr wrap="square" lIns="{emu(pad_l)}" tIns="{emu(pad_t)}" '
                f'rIns="{emu(pad_r)}" bIns="{emu(pad_b)}" anchor="{anchor}"/>'
                f'<a:lstStyle/>'
                f'{"".join(p_list)}'
                f'</p:txBody>'
            )

        sp_attr = ' txBox="1"' if tx_box else ""
        sp_xml = (
            f'<p:sp>'
            f'<p:nvSpPr>'
            f'<p:cNvPr id="{sid}" name="{xml_esc(name)} {sid}"/>'
            f'<p:cNvSpPr{sp_attr}/>'
            f'<p:nvPr/>'
            f'</p:nvSpPr>'
            f'<p:spPr>'
            f'<a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{prst}">{av_lst}</a:prstGeom>'
            f'{fill_xml}'
            f'{ln_xml}'
            f'</p:spPr>'
            f'{tx_xml}'
            f'</p:sp>'
        )
        self.shapes.append(sp_xml)
        return sid

    def add_text(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        paragraphs: List[str],
        anchor: str = "t",
        pad_l: float = 0.02,
        pad_r: float = 0.02,
        pad_t: float = 0.01,
        pad_b: float = 0.01,
        name: str = "TextBox",
    ) -> int:
        return self.add_shape(
            x=x, y=y, w=w, h=h,
            prst="rect", fill=None, border=None,
            paragraphs=paragraphs, anchor=anchor,
            pad_l=pad_l, pad_r=pad_r, pad_t=pad_t, pad_b=pad_b,
            name=name, tx_box=True,
        )

    def add_card(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        accent: Optional[str] = None,
        fill: str = BG_CARD,
        border: str = BORDER_CARD,
        border_pt: float = 1.0,
        dash: Optional[str] = None,
        adj: int = 5500,
        accent_pos: str = "top",  # "top" | "left" | "none"
    ) -> None:
        self.add_shape(
            x=x, y=y, w=w, h=h,
            prst="roundRect", fill=fill, border=border, border_pt=border_pt,
            dash=dash, adj=adj, name="Card",
        )
        if accent and accent_pos == "top":
            self.add_shape(
                x=x + 0.06, y=y + 0.015, w=w - 0.12, h=0.055,
                prst="rect", fill=accent, border=None, name="CardAccentTop",
            )
        elif accent and accent_pos == "left":
            self.add_shape(
                x=x + 0.015, y=y + 0.08, w=0.06, h=h - 0.16,
                prst="rect", fill=accent, border=None, name="CardAccentLeft",
            )

    def add_pill(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        text: str,
        fill: str = BG_BANNER,
        border: Optional[str] = K8S_BLUE,
        text_color: str = CYAN,
        size_pt: float = 9.0,
        bold: bool = True,
        font: str = FONT_SANS,
    ) -> None:
        self.add_shape(
            x=x, y=y, w=w, h=h,
            prst="roundRect", fill=fill, border=border, border_pt=0.9, adj=50000,
            paragraphs=[simple_para(text, size_pt=size_pt, color=text_color, bold=bold, font=font, align="ctr")],
            anchor="ctr", pad_l=0.04, pad_r=0.04, pad_t=0.01, pad_b=0.01,
            name="Pill",
        )

    def add_arrow(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        direction: str = "right",
        fill: str = CYAN,
    ) -> None:
        prst_map = {
            "right": "rightArrow",
            "left": "leftArrow",
            "down": "downArrow",
            "up": "upArrow",
        }
        self.add_shape(
            x=x, y=y, w=w, h=h,
            prst=prst_map.get(direction, "rightArrow"),
            fill=fill, border=None, name="Arrow",
        )

    def add_image(
        self,
        media_filename: str,
        x: float,
        y: float,
        w: float,
        h: float,
        border: Optional[str] = BORDER_CARD,
        border_pt: float = 1.2,
        round_adj: int = 4500,
        name: str = "Picture",
    ) -> int:
        sid = self._alloc_id()
        rid = f"rId{self.next_rid}"
        self.next_rid += 1
        self.image_rels.append((rid, f"../media/{media_filename}"))

        if border:
            w_emu = int(round(border_pt * 12700))
            ln_xml = f'<a:ln w="{w_emu}"><a:solidFill><a:srgbClr val="{border}"/></a:solidFill></a:ln>'
        else:
            ln_xml = '<a:ln><a:noFill/></a:ln>'

        pic_xml = (
            f'<p:pic>'
            f'<p:nvPicPr>'
            f'<p:cNvPr id="{sid}" name="{xml_esc(name)} {sid}"/>'
            f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>'
            f'<p:nvPr/>'
            f'</p:nvPicPr>'
            f'<p:blipFill>'
            f'<a:blip r:embed="{rid}"/>'
            f'<a:stretch><a:fillRect/></a:stretch>'
            f'</p:blipFill>'
            f'<p:spPr>'
            f'<a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
            f'<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val {round_adj}"/></a:avLst></a:prstGeom>'
            f'{ln_xml}'
            f'</p:spPr>'
            f'</p:pic>'
        )
        self.shapes.append(pic_xml)
        return sid

    def add_chrome(
        self,
        member_label: str,
        member_color: str,
        kicker: Optional[str] = None,
        title: Optional[str] = None,
        subtitle: Optional[str] = None,
        is_title_slide: bool = False,
    ) -> None:
        """Draw top accent bar, optional header, and bottom footer with member badge & slide number."""
        # Top accent bar (K8s Blue + Cyan tail)
        self.add_shape(0.0, 0.0, 9.8, 0.075, prst="rect", fill=K8S_BLUE, border=None, name="TopBarBlue")
        self.add_shape(9.8, 0.0, 3.533, 0.075, prst="rect", fill=CYAN, border=None, name="TopBarCyan")

        if not is_title_slide and title:
            if kicker:
                self.add_text(
                    0.55, 0.22, 9.5, 0.24,
                    [simple_para(kicker.upper(), size_pt=9.5, color=member_color, bold=True)],
                    name="Kicker",
                )
            self.add_text(
                0.55, 0.45, 11.0, 0.50,
                [simple_para(title, size_pt=25.0, color=TEXT_PRIMARY, bold=True)],
                name="SlideTitle",
            )
            if subtitle:
                self.add_text(
                    0.55, 0.96, 11.8, 0.30,
                    [simple_para(subtitle, size_pt=11.5, color=TEXT_MUTED, bold=False)],
                    name="SlideSubtitle",
                )
            # Subtle top divider
            self.add_shape(0.55, 1.34, 12.23, 0.014, prst="rect", fill=BORDER_SUBTLE, border=None, name="HeaderRule")

        # Footer divider
        self.add_shape(0.55, 6.96, 12.23, 0.012, prst="rect", fill=BORDER_SUBTLE, border=None, name="FooterRule")

        # Left footer label
        self.add_text(
            0.55, 7.03, 5.8, 0.30,
            [simple_para("Kubernetes (Minikube)  •  Tool Presentation", size_pt=9.0, color=TEXT_DIM)],
            anchor="ctr", name="FooterLeft",
        )

        # Member pill badge
        self.add_pill(
            8.75, 7.02, 2.85, 0.31,
            text=member_label,
            fill=BG_CARD_ALT, border=member_color, text_color=TEXT_LIGHT,
            size_pt=8.5, bold=True,
        )

        # Slide number pill
        self.add_pill(
            11.76, 7.02, 1.02, 0.31,
            text=f"{self.slide_num:02d} / {self.total_slides:02d}",
            fill=BG_CARD_ALT, border=BORDER_CARD, text_color=TEXT_MUTED,
            size_pt=8.5, bold=True, font=FONT_MONO,
        )

    def render_slide_xml(self) -> str:
        # Transition XML (standard ISO/IEC 29500 PresentationML)
        if self.transition == "push":
            trans_xml = '<p:transition spd="med"><p:push dir="l"/></p:transition>'
        else:
            trans_xml = '<p:transition spd="med"><p:fade/></p:transition>'

        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<p:sld xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">'
            '<p:cSld>'
            '<p:bg>'
            '<p:bgPr>'
            f'<a:solidFill><a:srgbClr val="{BG_DARK}"/></a:solidFill>'
            '<a:effectLst/>'
            '</p:bgPr>'
            '</p:bg>'
            '<p:spTree>'
            '<p:nvGrpSpPr>'
            '<p:cNvPr id="1" name=""/>'
            '<p:cNvGrpSpPr/>'
            '<p:nvPr/>'
            '</p:nvGrpSpPr>'
            '<p:grpSpPr>'
            '<a:xfrm>'
            '<a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
            '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/>'
            '</a:xfrm>'
            '</p:grpSpPr>'
            f'{"".join(self.shapes)}'
            '</p:spTree>'
            '</p:cSld>'
            '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
            f'{trans_xml}'
            '</p:sld>'
        )

    def render_slide_rels_xml(self) -> str:
        rels = [
            f'<Relationship Id="rId1" Type="{REL_SLIDE_LAY}" Target="../slideLayouts/slideLayout1.xml"/>',
            f'<Relationship Id="rId2" Type="{REL_NOTES_SLIDE}" Target="../notesSlides/notesSlide{self.slide_num}.xml"/>',
        ]
        for rid, target in self.image_rels:
            rels.append(f'<Relationship Id="{rid}" Type="{REL_IMAGE}" Target="{xml_esc(target)}"/>')
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<Relationships xmlns="{NS_REL}">'
            f'{"".join(rels)}'
            '</Relationships>'
        )

    def render_notes_xml(self) -> str:
        paras = []
        for line in (self.notes_lines or ["Speaker notes."]):
            paras.append(
                f'<a:p>'
                f'<a:r><a:rPr lang="en-US" sz="1200" dirty="0"/><a:t>{xml_esc(line)}</a:t></a:r>'
                f'<a:endParaRPr lang="en-US" sz="1200" dirty="0"/>'
                f'</a:p>'
            )
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<p:notes xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">'
            '<p:cSld>'
            '<p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            '<p:sp>'
            '<p:nvSpPr><p:cNvPr id="2" name="Slide Image Placeholder 1"/>'
            '<p:cNvSpPr><a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/></p:cNvSpPr>'
            '<p:nvPr><p:ph type="sldImg"/></p:nvPr></p:nvSpPr>'
            '<p:spPr/>'
            '</p:sp>'
            '<p:sp>'
            '<p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder 2"/>'
            '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            '<p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr>'
            '<p:spPr/>'
            '<p:txBody><a:bodyPr/><a:lstStyle/>'
            f'{"".join(paras)}'
            '</p:txBody>'
            '</p:sp>'
            '</p:spTree>'
            '</p:cSld>'
            '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
            '</p:notes>'
        )

    def render_notes_rels_xml(self) -> str:
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<Relationships xmlns="{NS_REL}">'
            f'<Relationship Id="rId1" Type="{REL_NOTES_MSTR}" Target="../notesMasters/notesMaster1.xml"/>'
            f'<Relationship Id="rId2" Type="{REL_SLIDE}" Target="../slides/slide{self.slide_num}.xml"/>'
            '</Relationships>'
        )


# ---------------------------------------------------------------------------
# Slide Content Builders (15 Slides)
# ---------------------------------------------------------------------------
def build_slides(media_registry: Dict[str, Tuple[str, int, int]]) -> List[SlideBuilder]:
    """
    media_registry maps logical key ('hero', 'mesh') -> (media_filename, width, height)
    if asset files exist on disk.
    """
    total = 15
    slides: List[SlideBuilder] = []

    # =======================================================================
    # SLIDE 1: TITLE SLIDE
    # =======================================================================
    s1 = SlideBuilder(1, total, transition="fade")
    s1.add_chrome("Member 1 • Intro & Purpose", K8S_BLUE, is_title_slide=True)

    # Left Hero Typography
    s1.add_pill(
        0.55, 0.72, 4.15, 0.36,
        "CONTAINER ORCHESTRATION & DEVOPS",
        fill=BG_BANNER, border=K8S_BLUE, text_color=CYAN, size_pt=9.5, bold=True,
    )
    s1.add_text(
        0.55, 1.24, 6.80, 1.55,
        [
            simple_para("Kubernetes", size_pt=44.0, color=TEXT_PRIMARY, bold=True, line_spacing_pct=102000),
            simple_para("(Minikube)", size_pt=36.0, color=CYAN, bold=True, line_spacing_pct=105000),
        ],
        name="MainTitle",
    )
    s1.add_text(
        0.55, 2.95, 6.70, 0.95,
        [
            simple_para(
                "Automated container orchestration, self-healing clusters, and shift-left DevOps pipelines — from local laptop to multi-cloud production.",
                size_pt=13.5, color=TEXT_LIGHT, line_spacing_pct=125000,
            ),
        ],
        name="HeroSubtitle",
    )

    # Metadata bar
    s1.add_card(0.55, 4.05, 6.65, 0.76, accent=K8S_BLUE, accent_pos="left", fill=BG_CARD_ALT, border=BORDER_CARD)
    s1.add_text(
        0.82, 4.14, 6.25, 0.58,
        [
            simple_para("Advanced Software Engineering  •  Tool Presentation", size_pt=11.0, color=TEXT_PRIMARY, bold=True, space_after_pt=2),
            simple_para("15-Minute Team Walkthrough  +  Live Minikube Demo  +  5-Minute Q&A", size_pt=10.0, color=TEXT_MUTED),
        ],
        anchor="ctr",
    )

    # Right Hero Visual Panel
    s1.add_card(7.52, 0.68, 5.26, 4.14, accent=K8S_BLUE, fill=BG_CARD_ALT, border=K8S_BLUE, border_pt=1.3, adj=4500)
    if "hero" in media_registry:
        fname, iw, ih = media_registry["hero"]
        ix, iy, iw_f, ih_f = fit_box_aspect(7.72, 0.90, 4.86, 2.86, iw, ih)
        s1.add_image(fname, ix, iy, iw_f, ih_f, border=BORDER_CARD, border_pt=1.0, round_adj=4000, name="HeroClusterImage")
    else:
        # Sleek vector fallback
        s1.add_shape(8.65, 1.25, 3.00, 2.15, prst="hexagon", fill=BG_BANNER, border=K8S_BLUE, border_pt=2.0,
                     paragraphs=[simple_para("K8s", size_pt=36, color=CYAN, bold=True, align="ctr")], anchor="ctr")

    # Hero telemetry footer pills inside right card
    s1.add_pill(7.72, 3.92, 1.54, 0.34, "Self-Healing", fill=BG_PANEL, border=EMERALD, text_color=EMERALD, size_pt=8.8)
    s1.add_pill(9.38, 3.92, 1.54, 0.34, "Auto-Scaling", fill=BG_PANEL, border=CYAN, text_color=CYAN, size_pt=8.8)
    s1.add_pill(11.04, 3.92, 1.54, 0.34, "Zero-Downtime", fill=BG_PANEL, border=AMBER, text_color=AMBER, size_pt=8.8)
    s1.add_text(
        7.72, 4.34, 4.86, 0.34,
        [simple_para("Control Plane  •  Worker Nodes  •  Minikube Local Parity", size_pt=9.5, color=TEXT_MUTED, align="ctr")],
        anchor="ctr",
    )

    # Bottom 5 Team Member Roster Cards
    team_cards = [
        ("MEMBER 1", "Intro & Purpose", "Slides 1–3  •  2.5 min", K8S_BLUE),
        ("MEMBER 2", "Architecture", "Slides 4–6  •  3.0 min", CYAN),
        ("MEMBER 3", "DevOps Pipeline", "Slides 7–9  •  3.0 min", EMERALD),
        ("MEMBER 4", "Live Demo", "Slides 10–11  •  4.0 min", AMBER),
        ("MEMBER 5", "Impact & Q&A", "Slides 12–15  •  2.5 min", ROSE),
    ]
    cw, gap = 2.31, 0.17
    for idx, (m_id, m_role, m_time, m_col) in enumerate(team_cards):
        cx = 0.55 + idx * (cw + gap)
        s1.add_card(cx, 5.18, cw, 1.48, accent=m_col, fill=BG_CARD, border=BORDER_CARD)
        s1.add_text(
            cx + 0.14, 5.36, cw - 0.28, 1.18,
            [
                simple_para(m_id, size_pt=9.5, color=m_col, bold=True, space_after_pt=4),
                simple_para(m_role, size_pt=13.5, color=TEXT_PRIMARY, bold=True, space_after_pt=6),
                simple_para(m_time, size_pt=9.5, color=TEXT_MUTED, font=FONT_MONO),
            ],
        )

    s1.set_notes([
        "SPEAKER: Member 1 | TIMING: 0:00 – 0:30 (30 sec)",
        "---",
        "• Welcome everyone! Today our 5-member team is presenting Kubernetes and Minikube.",
        "• Briefly introduce the 5 sections visible at the bottom: Problem & Overview (Member 1), Architecture & Minikube internals (Member 2), DevOps Pipeline & CI/CD integration (Member 3), a live terminal demo of our k8s-pulse web app on Minikube (Member 4), and real-world impact, trade-offs, and Q&A (Member 5).",
        "• Transition: Let's start with WHY Kubernetes exists in the first place.",
    ])
    slides.append(s1)

    # =======================================================================
    # SLIDE 2: THE PROBLEM — CONTAINER CHAOS VS ORCHESTRATION
    # =======================================================================
    s2 = SlideBuilder(2, total, transition="push")
    s2.add_chrome(
        "Member 1 • Intro & Purpose", K8S_BLUE,
        kicker="01 / The Problem Statement",
        title="Container Chaos vs. Automated Orchestration",
        subtitle="Containers solved packaging — but running dozens or hundreds in production introduces operational chaos.",
    )

    # Left Card: Without Orchestration
    s2.add_card(0.55, 1.56, 5.80, 4.40, accent=ROSE, fill=BG_CARD, border=BORDER_CARD)
    s2.add_pill(0.80, 1.80, 2.60, 0.30, "WITHOUT ORCHESTRATION", fill="2A121D", border=ROSE, text_color=ROSE, size_pt=8.5)
    s2.add_text(
        0.80, 2.18, 5.30, 0.40,
        [simple_para("Manual Container Management", size_pt=17.0, color=TEXT_PRIMARY, bold=True)],
    )
    problems = [
        ("Silent Crashes & Downtime", "When a container dies at 3 AM, someone must SSH in and manually restart it."),
        ("Painful Manual Scaling", "Traffic spikes overwhelm single containers; adding replicas needs brittle scripts."),
        ("Fragile Networking", "Dynamic container IPs break hardcoded addresses and manual load-balancer configs."),
        ("High-Risk Releases", "Deploying new versions causes downtime; rolling back broken code is slow and error-prone."),
    ]
    for i, (head, desc) in enumerate(problems):
        ry = 2.68 + i * 0.78
        s2.add_shape(
            0.80, ry + 0.06, 0.34, 0.34, prst="ellipse", fill="3B1323", border=ROSE, border_pt=1.0,
            paragraphs=[simple_para("!", size_pt=11, color=ROSE, bold=True, align="ctr")], anchor="ctr",
            pad_l=0, pad_r=0, pad_t=0, pad_b=0,
        )
        s2.add_text(
            1.26, ry, 4.90, 0.70,
            [
                simple_para(head, size_pt=11.5, color=TEXT_PRIMARY, bold=True, space_after_pt=1.5),
                simple_para(desc, size_pt=10.0, color=TEXT_MUTED, line_spacing_pct=112000),
            ],
        )

    # Center VS badge
    s2.add_shape(
        6.45, 3.50, 0.44, 0.44, prst="ellipse", fill=BG_BANNER, border=CYAN, border_pt=1.4,
        paragraphs=[simple_para("VS", size_pt=10.0, color=CYAN, bold=True, align="ctr")],
        anchor="ctr", pad_l=0, pad_r=0, pad_t=0, pad_b=0, name="VSBadge",
    )

    # Right Card: With Kubernetes
    s2.add_card(6.98, 1.56, 5.80, 4.40, accent=EMERALD, fill=BG_CARD, border=BORDER_CARD)
    s2.add_pill(7.23, 1.80, 2.25, 0.30, "WITH KUBERNETES", fill="0D2B24", border=EMERALD, text_color=EMERALD, size_pt=8.5)
    s2.add_text(
        7.23, 2.18, 5.30, 0.40,
        [simple_para("Declarative Orchestration", size_pt=17.0, color=TEXT_PRIMARY, bold=True)],
    )
    solutions = [
        ("Automated Self-Healing", "Control loops automatically restart failed containers and reschedule onto healthy nodes."),
        ("Elastic Horizontal Scaling", "Scale from 2 to 200 replicas in one command or automatically via CPU/memory metrics."),
        ("Built-In Service Discovery", "Stable DNS names & virtual IPs route traffic across dynamic, short-lived Pods."),
        ("Zero-Downtime Rollouts", "Gradual rolling updates with health probes and instant one-command rollbacks."),
    ]
    for i, (head, desc) in enumerate(solutions):
        ry = 2.68 + i * 0.78
        s2.add_shape(
            7.23, ry + 0.06, 0.34, 0.34, prst="ellipse", fill="0D2B24", border=EMERALD, border_pt=1.0,
            paragraphs=[simple_para("✓", size_pt=11, color=EMERALD, bold=True, align="ctr")], anchor="ctr",
            pad_l=0, pad_r=0, pad_t=0, pad_b=0,
        )
        s2.add_text(
            7.69, ry, 4.90, 0.70,
            [
                simple_para(head, size_pt=11.5, color=TEXT_PRIMARY, bold=True, space_after_pt=1.5),
                simple_para(desc, size_pt=10.0, color=TEXT_MUTED, line_spacing_pct=112000),
            ],
        )

    # Bottom insight strip
    s2.add_card(0.55, 6.14, 12.23, 0.64, accent=K8S_BLUE, accent_pos="left", fill=BG_BANNER, border=K8S_BLUE, border_pt=1.0)
    s2.add_text(
        0.82, 6.20, 11.75, 0.52,
        [make_para([
            make_run("Key Insight:  ", size_pt=11.5, color=CYAN, bold=True),
            make_run("Docker packages a single app cleanly — Kubernetes orchestrates fleets of containers reliably across machines.", size_pt=11.5, color=TEXT_PRIMARY),
        ], align="l", end_size_pt=11.5)],
        anchor="ctr",
    )

    s2.set_notes([
        "SPEAKER: Member 1 | TIMING: 0:30 – 1:30 (60 sec)",
        "---",
        "• Explain the gap between running 1 Docker container on a laptop vs. 50 microservices in production.",
        "• Contrast the left (manual restarts, manual scaling, IP churn, downtime deploys) with the right (Kubernetes self-healing, elastic scaling, built-in Service discovery, zero-downtime rollouts).",
        "• Emphasize the bottom takeaway: Docker and Kubernetes are partners, not rivals — Docker builds/runs containers, Kubernetes orchestrates them.",
    ])
    slides.append(s2)

    # =======================================================================
    # SLIDE 3: INTRODUCING KUBERNETES & MINIKUBE
    # =======================================================================
    s3 = SlideBuilder(3, total, transition="push")
    s3.add_chrome(
        "Member 1 • Intro & Purpose", K8S_BLUE,
        kicker="02 / Tool Overview",
        title="Introducing Kubernetes & Minikube",
        subtitle="Production-grade orchestration paired with a lightweight local cluster for fast, risk-free development.",
    )

    # Left Card: Kubernetes
    s3.add_card(0.55, 1.56, 5.92, 4.18, accent=K8S_BLUE, fill=BG_CARD, border=BORDER_CARD)
    s3.add_pill(0.80, 1.80, 2.55, 0.30, "PRODUCTION ORCHESTRATOR", fill=BG_BANNER, border=K8S_BLUE, text_color=CYAN, size_pt=8.5)
    s3.add_text(
        0.80, 2.18, 5.42, 0.72,
        [
            simple_para("Kubernetes (K8s)", size_pt=20.0, color=TEXT_PRIMARY, bold=True, space_after_pt=2),
            simple_para("Open-source orchestration platform born at Google, hosted by CNCF.", size_pt=10.5, color=TEXT_MUTED),
        ],
    )
    k8s_bullets = [
        ("Declarative YAML: ", "Declare your desired state; K8s continuously converges actual state."),
        ("Cluster Scheduling: ", "Distributes Pods across cloud or on-prem nodes based on CPU & RAM."),
        ("Built-In Resilience: ", "Self-healing, Services, ConfigMaps, Secrets, and rolling upgrades."),
        ("Industry Standard: ", "Unified API across AWS EKS, Google GKE, Azure AKS & bare metal."),
    ]
    s3.add_text(
        0.80, 3.00, 5.42, 2.55,
        [lead_bullet_para(a, b, bullet_color=K8S_BLUE, size_pt=11.0, space_after_pt=8.0) for a, b in k8s_bullets],
    )

    # Right Card: Minikube
    s3.add_card(6.86, 1.56, 5.92, 4.18, accent=CYAN, fill=BG_CARD, border=BORDER_CARD)
    s3.add_pill(7.11, 1.80, 2.40, 0.30, "LOCAL KUBERNETES ENGINE", fill="0E2A3A", border=CYAN, text_color=CYAN, size_pt=8.5)
    s3.add_text(
        7.11, 2.18, 5.42, 0.72,
        [
            simple_para("Minikube", size_pt=20.0, color=TEXT_PRIMARY, bold=True, space_after_pt=2),
            simple_para("Official single-node Kubernetes cluster running right on your laptop.", size_pt=10.5, color=TEXT_MUTED),
        ],
    )
    mk_bullets = [
        ("Zero Cloud Cost: ", "Boots a real K8s cluster inside Docker or a lightweight VM in ~60 sec."),
        ("100% Real K8s API: ", "Runs identical kubectl commands, Deployments, Services, and Probes."),
        ("Curated Addons: ", "Enable dashboard, metrics-server, and NGINX Ingress in one command."),
        ("Safe Sandbox: ", "Break Pods, test rollbacks, and validate YAML before pushing to Git."),
    ]
    s3.add_text(
        7.11, 3.00, 5.42, 2.55,
        [lead_bullet_para(a, b, bullet_color=CYAN, size_pt=11.0, space_after_pt=8.0) for a, b in mk_bullets],
    )

    # Bottom Synergy Banner
    s3.add_card(0.55, 5.94, 12.23, 0.84, accent=EMERALD, accent_pos="left", fill=BG_CARD_ALT, border=EMERALD, border_pt=1.0)
    s3.add_pill(0.85, 6.17, 2.85, 0.38, "1. Build & Test on Minikube", fill=BG_PANEL, border=CYAN, text_color=CYAN, size_pt=9.5)
    s3.add_arrow(3.84, 6.22, 0.42, 0.28, direction="right", fill=EMERALD)
    s3.add_pill(4.40, 6.17, 2.85, 0.38, "2. Identical YAML Manifests", fill=BG_PANEL, border=EMERALD, text_color=EMERALD, size_pt=9.5)
    s3.add_arrow(7.39, 6.22, 0.42, 0.28, direction="right", fill=EMERALD)
    s3.add_pill(7.95, 6.17, 2.95, 0.38, "3. Deploy to Production K8s", fill=BG_BANNER, border=K8S_BLUE, text_color=TEXT_PRIMARY, size_pt=9.5)
    s3.add_text(
        11.02, 6.12, 1.65, 0.48,
        [simple_para("True Env\nParity", size_pt=9.5, color=EMERALD, bold=True, align="ctr")],
        anchor="ctr",
    )

    s3.set_notes([
        "SPEAKER: Member 1 | TIMING: 1:30 – 2:30 (60 sec)",
        "---",
        "• Explain that 'K8s' is a numeronym (K + 8 letters + s) originally inspired by Google's internal Borg system and donated to the CNCF in 2014.",
        "• Introduce Minikube as the official local Kubernetes tool: instead of paying for AWS EKS or provisioning 3 VMs just to learn or test, Minikube runs a genuine single-node cluster on a laptop.",
        "• Highlight the synergy bar at the bottom: the exact same YAML manifests work on Minikube and production clouds.",
        "• Handoff: 'Now I'll hand over to Member 2 to unpack how Kubernetes and Minikube work under the hood.'",
    ])
    slides.append(s3)

    # =======================================================================
    # SLIDE 4: KUBERNETES ARCHITECTURE DIAGRAM
    # =======================================================================
    s4 = SlideBuilder(4, total, transition="push")
    s4.add_chrome(
        "Member 2 • Architecture", CYAN,
        kicker="03 / Technical Architecture",
        title="Kubernetes Cluster Architecture",
        subtitle="Separation of concerns: the Control Plane makes global decisions while Worker Nodes execute containerized Pods.",
    )

    # Top User / kubectl Entry Pill
    s4.add_card(0.55, 1.54, 5.45, 0.72, accent=CYAN, accent_pos="left", fill=BG_BANNER, border=CYAN, border_pt=1.0)
    s4.add_text(
        0.78, 1.60, 5.10, 0.60,
        [
            simple_para("Developer / CI Pipeline  →  kubectl / REST API", size_pt=11.0, color=TEXT_PRIMARY, bold=True, space_after_pt=1),
            simple_para("Sends declarative YAML manifests (Deployments, Services, ConfigMaps)", size_pt=9.5, color=CYAN),
        ],
        anchor="ctr",
    )
    s4.add_arrow(1.90, 2.30, 0.30, 0.24, direction="down", fill=CYAN)

    # CONTROL PLANE Outer Box
    s4.add_card(0.55, 2.58, 5.45, 4.18, accent=None, fill=BG_PANEL, border=K8S_BLUE, border_pt=1.8, adj=3500)
    s4.add_shape(
        0.55, 2.58, 5.45, 0.44, prst="rect", fill=K8S_BLUE, border=None,
        paragraphs=[simple_para("CONTROL PLANE  (Cluster Brain)", size_pt=11.0, color=TEXT_PRIMARY, bold=True, align="ctr")],
        anchor="ctr", name="CPHeader",
    )

    cp_tiles = [
        (0.75, 3.18, "kube-apiserver", K8S_BLUE, "Front-door REST API.\nValidates, authenticates & routes all cluster traffic."),
        (3.38, 3.18, "etcd", AMBER, "Distributed key-value store.\nSingle source of truth for desired & live cluster state."),
        (0.75, 4.96, "kube-scheduler", CYAN, "Watches unassigned Pods.\nPicks optimal Worker Node by CPU, RAM & constraints."),
        (3.38, 4.96, "controller-manager", EMERALD, "Runs reconciliation loops.\nKeeps actual Pod count & node state matching YAML."),
    ]
    for tx, ty, tname, tcol, tdesc in cp_tiles:
        s4.add_card(tx, ty, 2.42, 1.58, accent=tcol, fill=BG_CARD, border=BORDER_CARD, adj=6000)
        s4.add_text(
            tx + 0.12, ty + 0.16, 2.18, 1.32,
            [
                simple_para(tname, size_pt=11.0, color=tcol, bold=True, font=FONT_MONO, space_after_pt=4),
                simple_para(tdesc, size_pt=9.3, color=TEXT_LIGHT, line_spacing_pct=116000),
            ],
        )

    # Center Connector Arrow (Control Plane -> Worker Node)
    s4.add_arrow(6.14, 4.30, 0.62, 0.42, direction="right", fill=CYAN)
    s4.add_text(
        6.04, 4.76, 0.82, 0.45,
        [simple_para("Watch &\nSync", size_pt=8.5, color=CYAN, bold=True, align="ctr")],
    )

    # WORKER NODE Outer Box
    s4.add_card(6.88, 1.54, 5.90, 5.22, accent=None, fill=BG_PANEL, border=EMERALD, border_pt=1.8, adj=3500)
    s4.add_shape(
        6.88, 1.54, 5.90, 0.44, prst="rect", fill=EMERALD, border=None,
        paragraphs=[simple_para("WORKER NODE  (Application Execution)", size_pt=11.0, color=BG_DARK, bold=True, align="ctr")],
        anchor="ctr", name="WNHeader",
    )

    # 3 Node Agent Tiles
    wn_agents = [
        (7.08, 2.14, "kubelet", EMERALD, "Node agent; ensures Pod containers stay running & healthy."),
        (8.96, 2.14, "kube-proxy", CYAN, "Maintains network rules & routes Service traffic to Pods."),
        (10.84, 2.14, "containerd", AMBER, "CRI runtime; pulls images & executes Linux containers."),
    ]
    for ax, ay, aname, acol, adesc in wn_agents:
        s4.add_card(ax, ay, 1.74, 1.40, accent=acol, fill=BG_CARD, border=BORDER_CARD, adj=6000)
        s4.add_text(
            ax + 0.10, ay + 0.16, 1.54, 1.15,
            [
                simple_para(aname, size_pt=10.5, color=acol, bold=True, font=FONT_MONO, space_after_pt=4),
                simple_para(adesc, size_pt=8.8, color=TEXT_LIGHT, line_spacing_pct=114000),
            ],
        )

    # Down arrow to Pods
    s4.add_arrow(9.68, 3.60, 0.30, 0.24, direction="down", fill=EMERALD)

    # Scheduled Application Pods Pool
    s4.add_card(7.08, 3.90, 5.50, 2.66, accent=None, fill=BG_CARD_ALT, border=BORDER_MUTED, border_pt=1.1, dash="dash", adj=4500)
    s4.add_text(
        7.24, 3.98, 5.18, 0.30,
        [simple_para("SCHEDULED APPLICATION PODS  (Isolated Network & Storage)", size_pt=9.0, color=TEXT_MUTED, bold=True)],
    )

    pod_specs = [
        ("Pod 1", "k8s-pulse-a1", "10.244.0.5:8080", K8S_BLUE),
        ("Pod 2", "k8s-pulse-b2", "10.244.0.6:8080", K8S_BLUE),
        ("Pod 3", "k8s-pulse-c3", "10.244.0.7:8080", EMERALD),
    ]
    for idx, (plbl, pname, pip, pcol) in enumerate(pod_specs):
        px = 7.24 + idx * 1.77
        s4.add_card(px, 4.38, 1.63, 1.98, accent=pcol, fill=BG_PANEL, border=pcol, border_pt=1.1, adj=6500)
        s4.add_text(
            px + 0.10, 4.54, 1.43, 0.56,
            [
                simple_para(plbl, size_pt=11.0, color=TEXT_PRIMARY, bold=True, align="ctr"),
                simple_para(pname, size_pt=8.3, color=CYAN, font=FONT_MONO, align="ctr"),
            ],
        )
        s4.add_shape(
            px + 0.14, 5.18, 1.35, 0.52, prst="roundRect", fill=BG_CARD, border=BORDER_CARD, adj=12000,
            paragraphs=[simple_para("App Container\n" + pip, size_pt=7.8, color=TEXT_LIGHT, font=FONT_MONO, align="ctr")],
            anchor="ctr", pad_l=0.03, pad_r=0.03, pad_t=0.02, pad_b=0.02,
        )
        s4.add_pill(px + 0.24, 5.84, 1.15, 0.30, "● Running", fill="0D2B24", border=EMERALD, text_color=EMERALD, size_pt=8.0)

    s4.set_notes([
        "SPEAKER: Member 2 | TIMING: 2:30 – 3:40 (70 sec)",
        "---",
        "• Walk left-to-right across the architecture diagram: every kubectl command hits kube-apiserver first — nothing talks directly to etcd except the API server.",
        "• Control Plane = brain: apiserver (gateway), etcd (state DB), scheduler (placement), controller-manager (self-healing loops).",
        "• Worker Node = muscle: kubelet receives PodSpecs from the apiserver and tells containerd to start containers; kube-proxy manages Service routing.",
        "• Mention that in production you have multiple Worker Nodes and replicated Control Planes for High Availability.",
    ])
    slides.append(s4)

    # =======================================================================
    # SLIDE 5: CORE OBJECTS & DECLARATIVE RECONCILIATION
    # =======================================================================
    s5 = SlideBuilder(5, total, transition="push")
    s5.add_chrome(
        "Member 2 • Architecture", CYAN,
        kicker="04 / Core Abstractions",
        title="Core Objects & Declarative Reconciliation",
        subtitle="You declare WHAT state you want via Kubernetes objects; controllers continuously reconcile reality to match.",
    )

    # Left Column: Object Hierarchy Stack
    s5.add_card(0.55, 1.54, 6.20, 5.24, accent=K8S_BLUE, fill=BG_CARD_ALT, border=BORDER_CARD)
    s5.add_text(
        0.78, 1.72, 5.75, 0.34,
        [simple_para("Core Workload Object Stack", size_pt=14.0, color=TEXT_PRIMARY, bold=True)],
    )

    stack_items = [
        ("Service", CYAN, "Stable virtual IP / NodePort & DNS load-balancing across matching Pods."),
        ("Deployment", K8S_BLUE, "Manages declarative updates, scaling, and revision history (v1.0 → v2.0)."),
        ("ReplicaSet", INDIGO, "Guarantees an exact number of identical Pod replicas stay alive."),
        ("Pod", EMERALD, "Smallest deployable unit; wraps 1+ containers sharing network & volumes."),
    ]
    for idx, (obj_name, col, desc) in enumerate(stack_items):
        oy = 2.16 + idx * 0.90
        s5.add_card(0.78, oy, 5.74, 0.72, accent=col, accent_pos="left", fill=BG_PANEL, border=BORDER_CARD, adj=6000)
        s5.add_pill(0.96, oy + 0.18, 1.48, 0.36, obj_name, fill=BG_CARD, border=col, text_color=col, size_pt=10.0, font=FONT_MONO)
        s5.add_text(
            2.58, oy + 0.08, 3.82, 0.56,
            [simple_para(desc, size_pt=9.6, color=TEXT_LIGHT, line_spacing_pct=112000)],
            anchor="ctr",
        )
        if idx < len(stack_items) - 1:
            s5.add_arrow(1.62, oy + 0.73, 0.18, 0.15, direction="down", fill=TEXT_MUTED)

    # ConfigMap & Secret Companion Bar
    s5.add_card(0.78, 5.84, 5.74, 0.74, accent=AMBER, accent_pos="left", fill="1E1B18", border=AMBER, border_pt=1.0)
    s5.add_text(
        0.98, 5.90, 5.42, 0.62,
        [
            simple_para("ConfigMap & Secret  (Decoupled Configuration)", size_pt=10.5, color=AMBER, bold=True, space_after_pt=2),
            simple_para("Inject env vars & credentials into Pods without rebuilding Docker images.", size_pt=9.3, color=TEXT_LIGHT),
        ],
        anchor="ctr",
    )

    # Right Column: Reconciliation Control Loop
    s5.add_card(7.00, 1.54, 5.78, 5.24, accent=EMERALD, fill=BG_CARD_ALT, border=BORDER_CARD)
    s5.add_text(
        7.24, 1.72, 5.30, 0.34,
        [simple_para("The Declarative Reconciliation Loop", size_pt=14.0, color=TEXT_PRIMARY, bold=True)],
    )

    loop_steps = [
        ("1", "Desired State (YAML)", K8S_BLUE, "replicas: 3, image: k8s-pulse:v1.0 saved in etcd."),
        ("2", "Observe Actual State", CYAN, "Controller watches kube-apiserver: only 2 Pods running!"),
        ("3", "Compute Drift (Diff)", AMBER, "Desired (3) ≠ Actual (2)  →  1 missing replica detected."),
        ("4", "Act & Converge", EMERALD, "Creates replacement Pod automatically until Actual == Desired."),
    ]
    for idx, (num, stitle, scol, sdesc) in enumerate(loop_steps):
        ly = 2.18 + idx * 0.92
        s5.add_card(7.24, ly, 5.30, 0.72, accent=None, fill=BG_PANEL, border=scol, border_pt=1.1, adj=6000)
        s5.add_shape(
            7.40, ly + 0.16, 0.40, 0.40, prst="ellipse", fill=scol, border=None,
            paragraphs=[simple_para(num, size_pt=11.0, color=BG_DARK, bold=True, align="ctr")],
            anchor="ctr", pad_l=0, pad_r=0, pad_t=0, pad_b=0,
        )
        s5.add_text(
            7.94, ly + 0.08, 4.48, 0.56,
            [
                simple_para(stitle, size_pt=10.8, color=TEXT_PRIMARY, bold=True, space_after_pt=1),
                simple_para(sdesc, size_pt=9.4, color=TEXT_MUTED),
            ],
            anchor="ctr",
        )
        if idx < len(loop_steps) - 1:
            s5.add_arrow(9.78, ly + 0.74, 0.20, 0.16, direction="down", fill=scol)

    # Bottom takeaway inside right panel
    s5.add_card(7.24, 5.92, 5.30, 0.66, accent=EMERALD, accent_pos="left", fill=BG_BANNER, border=EMERALD, border_pt=1.0)
    s5.add_text(
        7.46, 5.98, 4.96, 0.54,
        [simple_para("Continuous Observe → Diff → Act loop is what powers self-healing, scaling, and rollouts.", size_pt=9.8, color=TEXT_PRIMARY, bold=True)],
        anchor="ctr",
    )

    s5.set_notes([
        "SPEAKER: Member 2 | TIMING: 3:40 – 4:40 (60 sec)",
        "---",
        "• Explain the object hierarchy on the left: we almost never create bare Pods directly. We define a Deployment, which creates a ReplicaSet, which maintains Pods, exposed by a Service.",
        "• Highlight ConfigMaps & Secrets: keep environment settings separate from container images.",
        "• Walk through the Reconciliation Loop on the right like a thermostat: set 72°F (Desired YAML), measure room temp (Actual State), turn on AC/heat (Act) until converged. Member 4 will prove this live by killing a Pod!",
    ])
    slides.append(s5)

    # =======================================================================
    # SLIDE 6: HOW MINIKUBE WORKS
    # =======================================================================
    s6 = SlideBuilder(6, total, transition="push")
    s6.add_chrome(
        "Member 2 • Architecture", CYAN,
        kicker="05 / Local Cluster Internals",
        title="How Minikube Works on Your Laptop",
        subtitle="Packages both Control Plane and Worker Node into a single lightweight container or VM with plug-and-play addons.",
    )

    # Left: Nested Single-Node Architecture Diagram
    s6.add_card(0.55, 1.54, 7.65, 5.24, accent=None, fill=BG_CARD_ALT, border=BORDER_MUTED, border_pt=1.5, adj=3500)
    s6.add_text(
        0.78, 1.66, 7.20, 0.30,
        [simple_para("DEVELOPER HOST MACHINE  (Windows / macOS / Linux)", size_pt=9.5, color=TEXT_MUTED, bold=True)],
    )

    # Inner Minikube Cluster Box
    s6.add_card(0.78, 2.04, 7.19, 3.74, accent=None, fill=BG_PANEL, border=CYAN, border_pt=1.6, adj=4000)
    s6.add_shape(
        0.78, 2.04, 7.19, 0.40, prst="rect", fill=CYAN, border=None,
        paragraphs=[simple_para("MINIKUBE SINGLE-NODE CLUSTER  (minikube start)", size_pt=10.5, color=BG_DARK, bold=True, align="ctr")],
        anchor="ctr",
    )

    # Control Plane sub-box inside Minikube
    s6.add_card(0.98, 2.58, 3.26, 2.15, accent=K8S_BLUE, fill=BG_CARD, border=K8S_BLUE, border_pt=1.0)
    s6.add_text(
        1.12, 2.72, 2.98, 1.90,
        [
            simple_para("Control Plane Processes", size_pt=11.0, color=K8S_BLUE, bold=True, space_after_pt=6),
            simple_para("• kube-apiserver (6443)", size_pt=9.8, color=TEXT_LIGHT, font=FONT_MONO, space_after_pt=4),
            simple_para("• etcd (local state DB)", size_pt=9.8, color=TEXT_LIGHT, font=FONT_MONO, space_after_pt=4),
            simple_para("• kube-scheduler", size_pt=9.8, color=TEXT_LIGHT, font=FONT_MONO, space_after_pt=4),
            simple_para("• kube-controller-manager", size_pt=9.8, color=TEXT_LIGHT, font=FONT_MONO),
        ],
    )

    # Connector inside Minikube
    s6.add_arrow(4.30, 3.52, 0.16, 0.24, direction="right", fill=CYAN)

    # Worker sub-box inside Minikube
    s6.add_card(4.52, 2.58, 3.25, 2.15, accent=EMERALD, fill=BG_CARD, border=EMERALD, border_pt=1.0)
    s6.add_text(
        4.66, 2.72, 2.98, 1.90,
        [
            simple_para("Worker Runtime & Pods", size_pt=11.0, color=EMERALD, bold=True, space_after_pt=6),
            simple_para("• kubelet + kube-proxy", size_pt=9.8, color=TEXT_LIGHT, font=FONT_MONO, space_after_pt=4),
            simple_para("• containerd / Docker CRI", size_pt=9.8, color=TEXT_LIGHT, font=FONT_MONO, space_after_pt=4),
            simple_para("• Local k8s-pulse Pods", size_pt=9.8, color=CYAN, font=FONT_MONO, space_after_pt=4),
            simple_para("• NodePort :30080 exposed", size_pt=9.8, color=AMBER, font=FONT_MONO),
        ],
    )

    # Built-in Addons Strip inside Minikube
    s6.add_text(
        0.98, 4.86, 6.80, 0.24,
        [simple_para("BUILT-IN 1-COMMAND ADDONS  (minikube addons enable <name>)", size_pt=8.5, color=TEXT_MUTED, bold=True)],
    )
    addons = [("Dashboard UI", K8S_BLUE), ("Metrics Server", EMERALD), ("NGINX Ingress", CYAN), ("Local Registry", AMBER)]
    for idx, (aname, acol) in enumerate(addons):
        s6.add_pill(0.98 + idx * 1.72, 5.18, 1.62, 0.40, aname, fill=BG_CARD, border=acol, text_color=acol, size_pt=9.0)

    # Driver Layer at Bottom of Host Box
    s6.add_card(0.78, 5.94, 7.19, 0.68, accent=AMBER, accent_pos="left", fill=BG_CARD, border=BORDER_CARD)
    s6.add_text(
        1.00, 6.00, 6.85, 0.56,
        [
            simple_para("Isolation Driver Layer", size_pt=10.5, color=AMBER, bold=True, space_after_pt=1),
            simple_para("Docker Engine (Fastest / Recommended)  •  VirtualBox  •  Hyper-V  •  KVM2  •  QEMU", size_pt=9.3, color=TEXT_LIGHT),
        ],
        anchor="ctr",
    )

    # Right Column: 4 Key Developer Workflows
    dev_cards = [
        ("Bootstrap in ~60s", K8S_BLUE, "minikube start --driver=docker", "Provisions a full K8s node & configures kubectl context automatically."),
        ("Offline Image Load", CYAN, "minikube image load k8s-pulse:v1", "Test local Docker images inside the cluster without pushing to Docker Hub."),
        ("Direct Browser Access", EMERALD, "minikube service k8s-pulse-svc --url", "Creates an instant tunnel to inspect NodePort apps locally."),
        ("Zero-Waste Cleanup", AMBER, "minikube stop  /  minikube delete", "Pause or wipe the entire cluster in seconds to reclaim laptop RAM."),
    ]
    for idx, (title_c, col, cmd, desc) in enumerate(dev_cards):
        cy = 1.54 + idx * 1.33
        s6.add_card(8.45, cy, 4.33, 1.22, accent=col, accent_pos="left", fill=BG_CARD, border=BORDER_CARD)
        s6.add_text(
            8.66, cy + 0.10, 3.98, 0.28,
            [simple_para(title_c, size_pt=11.0, color=TEXT_PRIMARY, bold=True)],
        )
        s6.add_shape(
            8.66, cy + 0.40, 3.98, 0.30, prst="roundRect", fill=BG_TERMINAL, border=BORDER_SUBTLE, adj=12000,
            paragraphs=[simple_para("$ " + cmd, size_pt=8.2, color=col, font=FONT_MONO)],
            anchor="ctr", pad_l=0.08, pad_r=0.06, pad_t=0.01, pad_b=0.01,
        )
        s6.add_text(
            8.66, cy + 0.74, 3.98, 0.42,
            [simple_para(desc, size_pt=8.8, color=TEXT_MUTED, line_spacing_pct=112000)],
        )

    s6.set_notes([
        "SPEAKER: Member 2 | TIMING: 4:40 – 5:30 (50 sec)",
        "---",
        "• Explain how Minikube collapses the Control Plane and Worker Node from Slide 4 into one node running inside a Docker container (or VM) on your laptop.",
        "• Highlight the 4 built-in addons: metrics-server enables Horizontal Pod Autoscaling locally; dashboard gives a visual cluster UI.",
        "• Point out `minikube image load` on the right — that's super handy for offline demos and fast dev loops.",
        "• Handoff: 'Now Member 3 will connect this to the big picture: where Minikube and Kubernetes fit in the DevOps pipeline.'",
    ])
    slides.append(s6)

    # =======================================================================
    # SLIDE 7: DEVOPS LIFECYCLE & STAGE FIT
    # =======================================================================
    s7 = SlideBuilder(7, total, transition="push")
    s7.add_chrome(
        "Member 3 • DevOps Pipeline", EMERALD,
        kicker="06 / DevOps Lifecycle Fit",
        title="Where Kubernetes & Minikube Fit in DevOps",
        subtitle="Minikube shifts Kubernetes left into Code, Build & Test; Production Kubernetes anchors Deploy & Operate.",
    )

    # Top 6-Stage Pipeline Chevron Strip
    stages = [
        ("1. PLAN", "Requirements\n& Specs", BORDER_MUTED, TEXT_MUTED, None, None),
        ("2. CODE", "App Code,\nYAML & Docker", CYAN, TEXT_PRIMARY, "MINIKUBE", CYAN),
        ("3. BUILD", "Containerize\n& Tag Images", CYAN, TEXT_PRIMARY, "MINIKUBE", CYAN),
        ("4. TEST", "Local Probes\n& Integration", CYAN, TEXT_PRIMARY, "MINIKUBE", CYAN),
        ("5. DEPLOY", "Rollouts &\nGitOps Sync", K8S_BLUE, TEXT_PRIMARY, "KUBERNETES ★", K8S_BLUE),
        ("6. OPERATE", "Self-Heal, HPA\n& Observe", EMERALD, TEXT_PRIMARY, "KUBERNETES ★", EMERALD),
    ]
    sw = 1.97
    sgap = 0.08
    for idx, (st_name, st_desc, scol, tcol, badge, bcol) in enumerate(stages):
        sx = 0.55 + idx * (sw + sgap)
        is_primary = badge is not None
        fill_c = BG_BANNER if st_name == "5. DEPLOY" else (BG_CARD if is_primary else BG_CARD_ALT)
        s7.add_shape(
            sx, 1.62, sw, 1.56, prst="chevron" if idx > 0 else "homePlate",
            fill=fill_c, border=scol, border_pt=1.8 if is_primary else 1.0, adj=18000,
            paragraphs=[
                simple_para(st_name, size_pt=11.0, color=scol if is_primary else TEXT_MUTED, bold=True, align="ctr", space_after_pt=4),
                simple_para(st_desc, size_pt=9.2, color=tcol, align="ctr", line_spacing_pct=115000),
            ],
            anchor="ctr", pad_l=0.22 if idx > 0 else 0.12, pad_r=0.18,
            name=f"Stage{idx+1}",
        )
        if badge and bcol:
            s7.add_pill(sx + 0.16, 3.26, sw - 0.32, 0.30, badge, fill=BG_PANEL, border=bcol, text_color=bcol, size_pt=8.2)

    # Two Deep-Dive Explanation Cards
    s7.add_card(0.55, 3.74, 5.95, 2.24, accent=CYAN, fill=BG_CARD, border=BORDER_CARD)
    s7.add_text(
        0.80, 3.92, 5.45, 1.92,
        [
            simple_para("Shift-Left Stages: Code, Build & Test (Minikube)", size_pt=13.5, color=CYAN, bold=True, space_after_pt=8),
            lead_bullet_para("Early Manifest Validation: ", "Catch broken YAML, port mismatches, and failing /healthz probes locally.", bullet_color=CYAN, size_pt=10.5, space_after_pt=6),
            lead_bullet_para("Zero 'Works on My Machine': ", "Developers test inside a real K8s API rather than relying on plain local scripts.", bullet_color=CYAN, size_pt=10.5, space_after_pt=6),
            lead_bullet_para("Faster PR Feedback: ", "Eliminates slow trial-and-error pushes against shared staging clusters.", bullet_color=CYAN, size_pt=10.5, space_after_pt=0),
        ],
    )

    s7.add_card(6.83, 3.74, 5.95, 2.24, accent=K8S_BLUE, fill=BG_CARD, border=BORDER_CARD)
    s7.add_text(
        7.08, 3.92, 5.45, 1.92,
        [
            simple_para("Primary Home: Deploy & Operate (Kubernetes)", size_pt=13.5, color=TEXT_PRIMARY, bold=True, space_after_pt=8),
            lead_bullet_para("Automated Delivery: ", "Orchestrates rolling, blue/green, and canary releases with zero downtime.", bullet_color=K8S_BLUE, size_pt=10.5, space_after_pt=6),
            lead_bullet_para("Autonomous Operations: ", "Continuous reconciliation heals crashed Pods and scales replicas automatically.", bullet_color=EMERALD, size_pt=10.5, space_after_pt=6),
            lead_bullet_para("Unified Runtime Target: ", "CI/CD pipelines deploy to one standard API regardless of cloud provider.", bullet_color=K8S_BLUE, size_pt=10.5, space_after_pt=0),
        ],
    )

    # Bottom Takeaway Strip
    s7.add_card(0.55, 6.14, 12.23, 0.64, accent=EMERALD, accent_pos="left", fill=BG_BANNER, border=EMERALD, border_pt=1.0)
    s7.add_text(
        0.82, 6.20, 11.75, 0.52,
        [make_para([
            make_run("DevOps Takeaway:  ", size_pt=11.0, color=EMERALD, bold=True),
            make_run("Kubernetes is not just a deployment target — with Minikube, it bridges local development and production operations.", size_pt=11.0, color=TEXT_PRIMARY),
        ], end_size_pt=11.0)],
        anchor="ctr",
    )

    s7.set_notes([
        "SPEAKER: Member 3 | TIMING: 5:30 – 6:30 (60 sec)",
        "---",
        "• Crucial DevOps Pipeline slide! Point to the 6-stage lifecycle strip at the top.",
        "• Emphasize the dual fit: Production Kubernetes primarily owns DEPLOY and OPERATE (automated rollouts, self-healing, autoscaling), while Minikube pulls Kubernetes left into CODE, BUILD, and TEST.",
        "• Explain 'Shift-Left': catching a misconfigured readiness probe on your laptop in 10 seconds costs nothing; catching it in production costs downtime.",
    ])
    slides.append(s7)

    # =======================================================================
    # SLIDE 8: END-TO-END CI/CD TOOL INTERACTIONS DIAGRAM
    # =======================================================================
    s8 = SlideBuilder(8, total, transition="push")
    s8.add_chrome(
        "Member 3 • DevOps Pipeline", EMERALD,
        kicker="07 / Ecosystem Integration",
        title="End-to-End CI/CD Tool Interactions",
        subtitle="Kubernetes acts as the declarative runtime hub connecting Source Control, CI builders, Registries, GitOps CD, and Observability.",
    )

    # 6 Pipeline Nodes Across Top
    pipe_nodes = [
        ("1. SOURCE", "Git / GitHub", TEXT_MUTED, "App source,\nDockerfile &\nK8s YAML"),
        ("2. CI BUILD", "GitHub Actions\n/ Jenkins", CYAN, "Lint, tests &\ndocker build\nimage:v2.0"),
        ("3. REGISTRY", "Docker Hub\n/ GHCR", INDIGO, "Immutable\nversioned\nOCI images"),
        ("4. CD / GITOPS", "ArgoCD\n/ Helm", AMBER, "Packages charts\n& syncs Git\nto cluster"),
        ("5. RUNTIME ★", "Kubernetes\nCluster", K8S_BLUE, "Pulls image,\nRolling Update\n& Self-Heals"),
        ("6. OBSERVE", "Prometheus\n/ Grafana", EMERALD, "Scrapes metrics,\ndashboards &\nHPA alerts"),
    ]
    nw, ngap = 1.76, 0.334
    for idx, (stage_lbl, tool_name, col, desc) in enumerate(pipe_nodes):
        nx = 0.55 + idx * (nw + ngap)
        is_k8s = idx == 4
        s8.add_card(
            nx, 1.66, nw, 2.72,
            accent=col, fill=BG_BANNER if is_k8s else BG_CARD,
            border=col if is_k8s else BORDER_CARD, border_pt=2.0 if is_k8s else 1.0,
        )
        s8.add_text(
            nx + 0.10, 1.82, nw - 0.20, 2.45,
            [
                simple_para(stage_lbl, size_pt=8.3, color=col, bold=True, align="ctr", space_after_pt=6),
                simple_para(tool_name, size_pt=12.0, color=TEXT_PRIMARY, bold=True, align="ctr", space_after_pt=8, line_spacing_pct=108000),
                simple_para(desc, size_pt=9.2, color=TEXT_LIGHT, align="ctr", line_spacing_pct=118000),
            ],
        )
        if idx < len(pipe_nodes) - 1:
            s8.add_arrow(nx + nw + 0.05, 2.86, 0.23, 0.30, direction="right", fill=CYAN if idx < 4 else EMERALD)

    # Upward connector from Shift-Left box into Source (Git)
    s8.add_arrow(1.28, 4.46, 0.28, 0.28, direction="up", fill=CYAN)
    s8.add_text(1.62, 4.44, 1.90, 0.30, [simple_para("git push (verified!)", size_pt=8.8, color=CYAN, bold=True, font=FONT_MONO)])

    # Feedback arrow from Observe back to K8s (HPA)
    s8.add_text(9.05, 4.44, 3.70, 0.30, [simple_para("← Metrics feed HPA Auto-Scaling & Alerts", size_pt=8.8, color=EMERALD, bold=True, align="r")])

    # Bottom Shift-Left Minikube Loop Panel
    s8.add_card(0.55, 4.82, 12.23, 1.92, accent=None, fill=BG_PANEL, border=CYAN, border_pt=1.3, dash="dash", adj=4000)
    s8.add_pill(0.80, 5.00, 3.65, 0.32, "SHIFT-LEFT DEVELOPER LOOP  (MINIKUBE)", fill="0E2A3A", border=CYAN, text_color=CYAN, size_pt=8.8)
    s8.add_text(
        4.60, 5.02, 7.95, 0.30,
        [simple_para("Run locally before opening a Pull Request to keep main green and CI builds fast", size_pt=9.8, color=TEXT_MUTED, align="r")],
    )

    local_steps = [
        ("Edit Code & YAML", "App + Deployment", CYAN),
        ("Build Local Image", "docker build", INDIGO),
        ("Deploy to Minikube", "kubectl apply", K8S_BLUE),
        ("Verify Health & Rollout", "Probes & Scaling", EMERALD),
    ]
    lw = 2.60
    for idx, (lt, ld, lc) in enumerate(local_steps):
        lx = 0.80 + idx * 3.04
        s8.add_card(lx, 5.48, lw, 1.04, accent=lc, accent_pos="left", fill=BG_CARD, border=BORDER_CARD)
        s8.add_text(
            lx + 0.18, 5.56, lw - 0.28, 0.88,
            [
                simple_para(lt, size_pt=10.5, color=TEXT_PRIMARY, bold=True, space_after_pt=3),
                simple_para(ld, size_pt=9.2, color=lc, font=FONT_MONO),
            ],
            anchor="ctr",
        )
        if idx < len(local_steps) - 1:
            s8.add_arrow(lx + lw + 0.08, 5.88, 0.28, 0.24, direction="right", fill=CYAN)

    s8.set_notes([
        "SPEAKER: Member 3 | TIMING: 6:30 – 7:40 (70 sec)",
        "---",
        "• Walk cleanly through the 6-box CI/CD chain from left to right:",
        "  1. Developer pushes code + Kubernetes YAML to GitHub.",
        "  2. CI (GitHub Actions or Jenkins) runs tests and builds an immutable Docker image.",
        "  3. Image is pushed to a Container Registry (Docker Hub / GHCR).",
        "  4. CD (Helm + ArgoCD) detects the new version in Git and syncs manifests to Kubernetes.",
        "  5. Kubernetes pulls the image and executes a zero-downtime rolling update.",
        "  6. Prometheus & Grafana monitor live Pods and can even feed metrics back to Kubernetes HPA.",
        "• Highlight the bottom dashed Shift-Left box: Minikube lets devs test steps 1–5 locally BEFORE pushing to Git.",
    ])
    slides.append(s8)

    # =======================================================================
    # SLIDE 9: WHY KUBERNETES AT DEPLOY & OPERATE?
    # =======================================================================
    s9 = SlideBuilder(9, total, transition="push")
    s9.add_chrome(
        "Member 3 • DevOps Pipeline", EMERALD,
        kicker="08 / Pipeline Value Drivers",
        title="Why Kubernetes Excels at Deploy & Operate",
        subtitle="Four concrete DevOps capabilities that replace manual release scripts with repeatable, low-risk automation.",
    )

    pillars = [
        (
            0.55, 1.58, K8S_BLUE, "01", "Declarative IaC & GitOps",
            [
                ("Versioned Infrastructure: ", "Deployments, Services & ConfigMaps live as YAML right beside app code."),
                ("Auditable Changes: ", "Every scaling or config update goes through Git Pull Requests."),
                ("Zero Drift: ", "GitOps controllers (ArgoCD/Flux) auto-revert unauthorized manual edits."),
            ],
        ),
        (
            6.83, 1.58, EMERALD, "02", "Zero-Downtime Rolling Releases",
            [
                ("Gradual Traffic Shift: ", "Spins up new v2.0 Pods and waits for /healthz readiness before terminating v1.0."),
                ("Release Strategies: ", "Supports RollingUpdate natively plus Blue/Green & Canary traffic splits."),
                ("Higher Release Velocity: ", "Teams deploy multiple times a day without scheduling maintenance windows."),
            ],
        ),
        (
            0.55, 4.28, AMBER, "03", "Instant One-Command Rollbacks",
            [
                ("Built-In Revision History: ", "Kubernetes keeps previous ReplicaSet templates automatically."),
                ("Seconds-Fast Recovery: ", "Run kubectl rollout undo deployment/k8s-pulse to restore stable v1.0."),
                ("Lower MTTR: ", "Dramatically shrinks Mean Time To Recovery when a bad release slips through."),
            ],
        ),
        (
            6.83, 4.28, CYAN, "04", "True Environment Parity",
            [
                ("Minikube → Staging → Prod: ", "Same manifests run across laptop, QA clusters, and AWS/GCP/Azure."),
                ("Clean Config Injection: ", "Only ConfigMaps & Secrets vary between Dev and Production."),
                ("Predictable Promotions: ", "Eliminates subtle OS, port, and dependency surprises at launch time."),
            ],
        ),
    ]
    for px, py, pcol, pnum, ptitle, pbullets in pillars:
        s9.add_card(px, py, 5.95, 2.48, accent=pcol, fill=BG_CARD, border=BORDER_CARD)
        s9.add_pill(px + 0.22, py + 0.24, 0.56, 0.34, pnum, fill=BG_PANEL, border=pcol, text_color=pcol, size_pt=10.0, font=FONT_MONO)
        s9.add_text(
            px + 0.90, py + 0.22, 4.85, 0.38,
            [simple_para(ptitle, size_pt=14.5, color=TEXT_PRIMARY, bold=True)],
            anchor="ctr",
        )
        s9.add_text(
            px + 0.22, py + 0.72, 5.52, 1.66,
            [lead_bullet_para(a, b, bullet_color=pcol, size_pt=10.3, space_after_pt=6.0) for a, b in pbullets],
        )

    s9.set_notes([
        "SPEAKER: Member 3 | TIMING: 7:40 – 8:30 (50 sec)",
        "---",
        "• Summarize the 4 concrete reasons DevOps teams choose Kubernetes for Deploy & Operate.",
        "• Tie Point 2 (Zero-Downtime Rollouts) and Point 3 (Instant Rollbacks) directly to the upcoming live demo.",
        "• Tie Point 4 (Environment Parity) back to Minikube: our team built and tested these exact manifests locally.",
        "• Handoff: 'Talking about self-healing and zero-downtime rollouts is one thing — seeing it live is better. Over to Member 4 for our Minikube demo!'",
    ])
    slides.append(s9)

    # =======================================================================
    # SLIDE 10: LIVE DEMO ARCHITECTURE (k8s-pulse)
    # =======================================================================
    s10 = SlideBuilder(10, total, transition="push")
    s10.add_chrome(
        "Member 4 • Live Demo", AMBER,
        kicker="09 / Practical Demonstration Blueprint",
        title="Live Demo Architecture: k8s-pulse on Minikube",
        subtitle="A lightweight containerized web app displaying live Pod hostname, version theme (v1.0 Blue → v2.0 Emerald), and ConfigMap data.",
    )

    # Node 1: Browser / curl
    s10.add_card(0.55, 2.25, 2.05, 2.30, accent=CYAN, fill=BG_CARD, border=CYAN, border_pt=1.2)
    s10.add_text(
        0.70, 2.45, 1.75, 1.95,
        [
            simple_para("Browser / curl", size_pt=12.5, color=CYAN, bold=True, align="ctr", space_after_pt=8),
            simple_para("HTTP GET", size_pt=10.0, color=TEXT_PRIMARY, bold=True, font=FONT_MONO, align="ctr", space_after_pt=4),
            simple_para("<minikube-ip>\n:30080", size_pt=9.5, color=AMBER, font=FONT_MONO, align="ctr", space_after_pt=8),
            simple_para("Refresh reveals live load-balancing across Pods!", size_pt=9.0, color=TEXT_MUTED, align="ctr"),
        ],
    )

    s10.add_arrow(2.68, 3.22, 0.34, 0.34, direction="right", fill=CYAN)

    # Node 2: Service (NodePort)
    s10.add_card(3.10, 2.25, 2.25, 2.30, accent=K8S_BLUE, fill=BG_CARD, border=K8S_BLUE, border_pt=1.2)
    s10.add_text(
        3.24, 2.45, 1.97, 1.95,
        [
            simple_para("Service", size_pt=12.5, color=K8S_BLUE, bold=True, align="ctr", space_after_pt=4),
            simple_para("k8s-pulse-svc", size_pt=9.5, color=TEXT_PRIMARY, bold=True, font=FONT_MONO, align="ctr", space_after_pt=8),
            simple_para("Type: NodePort\n30080 → 8080", size_pt=9.3, color=CYAN, font=FONT_MONO, align="ctr", space_after_pt=8),
            simple_para("Routes only to Pods passing /healthz readiness checks.", size_pt=8.8, color=TEXT_MUTED, align="ctr"),
        ],
    )

    s10.add_arrow(5.43, 3.22, 0.34, 0.34, direction="right", fill=K8S_BLUE)

    # Node 3: Deployment Box
    s10.add_card(5.85, 1.58, 4.05, 3.64, accent=None, fill=BG_PANEL, border=EMERALD, border_pt=1.5, adj=4000)
    s10.add_shape(
        5.85, 1.58, 4.05, 0.42, prst="rect", fill=EMERALD, border=None,
        paragraphs=[simple_para("Deployment: k8s-pulse", size_pt=11.0, color=BG_DARK, bold=True, font=FONT_MONO, align="ctr")],
        anchor="ctr",
    )
    s10.add_pill(6.08, 2.12, 1.70, 0.30, "v1.0 Ocean Blue", fill=BG_BANNER, border=K8S_BLUE, text_color=CYAN, size_pt=8.5)
    s10.add_text(7.78, 2.12, 0.24, 0.30, [simple_para("→", size_pt=11, color=TEXT_MUTED, bold=True, align="ctr")], anchor="ctr")
    s10.add_pill(8.02, 2.12, 1.66, 0.30, "v2.0 Emerald", fill="0D2B24", border=EMERALD, text_color=EMERALD, size_pt=8.5)

    # 3 Pods inside Deployment
    for idx, (pid, pcol) in enumerate([("pod-1", K8S_BLUE), ("pod-2", K8S_BLUE), ("pod-3", EMERALD)]):
        px = 6.03 + idx * 1.26
        s10.add_card(px, 2.58, 1.16, 1.75, accent=pcol, fill=BG_CARD, border=pcol, border_pt=1.0, adj=7000)
        s10.add_text(
            px + 0.05, 2.74, 1.06, 1.48,
            [
                simple_para(pid, size_pt=9.5, color=TEXT_PRIMARY, bold=True, font=FONT_MONO, align="ctr", space_after_pt=6),
                simple_para(":8080", size_pt=9.0, color=CYAN, font=FONT_MONO, align="ctr", space_after_pt=6),
                simple_para("/healthz ✓", size_pt=8.2, color=EMERALD, bold=True, font=FONT_MONO, align="ctr", space_after_pt=6),
                simple_para("Ready", size_pt=8.0, color=TEXT_MUTED, align="ctr"),
            ],
        )

    s10.add_text(
        6.02, 4.46, 3.70, 0.62,
        [simple_para("Strategy: RollingUpdate (maxUnavailable: 0)\nScale live from 2 → 4 replicas & test auto-recovery.", size_pt=8.8, color=TEXT_LIGHT, align="ctr", line_spacing_pct=118000)],
        anchor="ctr",
    )

    # Right Side Stack: ConfigMap + Probes
    s10.add_card(10.14, 1.58, 2.64, 1.72, accent=AMBER, fill=BG_CARD, border=AMBER, border_pt=1.1)
    s10.add_text(
        10.28, 1.74, 2.36, 1.44,
        [
            simple_para("ConfigMap", size_pt=11.0, color=AMBER, bold=True, space_after_pt=2),
            simple_para("k8s-pulse-config", size_pt=8.5, color=TEXT_PRIMARY, font=FONT_MONO, space_after_pt=6),
            simple_para("APP_ENV=Minikube\nTEAM=ASE-K8s", size_pt=8.5, color=TEXT_LIGHT, font=FONT_MONO, space_after_pt=6),
            simple_para("Injected via envFrom", size_pt=8.2, color=TEXT_MUTED),
        ],
    )

    s10.add_card(10.14, 3.50, 2.64, 1.72, accent=ROSE, fill=BG_CARD, border=ROSE, border_pt=1.1)
    s10.add_text(
        10.28, 3.66, 2.36, 1.44,
        [
            simple_para("Health Probes", size_pt=11.0, color=ROSE, bold=True, space_after_pt=2),
            simple_para("GET /healthz", size_pt=8.8, color=TEXT_PRIMARY, font=FONT_MONO, space_after_pt=6),
            simple_para("• Readiness: traffic gate\n• Liveness: auto-restart", size_pt=8.8, color=TEXT_LIGHT, line_spacing_pct=120000),
        ],
    )

    # Bottom 4 Demo Goals Bar
    s10.add_text(0.55, 5.42, 12.23, 0.26, [simple_para("WHAT WE WILL PROVE LIVE IN 3 MINUTES:", size_pt=9.0, color=AMBER, bold=True)])
    goals = [
        ("1. Deploy v1.0", "Apply YAML & open Blue UI", K8S_BLUE),
        ("2. Scale 2 → 4", "Instant horizontal scaling", CYAN),
        ("3. Self-Heal", "Delete a Pod → auto-replace", ROSE),
        ("4. Update & Undo", "v1.0 → v2.0 Emerald → v1.0", EMERALD),
    ]
    gw = 2.93
    for idx, (gt, gd, gc) in enumerate(goals):
        gx = 0.55 + idx * (gw + 0.17)
        s10.add_card(gx, 5.74, gw, 1.00, accent=gc, accent_pos="left", fill=BG_CARD, border=BORDER_CARD)
        s10.add_text(
            gx + 0.18, 5.82, gw - 0.28, 0.84,
            [
                simple_para(gt, size_pt=11.0, color=gc, bold=True, space_after_pt=3),
                simple_para(gd, size_pt=9.2, color=TEXT_LIGHT),
            ],
            anchor="ctr",
        )

    s10.set_notes([
        "SPEAKER: Member 4 | TIMING: 8:30 – 9:30 (60 sec)",
        "---",
        "• Briefly orient the audience to what they are about to see in the live terminal & browser.",
        "• Our zero-dependency demo app `k8s-pulse` displays its current Pod name, color theme (v1.0 Ocean Blue vs v2.0 Emerald Green), and ConfigMap values.",
        "• Traffic enters via `k8s-pulse-svc` (NodePort 30080) and load-balances across healthy Pods monitored by `/healthz` probes.",
        "• Advance to Slide 11 for the 5-step command roadmap, then switch to the live terminal!",
    ])
    slides.append(s10)

    # =======================================================================
    # SLIDE 11: LIVE DEMO COMMANDS ROADMAP
    # =======================================================================
    s11 = SlideBuilder(11, total, transition="push")
    s11.add_chrome(
        "Member 4 • Live Demo", AMBER,
        kicker="10 / Live Terminal Walkthrough",
        title="Live Demo Commands Roadmap",
        subtitle="Five reproducible kubectl & minikube commands demonstrating orchestration in real time.",
    )

    steps_demo = [
        ("STEP 1", CYAN,    "Verify Cluster",     "minikube status && kubectl get nodes",
         "1 Ready Control-Plane Node"),
        ("STEP 2", K8S_BLUE,"Deploy v1.0 (Blue)", "kubectl apply -f demo/k8s/configmap.yaml -f demo/k8s/deployment-v1.yaml -f demo/k8s/service.yaml",
         "2/2 Blue Pods Live on :30080"),
        ("STEP 3", EMERALD, "Scale to 4 Pods",    "kubectl scale deployment/k8s-pulse --replicas=4 && kubectl get pods",
         "4/4 Running & Load-Balanced"),
        ("STEP 4", ROSE,    "Trigger Self-Heal",  "kubectl delete pod <pod-name> && kubectl get pods -w",
         "Replacement Pod in <3 sec"),
        ("STEP 5", AMBER,   "Rollout v2 & Undo",  "kubectl apply -f demo/k8s/deployment-v2.yaml && kubectl rollout undo deploy/k8s-pulse",
         "Zero-Downtime Blue↔Emerald"),
    ]

    for idx, (st_lbl, scol, st_title, cmd, outcome) in enumerate(steps_demo):
        ry = 1.56 + idx * 1.04
        s11.add_card(0.55, ry, 12.23, 0.92, accent=scol, accent_pos="left", fill=BG_CARD, border=BORDER_CARD)

        # Step Pill
        s11.add_pill(0.76, ry + 0.27, 0.98, 0.38, st_lbl, fill=BG_PANEL, border=scol, text_color=scol, size_pt=9.0, font=FONT_MONO)

        # Action Title
        s11.add_text(
            1.86, ry + 0.14, 2.02, 0.64,
            [simple_para(st_title, size_pt=11.5, color=TEXT_PRIMARY, bold=True)],
            anchor="ctr",
        )

        # Dark Terminal Command Box
        s11.add_shape(
            3.96, ry + 0.14, 6.26, 0.64, prst="roundRect", fill=BG_TERMINAL, border=BORDER_SUBTLE, border_pt=1.0, adj=8000,
            paragraphs=[
                make_para([
                    make_run("$ ", size_pt=9.5, color=scol, bold=True, font=FONT_MONO),
                    make_run(cmd, size_pt=9.0, color=TEXT_PRIMARY, font=FONT_MONO),
                ], line_spacing_pct=112000, end_size_pt=9.0),
            ],
            anchor="ctr", pad_l=0.12, pad_r=0.10, pad_t=0.04, pad_b=0.04,
            name=f"CmdBox{idx+1}",
        )

        # Expected Outcome Pill
        s11.add_pill(
            10.36, ry + 0.24, 2.26, 0.44,
            outcome, fill=BG_PANEL, border=scol, text_color=TEXT_LIGHT, size_pt=8.4, bold=True,
        )

    s11.set_notes([
        "SPEAKER: Member 4 | TIMING: 9:30 – 12:30 (3 min live terminal demo!)",
        "---",
        "• Switch screen to your pre-warmed terminal + browser tab side by side.",
        "• STEP 1: Confirm `minikube status` and `kubectl get nodes` show Ready.",
        "• STEP 2: Apply manifests (`demo/k8s/configmap.yaml`, `deployment-v1.yaml`, `service.yaml`) and run `minikube service k8s-pulse-svc --url` — show Ocean Blue v1.0 & Pod hostname.",
        "• STEP 3: Run `kubectl scale deployment/k8s-pulse --replicas=4` — refresh browser or start Live Traffic to show different Pod hostnames responding.",
        "• STEP 4: Copy one Pod name and run `kubectl delete pod <name>` — point out the ReplicaSet controller immediately spawning a replacement Pod!",
        "• STEP 5: Apply `demo/k8s/deployment-v2.yaml` (browser shifts to Emerald Green v2.0 with zero downtime), then run `kubectl rollout undo deployment/k8s-pulse` (back to Blue v1.0 in seconds!).",
        "• Handoff: 'That's Kubernetes in action locally on Minikube. Over to Member 5 for real-world impact, trade-offs, and our Q&A!'",
    ])
    slides.append(s11)

    # =======================================================================
    # SLIDE 12: REAL-WORLD APPLICATIONS
    # =======================================================================
    s12 = SlideBuilder(12, total, transition="push")
    s12.add_chrome(
        "Member 5 • Impact & Q&A", ROSE,
        kicker="11 / Industry Adoption",
        title="Real-World Applications of Kubernetes & Minikube",
        subtitle="From Fortune 500 microservices and multi-cloud portability to ephemeral CI/CD and AI/ML compute clusters.",
    )

    # Top Visual Showcase Banner with Embedded devops_cloud_mesh.jpg
    s12.add_card(0.55, 1.56, 12.23, 1.82, accent=K8S_BLUE, accent_pos="left", fill=BG_CARD_ALT, border=K8S_BLUE, border_pt=1.1)
    s12.add_text(
        0.84, 1.72, 8.65, 1.50,
        [
            simple_para("The Cloud-Native Operating System of Modern Software", size_pt=15.0, color=CYAN, bold=True, space_after_pt=6),
            simple_para(
                "Used by over 90% of cloud-native enterprises across e-commerce, fintech, streaming, and AI platforms to standardize deployments across hybrid and multi-cloud environments.",
                size_pt=11.0, color=TEXT_LIGHT, line_spacing_pct=122000, space_after_pt=8,
            ),
            simple_para("Adopted by:  Spotify  •  Shopify  •  Airbnb  •  OpenAI  •  CERN  •  The New York Times", size_pt=9.8, color=AMBER, bold=True),
        ],
    )
    if "mesh" in media_registry:
        fname, iw, ih = media_registry["mesh"]
        ix, iy, iw_f, ih_f = fit_box_aspect(9.72, 1.68, 2.88, 1.58, iw, ih)
        s12.add_image(fname, ix, iy, iw_f, ih_f, border=CYAN, border_pt=1.0, round_adj=5000, name="CloudMeshSlide12")
    else:
        s12.add_pill(9.85, 2.15, 2.65, 0.60, "Multi-Cloud Mesh", fill=BG_BANNER, border=CYAN, text_color=CYAN, size_pt=11.0)

    # Bottom 3 Industry Application Cards
    apps = [
        (
            K8S_BLUE, "MICROSERVICES AT SCALE", "High-Traffic Platforms",
            [
                ("Independent Scaling: ", "Scale checkout or search services independently during Black Friday spikes."),
                ("Fault Isolation: ", "Namespaces, resource quotas & probes contain failures before cascading."),
                ("Traffic Routing: ", "Ingress & Service Meshes handle TLS, rate limits, and canary releases."),
            ],
        ),
        (
            EMERALD, "MULTI-CLOUD PORTABILITY", "AWS EKS • GCP GKE • Azure AKS",
            [
                ("Avoid Vendor Lock-In: ", "Same YAML & Helm charts run across AWS, Google Cloud, Azure & on-prem."),
                ("Managed Control Planes: ", "Cloud providers manage etcd & upgrades while teams focus on apps."),
                ("Hybrid Resilience: ", "Run sensitive workloads on-prem and burst stateless services to cloud."),
            ],
        ),
        (
            CYAN, "DEVOPS & AI/ML WORKLOADS", "CI/CD Parity & GPU Clusters",
            [
                ("Ephemeral Preview Envs: ", "Spin up isolated K8s namespaces per Pull Request & tear down after merge."),
                ("Minikube Local Parity: ", "Engineers prototype manifests & Helm charts offline before pushing."),
                ("AI / Batch Compute: ", "Schedules distributed GPU training & inference (Kubeflow, Ray, Spark)."),
            ],
        ),
    ]
    aw, agap = 3.92, 0.235
    for idx, (acol, akick, atitle, abullets) in enumerate(apps):
        ax = 0.55 + idx * (aw + agap)
        s12.add_card(ax, 3.60, aw, 3.16, accent=acol, fill=BG_CARD, border=BORDER_CARD)
        s12.add_text(
            ax + 0.20, 3.80, aw - 0.40, 0.62,
            [
                simple_para(akick, size_pt=8.5, color=acol, bold=True, space_after_pt=2),
                simple_para(atitle, size_pt=13.5, color=TEXT_PRIMARY, bold=True),
            ],
        )
        s12.add_text(
            ax + 0.20, 4.46, aw - 0.40, 2.20,
            [lead_bullet_para(a, b, bullet_color=acol, size_pt=9.8, space_after_pt=6.0) for a, b in abullets],
        )

    s12.set_notes([
        "SPEAKER: Member 5 | TIMING: 12:30 – 13:20 (50 sec)",
        "---",
        "• Highlight why Kubernetes became the de facto cloud-native standard across industries — from Spotify and Shopify to OpenAI's GPU clusters.",
        "• Emphasize Multi-Cloud Portability: learning Kubernetes once transfers directly to AWS EKS, Google GKE, and Azure AKS.",
        "• Mention Ephemeral CI/CD & Minikube parity: teams spin up preview environments per PR and test locally with Minikube.",
    ])
    slides.append(s12)

    # =======================================================================
    # SLIDE 13: KEY ADVANTAGES
    # =======================================================================
    s13 = SlideBuilder(13, total, transition="push")
    s13.add_chrome(
        "Member 5 • Impact & Q&A", ROSE,
        kicker="12 / Strengths & Value",
        title="Key Advantages of Kubernetes & Minikube",
        subtitle="Five architectural strengths that explain why engineering teams standardize on Kubernetes.",
    )

    # Top Row: 3 Cards
    top_adv = [
        (EMERALD, "01", "Automated Self-Healing",
         "Continuously monitors container health via liveness & readiness probes — restarting crashed Pods and rescheduling off failed nodes without human intervention."),
        (CYAN,    "02", "Elastic Auto-Scaling",
         "Horizontal Pod Autoscaler (HPA) expands replicas on CPU, memory, or custom traffic metrics and scales down during quiet hours to optimize cloud spend."),
        (K8S_BLUE,"03", "Zero-Downtime Releases",
         "Rolling updates gradually shift traffic only to healthy new Pods, while built-in revision history enables instant one-command rollbacks if regressions appear."),
    ]
    tw, tgap = 3.92, 0.235
    for idx, (col, num, title_a, desc_a) in enumerate(top_adv):
        tx = 0.55 + idx * (tw + tgap)
        s13.add_card(tx, 1.60, tw, 2.46, accent=col, fill=BG_CARD, border=BORDER_CARD)
        s13.add_pill(tx + 0.22, 1.84, 0.54, 0.34, num, fill=BG_PANEL, border=col, text_color=col, size_pt=10.0, font=FONT_MONO)
        s13.add_text(
            tx + 0.22, 2.30, tw - 0.44, 1.62,
            [
                simple_para(title_a, size_pt=14.0, color=TEXT_PRIMARY, bold=True, space_after_pt=8),
                simple_para(desc_a, size_pt=10.2, color=TEXT_LIGHT, line_spacing_pct=122000),
            ],
        )

    # Bottom Row: 2 Wider Cards
    bot_adv = [
        (AMBER,  "04", "Declarative Infrastructure as Code (IaC)",
         "Desired cluster state is stored in Git as clean YAML manifests. Teams gain reproducible environments, peer-reviewed infrastructure changes, and seamless GitOps automation with ArgoCD or Flux."),
        (INDIGO, "05", "Vendor Neutrality & CNCF Ecosystem",
         "Backed by the Cloud Native Computing Foundation with massive tooling support (Helm, Prometheus, Istio, Cert-Manager) plus local Minikube parity — preventing lock-in to any single cloud vendor."),
    ]
    bw, bgap = 5.95, 0.33
    for idx, (col, num, title_a, desc_a) in enumerate(bot_adv):
        bx = 0.55 + idx * (bw + bgap)
        s13.add_card(bx, 4.30, bw, 2.44, accent=col, fill=BG_CARD, border=BORDER_CARD)
        s13.add_pill(bx + 0.24, 4.54, 0.54, 0.34, num, fill=BG_PANEL, border=col, text_color=col, size_pt=10.0, font=FONT_MONO)
        s13.add_text(
            bx + 0.90, 4.52, bw - 1.14, 0.38,
            [simple_para(title_a, size_pt=14.5, color=TEXT_PRIMARY, bold=True)],
            anchor="ctr",
        )
        s13.add_text(
            bx + 0.24, 5.04, bw - 0.48, 1.54,
            [simple_para(desc_a, size_pt=10.8, color=TEXT_LIGHT, line_spacing_pct=124000)],
        )

    s13.set_notes([
        "SPEAKER: Member 5 | TIMING: 13:20 – 14:00 (40 sec)",
        "---",
        "• Briefly tie these 5 advantages back to what the audience just witnessed in the live demo:",
        "  1. Self-Healing (Step 4 deleted Pod auto-recovered).",
        "  2. Auto-Scaling (Step 3 scaled live; HPA automates this in prod).",
        "  3. Zero-Downtime Releases (Step 5 Blue → Emerald → Blue).",
        "  4. Declarative IaC (everything defined in demo/k8s/*.yaml).",
        "  5. Vendor Neutrality & CNCF ecosystem.",
        "• Transition: 'As software engineers, we also need a balanced view of the trade-offs.'",
    ])
    slides.append(s13)

    # =======================================================================
    # SLIDE 14: LIMITATIONS & CHALLENGES
    # =======================================================================
    s14 = SlideBuilder(14, total, transition="push")
    s14.add_chrome(
        "Member 5 • Impact & Q&A", ROSE,
        kicker="13 / Balanced Engineering Evaluation",
        title="Limitations & Real-World Challenges",
        subtitle="Kubernetes is powerful — but adopting it blindly introduces complexity; Minikube also has strict local boundaries.",
    )

    # Left Column: Kubernetes Production Challenges
    s14.add_card(0.55, 1.56, 5.95, 4.40, accent=ROSE, fill=BG_CARD, border=BORDER_CARD)
    s14.add_pill(0.80, 1.80, 2.85, 0.30, "KUBERNETES CHALLENGES (PROD)", fill="2A121D", border=ROSE, text_color=ROSE, size_pt=8.5)
    k8s_cons = [
        ("Steep Learning Curve", "YAML verbosity, CNI networking, Ingress, RBAC & DNS require dedicated onboarding."),
        ("Operational Overhead", "Self-hosting etcd, TLS certs, and version upgrades demands skilled SRE capacity."),
        ("Overkill for Small Apps", "Simple monoliths or static sites ship faster on PaaS (Render, Fly.io, App Engine)."),
        ("Stateful Storage Complexity", "Databases need PersistentVolumes, StatefulSets, and careful backup orchestration."),
    ]
    for idx, (ch_h, ch_d) in enumerate(k8s_cons):
        ry = 2.26 + idx * 0.88
        s14.add_card(0.80, ry, 5.45, 0.76, accent=ROSE, accent_pos="left", fill=BG_PANEL, border=BORDER_SUBTLE, adj=5000)
        s14.add_text(
            1.02, ry + 0.08, 5.10, 0.60,
            [
                simple_para(ch_h, size_pt=11.0, color=TEXT_PRIMARY, bold=True, space_after_pt=2),
                simple_para(ch_d, size_pt=9.6, color=TEXT_MUTED, line_spacing_pct=112000),
            ],
            anchor="ctr",
        )

    # Right Column: Minikube Limitations
    s14.add_card(6.83, 1.56, 5.95, 4.40, accent=AMBER, fill=BG_CARD, border=BORDER_CARD)
    s14.add_pill(7.08, 1.80, 2.75, 0.30, "MINIKUBE LIMITATIONS (LOCAL)", fill="2A2010", border=AMBER, text_color=AMBER, size_pt=8.5)
    mk_cons = [
        ("Never for Production", "Single-node architecture has no High Availability (HA) or multi-node failover."),
        ("Laptop Resource Footprint", "Requires ≥2 CPU cores and 2–4 GB RAM dedicated alongside your IDE & browser."),
        ("Simplified Networking", "No native cloud LoadBalancer — relies on NodePort or running minikube tunnel."),
        ("OS & Driver Dependencies", "Needs Docker Desktop, VirtualBox, or Hyper-V properly configured per OS."),
    ]
    for idx, (ch_h, ch_d) in enumerate(mk_cons):
        ry = 2.26 + idx * 0.88
        s14.add_card(7.08, ry, 5.45, 0.76, accent=AMBER, accent_pos="left", fill=BG_PANEL, border=BORDER_SUBTLE, adj=5000)
        s14.add_text(
            7.30, ry + 0.08, 5.10, 0.60,
            [
                simple_para(ch_h, size_pt=11.0, color=TEXT_PRIMARY, bold=True, space_after_pt=2),
                simple_para(ch_d, size_pt=9.6, color=TEXT_MUTED, line_spacing_pct=112000),
            ],
            anchor="ctr",
        )

    # Bottom Pragmatic Engineering Rule
    s14.add_card(0.55, 6.14, 12.23, 0.64, accent=CYAN, accent_pos="left", fill=BG_BANNER, border=CYAN, border_pt=1.0)
    s14.add_text(
        0.82, 6.20, 11.75, 0.52,
        [make_para([
            make_run("Pragmatic Rule:  ", size_pt=11.0, color=CYAN, bold=True),
            make_run("Use Minikube for local learning & CI parity; choose Managed K8s (EKS/GKE/AKS) when scale justifies orchestration.", size_pt=11.0, color=TEXT_PRIMARY),
        ], end_size_pt=11.0)],
        anchor="ctr",
    )

    s14.set_notes([
        "SPEAKER: Member 5 | TIMING: 14:00 – 14:35 (35 sec)",
        "---",
        "• Show engineering maturity by acknowledging trade-offs honestly.",
        "• Production Kubernetes isn't free: steep learning curve, operational overhead (which is why teams use Managed K8s like EKS/GKE/AKS), and it's overkill for a tiny app.",
        "• Minikube is strictly a local dev/learning tool — single-node, no HA, needs 2–4 GB laptop RAM.",
        "• Advance to final Summary & Q&A slide.",
    ])
    slides.append(s14)

    # =======================================================================
    # SLIDE 15: SUMMARY & DISCUSSION (5-MIN Q&A)
    # =======================================================================
    s15 = SlideBuilder(15, total, transition="fade")
    s15.add_chrome(
        "All 5 Members • 5-Min Q&A", K8S_BLUE,
        kicker="14 / Conclusion & Open Discussion",
        title="Summary & Interactive Q&A",
        subtitle="Key takeaways from architecture to DevOps pipelines — now let's open the floor for discussion!",
    )

    # Left Column: 3 Key Takeaways + Q&A Banner
    takeaways = [
        (K8S_BLUE, "1", "Declarative Orchestration Solves Scale",
         "Kubernetes turns brittle manual container management into automated reconciliation loops — delivering self-healing, scaling, and service discovery."),
        (CYAN,     "2", "Shift-Left to Production DevOps Synergy",
         "Minikube brings real Kubernetes into Code & Test on any laptop, while Production Kubernetes anchors Deploy & Operate inside GitOps CI/CD pipelines."),
        (EMERALD,  "3", "Proven Live with k8s-pulse",
         "In under 4 minutes we deployed, scaled 2→4 Pods, triggered automatic self-healing, rolled out v2.0 with zero downtime, and rolled back cleanly."),
    ]
    for idx, (col, num, t_head, t_body) in enumerate(takeaways):
        ty = 1.58 + idx * 1.38
        s15.add_card(0.55, ty, 7.30, 1.24, accent=col, accent_pos="left", fill=BG_CARD, border=BORDER_CARD)
        s15.add_shape(
            0.78, ty + 0.38, 0.46, 0.46, prst="ellipse", fill=col, border=None,
            paragraphs=[simple_para(num, size_pt=13.0, color=BG_DARK, bold=True, align="ctr")],
            anchor="ctr", pad_l=0, pad_r=0, pad_t=0, pad_b=0,
        )
        s15.add_text(
            1.38, ty + 0.12, 6.32, 1.00,
            [
                simple_para(t_head, size_pt=12.5, color=TEXT_PRIMARY, bold=True, space_after_pt=4),
                simple_para(t_body, size_pt=9.8, color=TEXT_LIGHT, line_spacing_pct=118000),
            ],
            anchor="ctr",
        )

    # Open Floor Q&A Banner
    s15.add_card(0.55, 5.76, 7.30, 0.98, accent=None, fill=BG_BANNER, border=K8S_BLUE, border_pt=1.6, adj=6000)
    s15.add_text(
        0.80, 5.86, 6.80, 0.78,
        [
            simple_para("Thank You!  —  Open Floor: 5-Minute Discussion & Q&A", size_pt=14.5, color=CYAN, bold=True, space_after_pt=4),
            simple_para("Questions on K8s architecture, CI/CD integration, security, or our Minikube demo? Ask any team member!", size_pt=10.0, color=TEXT_PRIMARY),
        ],
        anchor="ctr",
    )

    # Right Column: Visual Showcase + Discussion Prompts
    s15.add_card(8.10, 1.58, 4.68, 5.16, accent=CYAN, fill=BG_CARD_ALT, border=BORDER_CARD)
    if "mesh" in media_registry:
        fname, iw, ih = media_registry["mesh"]
        ix, iy, iw_f, ih_f = fit_box_aspect(8.28, 1.78, 4.32, 2.44, iw, ih)
        s15.add_image(fname, ix, iy, iw_f, ih_f, border=K8S_BLUE, border_pt=1.0, round_adj=4500, name="CloudMeshSlide15")
    else:
        s15.add_shape(
            8.28, 1.78, 4.32, 2.44, prst="roundRect", fill=BG_BANNER, border=K8S_BLUE, adj=5000,
            paragraphs=[simple_para("Kubernetes + Minikube\nQuestions & Discussion", size_pt=16, color=CYAN, bold=True, align="ctr")],
            anchor="ctr",
        )

    s15.add_text(
        8.30, 4.38, 4.28, 2.22,
        [
            simple_para("DISCUSSION STARTERS", size_pt=9.5, color=AMBER, bold=True, space_after_pt=8),
            lead_bullet_para("Docker Compose vs. K8s: ", "When is it time to graduate?", bullet_color=CYAN, size_pt=9.6, space_after_pt=7),
            lead_bullet_para("GitOps (ArgoCD): ", "How does pull-based CD beat push?", bullet_color=EMERALD, size_pt=9.6, space_after_pt=7),
            lead_bullet_para("Local Tools: ", "Minikube vs. Kind vs. k3s trade-offs?", bullet_color=K8S_BLUE, size_pt=9.6, space_after_pt=7),
            lead_bullet_para("Probes: ", "Readiness vs. Liveness in zero-downtime deploys?", bullet_color=AMBER, size_pt=9.6, space_after_pt=0),
        ],
    )

    s15.set_notes([
        "SPEAKER: Member 5 + All 5 Team Members | TIMING: 14:35 – 15:00 (+ 5-Min Q&A)",
        "---",
        "• Deliver the 3 concise takeaways on the left to tie the entire presentation together cleanly.",
        "• Thank the instructor and audience, invite all 5 team members forward, and open the 5-minute discussion & Q&A.",
        "• If the audience takes a moment to warm up, pick one of the 4 discussion starters on the right (e.g., Docker Compose vs Kubernetes or Minikube vs Kind) to spark conversation!",
    ])
    slides.append(s15)

    return slides


# ---------------------------------------------------------------------------
# Static OOXML Package Parts (100% ISO/IEC 29500 Compliant)
# ---------------------------------------------------------------------------
def build_content_types(num_slides: int, media_exts: List[str]) -> str:
    defaults = [
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
    ]
    ext_map = {
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
    }
    for ext in sorted(set(media_exts)):
        if ext in ext_map:
            defaults.append(f'<Default Extension="{ext}" ContentType="{ext_map[ext]}"/>')

    overrides = [
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
        '<Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml"/>',
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>',
        '<Override PartName="/ppt/presProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presProps+xml"/>',
        '<Override PartName="/ppt/viewProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.viewProps+xml"/>',
        '<Override PartName="/ppt/tableStyles.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.tableStyles+xml"/>',
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>',
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>',
    ]
    for i in range(1, num_slides + 1):
        overrides.append(
            f'<Override PartName="/ppt/slides/slide{i}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        )
        overrides.append(
            f'<Override PartName="/ppt/notesSlides/notesSlide{i}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>'
        )

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Types xmlns="{NS_CT}">'
        f'{"".join(defaults)}'
        f'{"".join(overrides)}'
        '</Types>'
    )


def build_root_rels() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{NS_REL}">'
        f'<Relationship Id="rId1" Type="{REL_OFFICE_DOC}" Target="ppt/presentation.xml"/>'
        f'<Relationship Id="rId2" Type="{REL_CORE_PROPS}" Target="docProps/core.xml"/>'
        f'<Relationship Id="rId3" Type="{REL_EXT_PROPS}" Target="docProps/app.xml"/>'
        '</Relationships>'
    )


def build_presentation_xml(num_slides: int) -> str:
    sld_ids = []
    for i in range(1, num_slides + 1):
        # rId7 .. rId(6+N) map to slides/slide1..N.xml
        sld_ids.append(f'<p:sldId id="{255 + i}" r:id="rId{6 + i}"/>')
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<p:presentation xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}" saveSubsetFonts="1">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        '<p:notesMasterIdLst><p:notesMasterId r:id="rId2"/></p:notesMasterIdLst>'
        f'<p:sldIdLst>{"".join(sld_ids)}</p:sldIdLst>'
        f'<p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}" type="screen16x9"/>'
        '<p:notesSz cx="6858000" cy="9144000"/>'
        '<p:defaultTextStyle>'
        '<a:defPPr><a:defRPr lang="en-US"/></a:defPPr>'
        '</p:defaultTextStyle>'
        '</p:presentation>'
    )


def build_presentation_rels(num_slides: int) -> str:
    rels = [
        f'<Relationship Id="rId1" Type="{REL_SLIDE_MSTR}" Target="slideMasters/slideMaster1.xml"/>',
        f'<Relationship Id="rId2" Type="{REL_NOTES_MSTR}" Target="notesMasters/notesMaster1.xml"/>',
        f'<Relationship Id="rId3" Type="{REL_PRES_PROPS}" Target="presProps.xml"/>',
        f'<Relationship Id="rId4" Type="{REL_VIEW_PROPS}" Target="viewProps.xml"/>',
        f'<Relationship Id="rId5" Type="{REL_TBL_STYLES}" Target="tableStyles.xml"/>',
        f'<Relationship Id="rId6" Type="{REL_THEME}" Target="theme/theme1.xml"/>',
    ]
    for i in range(1, num_slides + 1):
        rels.append(f'<Relationship Id="rId{6 + i}" Type="{REL_SLIDE}" Target="slides/slide{i}.xml"/>')
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{NS_REL}">{"".join(rels)}</Relationships>'
    )


def build_slide_master_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<p:sldMaster xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">'
        '<p:cSld>'
        '<p:bg><p:bgPr>'
        f'<a:solidFill><a:srgbClr val="{BG_DARK}"/></a:solidFill>'
        '<a:effectLst/>'
        '</p:bgPr></p:bg>'
        '<p:spTree>'
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        '</p:spTree>'
        '</p:cSld>'
        '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
        'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
        '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
        '<p:txStyles>'
        '<p:titleStyle><a:lvl1pPr algn="l"><a:defRPr sz="3600" b="1"><a:solidFill><a:srgbClr val="F8FAFC"/></a:solidFill><a:latin typeface="Segoe UI"/></a:defRPr></a:lvl1pPr></p:titleStyle>'
        '<p:bodyStyle><a:lvl1pPr algn="l"><a:defRPr sz="1400"><a:solidFill><a:srgbClr val="CBD5E1"/></a:solidFill><a:latin typeface="Segoe UI"/></a:defRPr></a:lvl1pPr></p:bodyStyle>'
        '<p:otherStyle><a:defPPr><a:defRPr lang="en-US"><a:latin typeface="Segoe UI"/></a:defRPr></a:defPPr></p:otherStyle>'
        '</p:txStyles>'
        '</p:sldMaster>'
    )


def build_slide_master_rels() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{NS_REL}">'
        f'<Relationship Id="rId1" Type="{REL_SLIDE_LAY}" Target="../slideLayouts/slideLayout1.xml"/>'
        f'<Relationship Id="rId2" Type="{REL_THEME}" Target="../theme/theme1.xml"/>'
        '</Relationships>'
    )


def build_slide_layout_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<p:sldLayout xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}" type="blank" preserve="1">'
        '<p:cSld name="Blank">'
        '<p:spTree>'
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        '</p:spTree>'
        '</p:cSld>'
        '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
        '</p:sldLayout>'
    )


def build_slide_layout_rels() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{NS_REL}">'
        f'<Relationship Id="rId1" Type="{REL_SLIDE_MSTR}" Target="../slideMasters/slideMaster1.xml"/>'
        '</Relationships>'
    )


def build_notes_master_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<p:notesMaster xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">'
        '<p:cSld>'
        '<p:bg><p:bgRef idx="1001"><a:schemeClr val="bg1"/></p:bgRef></p:bg>'
        '<p:spTree>'
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        '<p:sp>'
        '<p:nvSpPr><p:cNvPr id="2" name="Slide Image Placeholder 1"/>'
        '<p:cNvSpPr><a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/></p:cNvSpPr>'
        '<p:nvPr><p:ph type="sldImg"/></p:nvPr></p:nvSpPr>'
        '<p:spPr><a:xfrm><a:off x="685800" y="1143000"/><a:ext cx="5486400" cy="3086100"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln w="12700"><a:solidFill><a:schemeClr val="tx1"/></a:solidFill></a:ln></p:spPr>'
        '</p:sp>'
        '<p:sp>'
        '<p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder 2"/>'
        '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
        '<p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr>'
        '<p:spPr><a:xfrm><a:off x="685800" y="4572000"/><a:ext cx="5486400" cy="3886200"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
        '<p:txBody><a:bodyPr vert="horz" lIns="91440" tIns="45720" rIns="91440" bIns="45720" rtlCol="0"/>'
        '<a:lstStyle/><a:p><a:endParaRPr lang="en-US" sz="1200"/></a:p></p:txBody>'
        '</p:sp>'
        '</p:spTree>'
        '</p:cSld>'
        '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
        'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
        '<p:notesStyle><a:lvl1pPr marL="0" algn="l"><a:defRPr sz="1200" kern="1200">'
        '<a:solidFill><a:schemeClr val="tx1"/></a:solidFill><a:latin typeface="Segoe UI"/></a:defRPr></a:lvl1pPr></p:notesStyle>'
        '</p:notesMaster>'
    )


def build_notes_master_rels() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{NS_REL}">'
        f'<Relationship Id="rId1" Type="{REL_THEME}" Target="../theme/theme1.xml"/>'
        '</Relationships>'
    )


def build_theme_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<a:theme xmlns:a="{NS_A}" name="Kubernetes Dark Theme">'
        '<a:themeElements>'
        '<a:clrScheme name="Kubernetes">'
        '<a:dk1><a:srgbClr val="0B1120"/></a:dk1>'
        '<a:lt1><a:srgbClr val="F8FAFC"/></a:lt1>'
        '<a:dk2><a:srgbClr val="131E35"/></a:dk2>'
        '<a:lt2><a:srgbClr val="CBD5E1"/></a:lt2>'
        '<a:accent1><a:srgbClr val="326CE5"/></a:accent1>'
        '<a:accent2><a:srgbClr val="38BDF8"/></a:accent2>'
        '<a:accent3><a:srgbClr val="10B981"/></a:accent3>'
        '<a:accent4><a:srgbClr val="F59E0B"/></a:accent4>'
        '<a:accent5><a:srgbClr val="F43F5E"/></a:accent5>'
        '<a:accent6><a:srgbClr val="818CF8"/></a:accent6>'
        '<a:hlink><a:srgbClr val="38BDF8"/></a:hlink>'
        '<a:folHlink><a:srgbClr val="818CF8"/></a:folHlink>'
        '</a:clrScheme>'
        '<a:fontScheme name="KubernetesFonts">'
        '<a:majorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>'
        '<a:minorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>'
        '</a:fontScheme>'
        '<a:fmtScheme name="KubernetesFmt">'
        '<a:fillStyleLst>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '</a:fillStyleLst>'
        '<a:lnStyleLst>'
        '<a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
        '<a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
        '<a:ln w="25400"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
        '</a:lnStyleLst>'
        '<a:effectStyleLst>'
        '<a:effectStyle><a:effectLst/></a:effectStyle>'
        '<a:effectStyle><a:effectLst/></a:effectStyle>'
        '<a:effectStyle><a:effectLst/></a:effectStyle>'
        '</a:effectStyleLst>'
        '<a:bgFillStyleLst>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '</a:bgFillStyleLst>'
        '</a:fmtScheme>'
        '</a:themeElements>'
        '<a:objectDefaults/>'
        '<a:extraClrSchemeLst/>'
        '</a:theme>'
    )


def build_pres_props_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<p:presentationPr xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}"/>'
    )


def build_view_props_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<p:viewPr xmlns:a="{NS_A}" xmlns:r="{NS_R}" xmlns:p="{NS_P}">'
        '<p:normalViewPr><p:restoredLeft sz="15620"/><p:restoredTop sz="94660"/></p:normalViewPr>'
        '<p:slideViewPr><p:cSldViewPr><p:cViewPr varScale="1"><p:scale><a:sx n="100" d="100"/><a:sy n="100" d="100"/></p:scale><p:origin x="0" y="0"/></p:cViewPr></p:cSldViewPr></p:slideViewPr>'
        '</p:viewPr>'
    )


def build_table_styles_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<a:tblStyleLst xmlns:a="{NS_A}" def="{{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}}"/>'
    )


def build_core_props_xml() -> str:
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties '
        'xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        '<dc:title>Kubernetes (Minikube) — Tool Presentation</dc:title>'
        '<dc:subject>Container Orchestration &amp; DevOps Pipeline Integration</dc:subject>'
        '<dc:creator>Advanced Software Engineering Team</dc:creator>'
        '<cp:lastModifiedBy>Advanced Software Engineering Team</cp:lastModifiedBy>'
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>'
        '</cp:coreProperties>'
    )


def build_app_props_xml(num_slides: int) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        '<Application>Microsoft Office PowerPoint</Application>'
        '<PresentationFormat>On-screen Show (16:9)</PresentationFormat>'
        f'<Slides>{num_slides}</Slides>'
        f'<Notes>{num_slides}</Notes>'
        '<HiddenSlides>0</HiddenSlides>'
        '<ScaleCrop>false</ScaleCrop>'
        '<LinksUpToDate>false</LinksUpToDate>'
        '<SharedDoc>false</SharedDoc>'
        '<HyperlinksChanged>false</HyperlinksChanged>'
        '<AppVersion>16.0000</AppVersion>'
        '</Properties>'
    )


# ---------------------------------------------------------------------------
# Main Packaging Routine
# ---------------------------------------------------------------------------
def build_pptx(output_path: pathlib.Path = OUTPUT_PPTX) -> pathlib.Path:
    # Discover optional hero & mesh images (PNG or JPEG)
    media_files: Dict[str, bytes] = {}
    media_registry: Dict[str, Tuple[str, int, int]] = {}
    media_exts: List[str] = []

    asset_specs = [
        ("hero", "hero_k8s_cluster", "image1"),
        ("mesh", "devops_cloud_mesh", "image2"),
    ]
    for key, stem, out_base in asset_specs:
        found = find_asset(stem)
        if found is not None:
            raw = found.read_bytes()
            w, h = get_image_dimensions(raw)
            ext = found.suffix.lstrip(".").lower()
            if ext == "jpeg":
                ext = "jpg"
            media_name = f"{out_base}.{ext}"
            media_files[media_name] = raw
            media_registry[key] = (media_name, w, h)
            media_exts.append(ext)
            print(f"[+] Embedded asset '{found.name}' -> ppt/media/{media_name} ({w}x{h}px, {len(raw):,} bytes)")
        else:
            print(f"[i] Asset '{stem}.(png|jpg)' not found; using native vector fallback.")

    slides = build_slides(media_registry)
    num_slides = len(slides)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        def write_xml(arcname: str, content: str) -> None:
            zf.writestr(arcname, content.encode("utf-8"))

        # Package root
        write_xml("[Content_Types].xml", build_content_types(num_slides, media_exts))
        write_xml("_rels/.rels", build_root_rels())

        # DocProps
        write_xml("docProps/core.xml", build_core_props_xml())
        write_xml("docProps/app.xml", build_app_props_xml(num_slides))

        # Presentation core
        write_xml("ppt/presentation.xml", build_presentation_xml(num_slides))
        write_xml("ppt/_rels/presentation.xml.rels", build_presentation_rels(num_slides))
        write_xml("ppt/presProps.xml", build_pres_props_xml())
        write_xml("ppt/viewProps.xml", build_view_props_xml())
        write_xml("ppt/tableStyles.xml", build_table_styles_xml())

        # Theme & Masters & Layout
        write_xml("ppt/theme/theme1.xml", build_theme_xml())
        write_xml("ppt/slideMasters/slideMaster1.xml", build_slide_master_xml())
        write_xml("ppt/slideMasters/_rels/slideMaster1.xml.rels", build_slide_master_rels())
        write_xml("ppt/slideLayouts/slideLayout1.xml", build_slide_layout_xml())
        write_xml("ppt/slideLayouts/_rels/slideLayout1.xml.rels", build_slide_layout_rels())
        write_xml("ppt/notesMasters/notesMaster1.xml", build_notes_master_xml())
        write_xml("ppt/notesMasters/_rels/notesMaster1.xml.rels", build_notes_master_rels())

        # Media binaries
        for media_name, raw_bytes in media_files.items():
            zf.writestr(f"ppt/media/{media_name}", raw_bytes)

        # Slides & Speaker Notes
        for s in slides:
            write_xml(f"ppt/slides/slide{s.slide_num}.xml", s.render_slide_xml())
            write_xml(f"ppt/slides/_rels/slide{s.slide_num}.xml.rels", s.render_slide_rels_xml())
            write_xml(f"ppt/notesSlides/notesSlide{s.slide_num}.xml", s.render_notes_xml())
            write_xml(f"ppt/notesSlides/_rels/notesSlide{s.slide_num}.xml.rels", s.render_notes_rels_xml())

    print(f"[✓] Generated {output_path} ({output_path.stat().st_size:,} bytes, {num_slides} slides + speaker notes)")
    return output_path


if __name__ == "__main__":
    build_pptx()
