"""
ClearPDF Desktop GUI — Pure Native Win32/Tk Interface (English / Español).

Zero browser. Zero WebView. Zero cookies. Zero extensions. Zero network calls.
"""

from __future__ import annotations

import datetime
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageTk

from . import __version__
from .engine import (
    CropMargins,
    OrganizedPage,
    PageAnnotation,
    RedactionRect,
    ScanPageSpec,
    apply_annotations,
    apply_legal_signature,
    apply_true_redactions,
    build_organized_pdf,
    build_pdf_from_scans,
    compress_pdf,
    format_bytes,
    get_page_count,
    is_pdf_encrypted,
    open_pdf_reader,
    process_scan_image,
    protect_pdf_with_password,
    read_metadata,
    render_page_image,
    render_thumbnails,
    render_typed_signature,
    strip_metadata_only,
)
from .i18n import get_language, get_tab_guide, set_language, tr
from .security import (
    LegalSignConfig,
    LegalSignResult,
    VerificationReport,
    generate_document_password,
    load_or_create_signer_identity,
    verify_legal_pdf,
)

BG = "#0b1120"
SURFACE = "#111827"
SURFACE2 = "#1e293b"
BORDER = "#334155"
FG = "#f1f5f9"
MUTED = "#94a3b8"
ACCENT = "#10b981"
ACCENT_DARK = "#052e16"
DANGER = "#ef4444"

NETWORK_MODULES = ("socket", "http", "urllib", "requests", "webbrowser", "ftplib", "ssl")


def _fit_image(img: Image.Image, max_w: int, max_h: int) -> tuple[Image.Image, float]:
    w, h = img.size
    scale = min(max_w / max(w, 1), max_h / max(h, 1), 1.0)
    nw = max(1, int(round(w * scale)))
    nh = max(1, int(round(h * scale)))
    return img.resize((nw, nh), Image.Resampling.LANCZOS), scale


def _make_wrapped_label(parent: tk.Widget, initial_wrap: int = 240, **kwargs: object) -> tk.Label:
    """Create a left-aligned tk.Label whose wraplength auto-tracks its real width (DPI-safe, never clips)."""
    kwargs.setdefault("anchor", "w")
    kwargs.setdefault("justify", "left")
    kwargs["wraplength"] = initial_wrap
    lbl = tk.Label(parent, **kwargs)

    def _on_cfg(event: tk.Event) -> None:
        avail = max(100, event.width - 12)
        if abs(int(lbl.cget("wraplength")) - avail) > 4:
            lbl.configure(wraplength=avail)

    lbl.bind("<Configure>", _on_cfg)
    return lbl


def _ask_pdf_password(parent: tk.Widget, pdf_path: str) -> tuple[bool, str | None]:
    """
    If pdf_path is password-protected, prompt the user cleanly until unlocked or cancelled.
    Returns (ok, password_or_none).
    """
    try:
        if not is_pdf_encrypted(pdf_path):
            return True, None
    except Exception as exc:
        messagebox.showerror(
            tr("err_read_pdf_title"),
            tr("err_inspect_pdf", name=Path(pdf_path).name, exc=exc),
            parent=parent,
        )
        return False, None

    result: dict[str, object] = {"ok": False, "password": None}
    dlg = tk.Toplevel(parent)
    dlg.title(tr("pw_dlg_title"))
    dlg.configure(bg=SURFACE)
    dlg.resizable(False, False)
    dlg.transient(parent.winfo_toplevel())
    dlg.grab_set()

    tk.Label(
        dlg,
        text=tr("pw_dlg_heading"),
        bg=SURFACE,
        fg=FG,
        font=("Segoe UI", 12, "bold"),
    ).pack(anchor="w", padx=18, pady=(16, 4))
    tk.Label(
        dlg,
        text=tr("pw_dlg_desc", name=Path(pdf_path).name),
        bg=SURFACE,
        fg=MUTED,
        justify="left",
        font=("Segoe UI", 9),
    ).pack(anchor="w", padx=18, pady=(0, 10))

    pw_var = tk.StringVar()
    show_var = tk.BooleanVar(value=False)
    entry = tk.Entry(
        dlg,
        textvariable=pw_var,
        show="•",
        bg=SURFACE2,
        fg=FG,
        insertbackground=FG,
        relief="flat",
        width=36,
        font=("Consolas", 11),
    )
    entry.pack(padx=18, ipady=6)
    entry.focus_set()

    def _toggle_show() -> None:
        entry.config(show="" if show_var.get() else "•")

    ttk.Checkbutton(dlg, text=tr("pw_show"), variable=show_var, command=_toggle_show).pack(anchor="w", padx=18, pady=(6, 4))
    err_lbl = tk.Label(dlg, text="", bg=SURFACE, fg="#fca5a5", font=("Segoe UI", 9))
    err_lbl.pack(anchor="w", padx=18, pady=(0, 6))

    def _submit(_event: object = None) -> None:
        pw = pw_var.get()
        if not pw:
            err_lbl.config(text=tr("pw_enter_err"))
            return
        try:
            open_pdf_reader(pdf_path, password=pw)
            result["ok"] = True
            result["password"] = pw
            dlg.destroy()
        except Exception:
            err_lbl.config(text=tr("pw_wrong_err"))
            entry.selection_range(0, tk.END)
            entry.focus_set()

    btns = tk.Frame(dlg, bg=SURFACE)
    btns.pack(fill="x", padx=18, pady=(4, 16))
    ttk.Button(btns, text=tr("pw_btn_unlock"), style="Accent.TButton", command=_submit).pack(side="right")
    ttk.Button(btns, text=tr("btn_cancel"), command=dlg.destroy).pack(side="right", padx=(0, 8))

    entry.bind("<Return>", _submit)
    dlg.wait_window()
    return bool(result["ok"]), result["password"] if result["ok"] else None


def _show_legal_handoff_dialog(parent: tk.Widget, res: LegalSignResult) -> None:
    """Display the issued Recipient Password & Signer Key Fingerprint with 1-click copy buttons."""
    dlg = tk.Toplevel(parent)
    dlg.title(tr("handoff_title"))
    dlg.configure(bg=SURFACE)
    dlg.resizable(False, False)
    dlg.transient(parent.winfo_toplevel())
    dlg.grab_set()

    tk.Label(
        dlg,
        text=tr("handoff_heading", stage=res.stage_number),
        bg=SURFACE,
        fg="#6ee7b7",
        font=("Segoe UI", 12, "bold"),
    ).pack(anchor="w", padx=20, pady=(16, 4))
    tk.Label(
        dlg,
        text=tr(
            "handoff_desc",
            name=Path(res.output_path).name,
            pages=", ".join(str(p) for p in res.certificate_page_numbers),
        ),
        bg=SURFACE,
        fg=MUTED,
        justify="left",
        font=("Segoe UI", 9),
    ).pack(anchor="w", padx=20, pady=(0, 12))

    def _copy(value: str, btn: ttk.Button, orig: str) -> None:
        dlg.clipboard_clear()
        dlg.clipboard_append(value)
        dlg.update()
        btn.config(text=tr("btn_copied"))
        dlg.after(1500, lambda: btn.config(text=orig) if btn.winfo_exists() else None)

    def _add_copy_row(label: str, value: str, btn_text: str) -> None:
        tk.Label(dlg, text=label, bg=SURFACE, fg=FG, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20, pady=(4, 2))
        row = tk.Frame(dlg, bg=SURFACE)
        row.pack(fill="x", padx=20, pady=(0, 6))
        box = tk.Entry(row, bg=SURFACE2, fg="#a7f3d0", font=("Consolas", 11, "bold"), relief="flat", width=36)
        box.insert(0, value)
        box.config(state="readonly", readonlybackground=SURFACE2)
        box.pack(side="left", ipady=5, padx=(0, 8))
        b = ttk.Button(row, text=btn_text)
        b.config(command=lambda: _copy(value, b, btn_text))
        b.pack(side="left")

    if res.recipient_password:
        _add_copy_row(tr("handoff_pw_lbl"), res.recipient_password, tr("handoff_copy_pw"))
    else:
        tk.Label(
            dlg,
            text=tr("handoff_no_pw_note"),
            bg=SURFACE,
            fg="#fde68a",
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=20, pady=(2, 6))

    _add_copy_row(tr("handoff_fp_lbl"), res.signer_fingerprint, tr("handoff_copy_key"))
    _add_copy_row(tr("handoff_hash_lbl"), res.document_sha256[:32] + "...", tr("handoff_copy_hash"))

    ttk.Button(dlg, text=tr("btn_done"), style="Accent.TButton", command=dlg.destroy).pack(anchor="e", padx=20, pady=(10, 16))
    dlg.wait_window()


class ClearPdfDesktopApp:
    _TAB_KEYS = ("sign", "organize", "redact", "compress", "scan", "verify")

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        main_w = min(1160, max(920, sw - 430))
        main_h = min(780, max(640, sh - 90))
        self.root.geometry(f"{main_w}x{main_h}+18+24")
        self.root.minsize(900, 640)
        self.root.configure(bg=BG)

        self._configure_styles()
        self._header_frame: tk.Frame | None = None
        self.notebook: ttk.Notebook | None = None
        self._guide_win: tk.Toplevel | None = None
        self._guide_content: tk.Frame | None = None
        self._guide_canvas: tk.Canvas | None = None
        self._guide_hdr_lbl: tk.Label | None = None
        self._guide_sub_lbl: tk.Label | None = None
        self._guide_en_btn: tk.Button | None = None
        self._guide_es_btn: tk.Button | None = None
        self._build_all(selected_tab=0)
        self.root.after(60, self._show_startup_notice)

    def _build_all(self, selected_tab: int = 0) -> None:
        self.root.title(tr("app_title", version=__version__))

        if self._header_frame is not None:
            self._header_frame.destroy()
        if self.notebook is not None:
            self.notebook.destroy()

        self._build_header()

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=14, pady=(6, 12))

        self.organize_tab = OrganizeTab(self.notebook)
        self.redact_tab = RedactTab(self.notebook)
        self.sign_tab = SignFillTab(self.notebook)
        self.compress_tab = CompressCleanTab(self.notebook)
        self.scan_tab = ScanToPdfTab(self.notebook)
        self.verify_tab = VerifySecurityTab(self.notebook)

        self.notebook.add(self.sign_tab, text=tr("tab_sign"))
        self.notebook.add(self.organize_tab, text=tr("tab_organize"))
        self.notebook.add(self.redact_tab, text=tr("tab_redact"))
        self.notebook.add(self.compress_tab, text=tr("tab_compress"))
        self.notebook.add(self.scan_tab, text=tr("tab_scan"))
        self.notebook.add(self.verify_tab, text=tr("tab_verify"))

        if 0 <= selected_tab < 6:
            self.notebook.select(selected_tab)
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

    def _current_tab_key(self) -> str:
        if self.notebook is None:
            return "sign"
        try:
            idx = self.notebook.index(self.notebook.select())
            if 0 <= idx < len(self._TAB_KEYS):
                return self._TAB_KEYS[idx]
        except Exception:
            pass
        return "sign"

    def _on_tab_changed(self, _event: tk.Event | None = None) -> None:
        if self._guide_win is not None and self._guide_win.winfo_exists():
            self._render_guide_content()

    def _open_guide_window(self) -> None:
        if self._guide_win is not None and self._guide_win.winfo_exists():
            self._render_guide_content()
            self._guide_win.deiconify()
            self._guide_win.lift()
            return

        win = tk.Toplevel(self.root)
        win.title(tr("guide_win_title"))
        win.configure(bg=BG)
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        rx = self.root.winfo_x()
        ry = self.root.winfo_y()
        rw = self.root.winfo_width()
        rh = self.root.winfo_height()

        gw = min(410, max(320, sw - (rx + rw) - 24))
        gx = min(sw - gw - 10, rx + rw + 10)
        gy = max(12, ry)
        gh = min(rh, sh - 80)
        win.geometry(f"{gw}x{gh}+{gx}+{gy}")
        win.minsize(310, 420)
        self._guide_win = win

        def _on_close() -> None:
            if self._guide_win is not None and self._guide_win.winfo_exists():
                self._guide_win.destroy()
            self._guide_win = None
            self._guide_content = None
            self._guide_canvas = None

        win.protocol("WM_DELETE_WINDOW", _on_close)

        hdr = tk.Frame(win, bg=SURFACE, padx=14, pady=10)
        hdr.pack(fill="x")
        top_row = tk.Frame(hdr, bg=SURFACE)
        top_row.pack(fill="x")
        self._guide_hdr_lbl = tk.Label(
            top_row,
            text=tr("guide_win_title"),
            bg=SURFACE,
            fg="#6ee7b7",
            font=("Segoe UI", 11, "bold"),
        )
        self._guide_hdr_lbl.pack(side="left")

        lang_box = tk.Frame(top_row, bg=SURFACE2, padx=2, pady=2)
        lang_box.pack(side="right")
        cur_lang = get_language()
        self._guide_en_btn = tk.Button(
            lang_box,
            text="EN",
            bg=ACCENT if cur_lang == "en" else SURFACE,
            fg=ACCENT_DARK if cur_lang == "en" else FG,
            relief="flat",
            padx=7,
            pady=1,
            font=("Segoe UI", 8, "bold"),
            cursor="hand2",
            command=lambda: self._switch_language("en"),
        )
        self._guide_en_btn.pack(side="left", padx=(0, 2))
        self._guide_es_btn = tk.Button(
            lang_box,
            text="ES",
            bg=ACCENT if cur_lang == "es" else SURFACE,
            fg=ACCENT_DARK if cur_lang == "es" else FG,
            relief="flat",
            padx=7,
            pady=1,
            font=("Segoe UI", 8, "bold"),
            cursor="hand2",
            command=lambda: self._switch_language("es"),
        )
        self._guide_es_btn.pack(side="left")

        self._guide_sub_lbl = tk.Label(
            hdr,
            text=tr("guide_subtitle"),
            bg=SURFACE,
            fg=MUTED,
            font=("Segoe UI", 8),
        )
        self._guide_sub_lbl.pack(anchor="w", pady=(3, 0))

        body_wrap = tk.Frame(win, bg=BG)
        body_wrap.pack(fill="both", expand=True)

        g_canvas = tk.Canvas(body_wrap, bg=BG, highlightthickness=0, borderwidth=0)
        g_vsb = ttk.Scrollbar(body_wrap, orient="vertical", command=g_canvas.yview)
        g_canvas.configure(yscrollcommand=g_vsb.set)
        g_vsb.pack(side="right", fill="y")
        g_canvas.pack(side="left", fill="both", expand=True)
        self._guide_canvas = g_canvas

        content = tk.Frame(g_canvas, bg=BG, padx=14, pady=12)
        win_id = g_canvas.create_window((0, 0), window=content, anchor="nw")
        self._guide_content = content

        def _sync_g_scroll(_e: tk.Event) -> None:
            g_canvas.configure(scrollregion=g_canvas.bbox("all"))

        def _sync_g_width(e: tk.Event) -> None:
            g_canvas.itemconfigure(win_id, width=e.width)

        def _on_g_wheel(e: tk.Event) -> None:
            delta = -1 if e.delta > 0 else 1
            g_canvas.yview_scroll(delta * 3, "units")

        content.bind("<Configure>", _sync_g_scroll)
        g_canvas.bind("<Configure>", _sync_g_width)
        g_canvas.bind("<MouseWheel>", _on_g_wheel)
        content.bind("<MouseWheel>", _on_g_wheel)

        self._render_guide_content()

    def _render_guide_content(self) -> None:
        if self._guide_win is None or not self._guide_win.winfo_exists() or self._guide_content is None:
            return
        self._guide_win.title(tr("guide_win_title"))
        if self._guide_hdr_lbl is not None:
            self._guide_hdr_lbl.config(text=tr("guide_win_title"))
        if self._guide_sub_lbl is not None:
            self._guide_sub_lbl.config(text=tr("guide_subtitle"))
        cur = get_language()
        if self._guide_en_btn is not None:
            self._guide_en_btn.config(bg=ACCENT if cur == "en" else SURFACE, fg=ACCENT_DARK if cur == "en" else FG)
        if self._guide_es_btn is not None:
            self._guide_es_btn.config(bg=ACCENT if cur == "es" else SURFACE, fg=ACCENT_DARK if cur == "es" else FG)

        for child in self._guide_content.winfo_children():
            child.destroy()

        guide = get_tab_guide(self._current_tab_key())
        title = str(guide["title"])
        purpose = str(guide["purpose"])
        steps = list(guide["steps"])  # type: ignore[arg-type]
        tip = str(guide["tip"])

        tk.Label(
            self._guide_content,
            text=title,
            bg=BG,
            fg=FG,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        purpose_box = tk.Frame(self._guide_content, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
        purpose_box.pack(fill="x", pady=(0, 10))
        _make_wrapped_label(
            purpose_box,
            initial_wrap=330,
            text=purpose,
            bg=SURFACE,
            fg="#cbd5e1",
            font=("Segoe UI", 9),
        ).pack(fill="x")

        for idx, step_text in enumerate(steps, start=1):
            row = tk.Frame(self._guide_content, bg=SURFACE2, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=8)
            row.pack(fill="x", pady=(0, 7))
            badge = tk.Label(
                row,
                text=str(idx),
                bg=ACCENT,
                fg=ACCENT_DARK,
                font=("Segoe UI", 9, "bold"),
                width=2,
            )
            badge.pack(side="left", anchor="n", padx=(0, 9), pady=(1, 0))
            _make_wrapped_label(
                row,
                initial_wrap=290,
                text=str(step_text),
                bg=SURFACE2,
                fg=FG,
                font=("Segoe UI", 9),
            ).pack(side="left", fill="x", expand=True)

        tip_box = tk.Frame(self._guide_content, bg="#2b2111", highlightbackground="#f59e0b", highlightthickness=1, padx=10, pady=9)
        tip_box.pack(fill="x", pady=(4, 6))
        tk.Label(
            tip_box,
            text=tr("guide_tip_hdr"),
            bg="#2b2111",
            fg="#fbbf24",
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 3))
        _make_wrapped_label(
            tip_box,
            initial_wrap=320,
            text=tip,
            bg="#2b2111",
            fg="#fef3c7",
            font=("Segoe UI", 9),
        ).pack(fill="x")

        if self._guide_canvas is not None:
            self._guide_canvas.yview_moveto(0.0)

    def _switch_language(self, lang: str) -> None:
        if get_language() == lang:
            return
        active_idx = 0
        if self.notebook is not None:
            try:
                active_idx = self.notebook.index(self.notebook.select())
            except Exception:
                active_idx = 0
        set_language(lang)
        self._build_all(selected_tab=active_idx)
        self._render_guide_content()

    def _show_startup_notice(self) -> None:
        dlg = tk.Toplevel(self.root)
        dlg.title(tr("notice_dlg_title"))
        dlg.configure(bg=BG)
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.geometry("720x520")
        dlg.minsize(580, 440)
        dlg.protocol("WM_DELETE_WINDOW", self.root.destroy)

        outer = tk.Frame(dlg, bg=BG, padx=22, pady=18)
        outer.pack(fill="both", expand=True)

        top_row = tk.Frame(outer, bg=BG)
        top_row.pack(fill="x", pady=(0, 10))
        hdr_lbl = tk.Label(
            top_row,
            text=tr("notice_heading"),
            bg=BG,
            fg="#fbbf24",
            font=("Segoe UI", 13, "bold"),
        )
        hdr_lbl.pack(side="left")

        lang_frame = tk.Frame(top_row, bg=SURFACE2, padx=2, pady=2)
        lang_frame.pack(side="right")

        priv_card = tk.Frame(outer, bg="#2b2111", highlightbackground="#f59e0b", highlightthickness=2, padx=14, pady=12)
        priv_card.pack(fill="x", pady=(0, 10))
        priv_lbl = _make_wrapped_label(
            priv_card,
            initial_wrap=640,
            text=tr("notice_privacy"),
            bg="#2b2111",
            fg="#fef3c7",
            font=("Segoe UI", 10, "bold"),
        )
        priv_lbl.pack(fill="x")

        legal_card = tk.Frame(outer, bg="#1f1419", highlightbackground="#ef4444", highlightthickness=2, padx=14, pady=12)
        legal_card.pack(fill="both", expand=True, pady=(0, 14))
        legal_lbl = _make_wrapped_label(
            legal_card,
            initial_wrap=640,
            text=tr("notice_legal"),
            bg="#1f1419",
            fg="#e2e8f0",
            font=("Segoe UI", 9),
        )
        legal_lbl.pack(fill="both", expand=True)

        btn_row = tk.Frame(outer, bg=BG)
        btn_row.pack(fill="x")
        exit_btn = ttk.Button(btn_row, text=tr("notice_exit"), command=self.root.destroy)
        exit_btn.pack(side="left")
        accept_btn = ttk.Button(btn_row, text=tr("notice_accept"), style="Accent.TButton", command=dlg.destroy)
        accept_btn.pack(side="right")

        def _refresh_modal_lang(lang: str) -> None:
            self._switch_language(lang)
            dlg.title(tr("notice_dlg_title"))
            hdr_lbl.config(text=tr("notice_heading"))
            priv_lbl.config(text=tr("notice_privacy"))
            legal_lbl.config(text=tr("notice_legal"))
            exit_btn.config(text=tr("notice_exit"))
            accept_btn.config(text=tr("notice_accept"))
            cur = get_language()
            en_btn.config(bg=ACCENT if cur == "en" else SURFACE2, fg=ACCENT_DARK if cur == "en" else FG)
            es_btn.config(bg=ACCENT if cur == "es" else SURFACE2, fg=ACCENT_DARK if cur == "es" else FG)

        cur_lang = get_language()
        en_btn = tk.Button(
            lang_frame,
            text="English",
            bg=ACCENT if cur_lang == "en" else SURFACE2,
            fg=ACCENT_DARK if cur_lang == "en" else FG,
            relief="flat",
            padx=9,
            pady=2,
            font=("Segoe UI", 8, "bold"),
            command=lambda: _refresh_modal_lang("en"),
        )
        en_btn.pack(side="left", padx=(0, 2))
        es_btn = tk.Button(
            lang_frame,
            text="Español",
            bg=ACCENT if cur_lang == "es" else SURFACE2,
            fg=ACCENT_DARK if cur_lang == "es" else FG,
            relief="flat",
            padx=9,
            pady=2,
            font=("Segoe UI", 8, "bold"),
            command=lambda: _refresh_modal_lang("es"),
        )
        es_btn.pack(side="left")

        dlg.update_idletasks()
        x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - dlg.winfo_width()) // 2)
        y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - dlg.winfo_height()) // 2)
        dlg.geometry(f"+{x}+{y}")
        accept_btn.focus_set()
        dlg.wait_window()
        if self.root.winfo_exists():
            self.root.after(80, self._open_guide_window)

    def _configure_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", background=BG, foreground=FG, font=("Segoe UI", 10))
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=SURFACE, relief="flat")
        style.configure("TLabel", background=BG, foreground=FG)
        style.configure("Card.TLabel", background=SURFACE, foreground=FG)
        style.configure("Muted.TLabel", background=SURFACE, foreground=MUTED, font=("Segoe UI", 9))
        style.configure("Heading.TLabel", background=BG, foreground=FG, font=("Segoe UI", 13, "bold"))
        style.configure("CardHeading.TLabel", background=SURFACE, foreground=FG, font=("Segoe UI", 11, "bold"))

        style.configure(
            "TButton",
            background=SURFACE2,
            foreground=FG,
            bordercolor=BORDER,
            padding=(12, 6),
            font=("Segoe UI", 9, "bold"),
        )
        style.map("TButton", background=[("active", "#273449"), ("disabled", "#162033")])

        style.configure(
            "Accent.TButton",
            background=ACCENT,
            foreground=ACCENT_DARK,
            bordercolor=ACCENT,
            padding=(14, 7),
            font=("Segoe UI", 9, "bold"),
        )
        style.map("Accent.TButton", background=[("active", "#34d399"), ("disabled", "#1f3d33")])

        style.configure(
            "Danger.TButton",
            background="#3f1d24",
            foreground="#fca5a5",
            bordercolor="#7f1d1d",
            padding=(10, 6),
            font=("Segoe UI", 9, "bold"),
        )
        style.map("Danger.TButton", background=[("active", "#5a222d")])

        style.configure("TCheckbutton", background=SURFACE, foreground=FG)
        style.map("TCheckbutton", background=[("active", SURFACE)])
        style.configure("TRadiobutton", background=SURFACE, foreground=FG)
        style.map("TRadiobutton", background=[("active", SURFACE)])

        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background=SURFACE,
            foreground=MUTED,
            padding=(14, 8),
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", SURFACE2)],
            foreground=[("selected", "#6ee7b7")],
        )

    def _build_header(self) -> None:
        bar = tk.Frame(self.root, bg=SURFACE, height=56)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        self._header_frame = bar

        left = tk.Frame(bar, bg=SURFACE)
        left.pack(side="left", padx=16, pady=8)
        tk.Label(
            left,
            text=tr("header_brand"),
            bg=SURFACE,
            fg=FG,
            font=("Segoe UI", 13, "bold"),
        ).pack(side="left")
        tk.Label(
            left,
            text=tr("header_tagline"),
            bg=SURFACE,
            fg=MUTED,
            font=("Segoe UI", 9),
        ).pack(side="left")

        right = tk.Frame(bar, bg=SURFACE)
        right.pack(side="right", padx=16)

        # Language Selector (EN / ES)
        lang = get_language()
        lang_box = tk.Frame(right, bg=SURFACE2, padx=4, pady=3, highlightthickness=1, highlightbackground=BORDER)
        lang_box.pack(side="left", padx=(0, 12))
        tk.Label(lang_box, text=tr("lang_label"), bg=SURFACE2, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(4, 4))
        for code, lbl in [("en", "English"), ("es", "Español")]:
            active = lang == code
            tk.Button(
                lang_box,
                text=lbl,
                bg=ACCENT if active else SURFACE,
                fg=ACCENT_DARK if active else FG,
                activebackground="#34d399" if active else "#273449",
                activeforeground=ACCENT_DARK if active else FG,
                relief="flat",
                padx=8,
                pady=2,
                font=("Segoe UI", 8, "bold"),
                cursor="hand2",
                command=lambda c=code: self._switch_language(c),
            ).pack(side="left", padx=2)

        tk.Button(
            right,
            text=tr("btn_guide"),
            bg=SURFACE2,
            fg="#6ee7b7",
            activebackground="#273449",
            activeforeground="#a7f3d0",
            relief="flat",
            padx=11,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
            command=self._open_guide_window,
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            right,
            text=tr("btn_zero_net"),
            bg="#064e3b",
            fg="#6ee7b7",
            activebackground="#065f46",
            activeforeground="#a7f3d0",
            relief="flat",
            padx=12,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
            command=self._show_privacy_audit,
        ).pack(side="left")

    def _show_privacy_audit(self) -> None:
        loaded_net = [m for m in NETWORK_MODULES if m in sys.modules]
        app_dir = Path(__file__).resolve().parent
        app_imports_net: list[str] = []
        for py_file in app_dir.glob("*.py"):
            try:
                content = py_file.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for line in content.splitlines():
                stripped = line.strip()
                if stripped.startswith(("import ", "from ")):
                    for mod in NETWORK_MODULES:
                        if f" {mod}" in stripped:
                            app_imports_net.append(f"{py_file.name}: {stripped}")

        summary = tr(
            "privacy_body",
            app_net_count=len(app_imports_net),
            loaded_count=len(loaded_net),
            loaded_list=", ".join(loaded_net) if loaded_net else tr("none_word"),
        )
        messagebox.showinfo(tr("privacy_title"), summary)


# ---------------------------------------------------------------------------
# Tab 1: Organize & Merge
# ---------------------------------------------------------------------------
class OrganizeTab(ttk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent)
        self.pages: list[OrganizedPage] = []
        self.thumbs: list[Image.Image] = []
        self._photo_refs: list[ImageTk.PhotoImage] = []
        self.selected_idx: int | None = None
        self.strip_meta_var = tk.BooleanVar(value=True)

        self._build_ui()

    def _build_ui(self) -> None:
        top = tk.Frame(self, bg=SURFACE, padx=12, pady=10)
        top.pack(fill="x", padx=8, pady=(8, 6))

        ttk.Button(top, text=tr("org_add_pdfs"), style="Accent.TButton", command=self._add_pdfs).pack(side="left", padx=(0, 8))
        ttk.Button(top, text=tr("org_move_up"), command=lambda: self._move(-1)).pack(side="left", padx=4)
        ttk.Button(top, text=tr("org_move_down"), command=lambda: self._move(1)).pack(side="left", padx=4)
        ttk.Button(top, text=tr("org_rotate"), command=self._rotate).pack(side="left", padx=4)
        ttk.Button(top, text=tr("org_toggle_extract"), command=self._toggle_extract).pack(side="left", padx=4)
        ttk.Button(top, text=tr("org_delete"), style="Danger.TButton", command=self._delete).pack(side="left", padx=4)

        ttk.Button(top, text=tr("org_clear_all"), style="Danger.TButton", command=self._clear).pack(side="right")

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=8, pady=4)

        left = tk.Frame(body, bg=SURFACE, padx=10, pady=10)
        left.pack(side="left", fill="both", expand=True)

        tk.Label(left, text=tr("org_list_hint"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 6))
        list_wrap = tk.Frame(left, bg=SURFACE)
        list_wrap.pack(fill="both", expand=True)

        self.listbox = tk.Listbox(
            list_wrap,
            bg=SURFACE2,
            fg=FG,
            selectbackground="#065f46",
            selectforeground="#ecfdf5",
            font=("Consolas", 10),
            activestyle="none",
            borderwidth=0,
            highlightthickness=1,
            highlightcolor=ACCENT,
        )
        sb = ttk.Scrollbar(list_wrap, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=sb.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.listbox.bind("<<ListboxSelect>>", self._on_select)
        self.listbox.bind("<Double-Button-1>", lambda _e: self._toggle_extract())

        right = tk.Frame(body, bg=SURFACE, width=320, padx=12, pady=12)
        right.pack(side="right", fill="y", padx=(10, 0))
        right.pack_propagate(False)

        tk.Label(right, text=tr("org_preview_heading"), bg=SURFACE, fg=FG, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.preview_label = tk.Label(right, text=tr("org_preview_empty"), bg="#070b14", fg=MUTED, width=34, height=18)
        self.preview_label.pack(fill="both", expand=True, pady=10)

        ttk.Checkbutton(right, text=tr("org_strip_meta"), variable=self.strip_meta_var).pack(anchor="w", pady=(0, 10))
        ttk.Button(right, text=tr("org_export_all"), style="Accent.TButton", command=lambda: self._export(False)).pack(fill="x", pady=3)
        ttk.Button(right, text=tr("org_export_marked"), command=lambda: self._export(True)).pack(fill="x", pady=3)

        self.status_lbl = _make_wrapped_label(right, initial_wrap=260, text="", bg=SURFACE, fg="#6ee7b7", font=("Segoe UI", 9))
        self.status_lbl.pack(fill="x", anchor="w", pady=(8, 0))

    def _add_pdfs(self) -> None:
        paths = filedialog.askopenfilenames(title=tr("org_select_title"), filetypes=[(tr("filetype_pdf"), "*.pdf")])
        if not paths:
            return
        added = 0
        for p in paths:
            try:
                ok, pw = _ask_pdf_password(self, p)
                if not ok:
                    continue
                thumbs = render_thumbnails(p, max_width=260, password=pw)
                for idx, th in enumerate(thumbs):
                    self.pages.append(OrganizedPage(source_path=p, page_index=idx, password=pw))
                    self.thumbs.append(th)
                    added += 1
            except Exception as exc:
                messagebox.showerror(tr("err_read_pdf_title"), tr("err_open_pdf_named", name=Path(p).name, exc=exc))
        self._refresh_list()
        if added:
            self.status_lbl.config(text=tr("org_loaded_status", count=added))

    def _refresh_list(self) -> None:
        self.listbox.delete(0, tk.END)
        mark_tag = tr("org_mark_tag")
        pad = " " * len(mark_tag)
        for i, p in enumerate(self.pages):
            mark = mark_tag if p.selected else pad
            rot = f" ({p.rotation}°)" if p.rotation else ""
            self.listbox.insert(tk.END, f"#{i + 1:02d} {mark}{Path(p.source_path).name} — p.{p.page_index + 1}{rot}")
        if self.selected_idx is not None and 0 <= self.selected_idx < len(self.pages):
            self.listbox.selection_set(self.selected_idx)
            self._show_preview(self.selected_idx)
        elif self.pages:
            self.selected_idx = 0
            self.listbox.selection_set(0)
            self._show_preview(0)
        else:
            self.selected_idx = None
            self.preview_label.config(image="", text=tr("org_preview_empty"))

    def _on_select(self, _event: tk.Event) -> None:
        sel = self.listbox.curselection()
        if not sel:
            return
        self.selected_idx = int(sel[0])
        self._show_preview(self.selected_idx)

    def _show_preview(self, idx: int) -> None:
        img = self.thumbs[idx]
        rot = self.pages[idx].rotation
        if rot:
            img = img.rotate(-rot, expand=True)
        fitted, _ = _fit_image(img, 280, 360)
        photo = ImageTk.PhotoImage(fitted)
        self._photo_refs = [photo]
        self.preview_label.config(image=photo, text="")

    def _move(self, delta: int) -> None:
        if self.selected_idx is None:
            return
        nxt = self.selected_idx + delta
        if not (0 <= nxt < len(self.pages)):
            return
        self.pages[self.selected_idx], self.pages[nxt] = self.pages[nxt], self.pages[self.selected_idx]
        self.thumbs[self.selected_idx], self.thumbs[nxt] = self.thumbs[nxt], self.thumbs[self.selected_idx]
        self.selected_idx = nxt
        self._refresh_list()

    def _rotate(self) -> None:
        if self.selected_idx is None:
            return
        self.pages[self.selected_idx].rotation = (self.pages[self.selected_idx].rotation + 90) % 360
        self._refresh_list()

    def _toggle_extract(self) -> None:
        if self.selected_idx is None:
            return
        self.pages[self.selected_idx].selected = not self.pages[self.selected_idx].selected
        self._refresh_list()

    def _delete(self) -> None:
        if self.selected_idx is None:
            return
        self.pages.pop(self.selected_idx)
        self.thumbs.pop(self.selected_idx)
        if self.selected_idx >= len(self.pages):
            self.selected_idx = len(self.pages) - 1 if self.pages else None
        self._refresh_list()

    def _clear(self) -> None:
        self.pages.clear()
        self.thumbs.clear()
        self.selected_idx = None
        self._refresh_list()
        self.status_lbl.config(text="")

    def _export(self, only_selected: bool) -> None:
        target = [p for p in self.pages if p.selected] if only_selected else list(self.pages)
        if not target:
            messagebox.showwarning(
                tr("org_no_pages_title"),
                tr("org_no_marked_msg") if only_selected else tr("org_no_added_msg"),
            )
            return
        default_name = f"{Path(target[0].source_path).stem}-{'extracted' if only_selected else 'organized'}.pdf"
        out = filedialog.asksaveasfilename(
            title=tr("org_save_title"),
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[(tr("filetype_pdf"), "*.pdf")],
        )
        if not out:
            return
        try:
            build_organized_pdf(target, out, strip_metadata=self.strip_meta_var.get())
            self.status_lbl.config(text=tr("org_saved_status", count=len(target), name=Path(out).name))
        except Exception as exc:
            messagebox.showerror(tr("org_export_failed"), str(exc))


# ---------------------------------------------------------------------------
# Tab 2: True Redact
# ---------------------------------------------------------------------------
class RedactTab(ttk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent)
        self.pdf_path: str | None = None
        self.pdf_password: str | None = None
        self.num_pages = 0
        self.page_num = 1
        self.redactions: dict[int, list[RedactionRect]] = {}
        self.strip_meta_var = tk.BooleanVar(value=True)

        self._photo: ImageTk.PhotoImage | None = None
        self._img_size = (1, 1)
        self._drag_start: tuple[int, int] | None = None
        self._draft_id: int | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=8, pady=8)

        left = tk.Frame(body, bg=SURFACE, padx=10, pady=10)
        left.pack(side="left", fill="both", expand=True)

        nav = tk.Frame(left, bg=SURFACE)
        nav.pack(fill="x", pady=(0, 8))
        ttk.Button(nav, text=tr("btn_open_pdf"), style="Accent.TButton", command=self._open_pdf).pack(side="left")
        ttk.Button(nav, text=tr("btn_prev"), command=lambda: self._goto(self.page_num - 1)).pack(side="left", padx=(10, 4))
        self.page_lbl = tk.Label(nav, text=tr("no_pdf_loaded"), bg=SURFACE, fg=FG, font=("Segoe UI", 9, "bold"))
        self.page_lbl.pack(side="left", padx=6)
        ttk.Button(nav, text=tr("btn_next"), command=lambda: self._goto(self.page_num + 1)).pack(side="left", padx=4)
        tk.Label(nav, text=tr("red_hint"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 9)).pack(side="right")

        self.canvas = tk.Canvas(left, bg="#070b14", highlightthickness=1, highlightbackground=BORDER, cursor="crosshair")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<ButtonPress-1>", self._on_down)
        self.canvas.bind("<B1-Motion>", self._on_move)
        self.canvas.bind("<ButtonRelease-1>", self._on_up)

        right = tk.Frame(body, bg=SURFACE, width=320, padx=14, pady=12)
        right.pack(side="right", fill="y", padx=(10, 0))
        right.pack_propagate(False)

        _make_wrapped_label(right, initial_wrap=270, text=tr("red_heading"), bg=SURFACE, fg=FG, font=("Segoe UI", 11, "bold")).pack(fill="x", anchor="w")
        _make_wrapped_label(
            right,
            initial_wrap=270,
            text=tr("red_desc"),
            bg=SURFACE,
            fg=MUTED,
            font=("Segoe UI", 9),
        ).pack(fill="x", anchor="w", pady=(6, 12))

        self.count_lbl = tk.Label(right, text=tr("red_counts", on_page=0, total=0), bg=SURFACE2, fg="#fde68a", padx=10, pady=8, font=("Segoe UI", 9, "bold"))
        self.count_lbl.pack(fill="x", pady=(0, 10))

        ttk.Button(right, text=tr("red_undo"), command=self._undo).pack(fill="x", pady=3)
        ttk.Button(right, text=tr("red_clear_page"), style="Danger.TButton", command=self._clear_page).pack(fill="x", pady=3)

        ttk.Checkbutton(right, text=tr("red_strip_meta"), variable=self.strip_meta_var).pack(anchor="w", pady=(14, 10))
        ttk.Button(right, text=tr("red_export"), style="Accent.TButton", command=self._export).pack(fill="x", pady=4)

        self.status_lbl = _make_wrapped_label(right, initial_wrap=270, text="", bg=SURFACE, fg="#6ee7b7", font=("Segoe UI", 9))
        self.status_lbl.pack(fill="x", anchor="w", pady=(10, 0))

    def _open_pdf(self) -> None:
        path = filedialog.askopenfilename(title=tr("red_open_title"), filetypes=[(tr("filetype_pdf"), "*.pdf")])
        if not path:
            return
        try:
            ok, pw = _ask_pdf_password(self, path)
            if not ok:
                return
            self.num_pages = get_page_count(path, password=pw)
            self.pdf_path = path
            self.pdf_password = pw
            self.page_num = 1
            self.redactions = {}
            self.status_lbl.config(text=tr("red_opened", name=Path(path).name))
            self._render_current()
        except Exception as exc:
            messagebox.showerror(tr("error_title"), tr("red_fail_open", exc=exc))

    def _goto(self, num: int) -> None:
        if not self.pdf_path or not (1 <= num <= self.num_pages):
            return
        self.page_num = num
        self._render_current()

    def _render_current(self) -> None:
        if not self.pdf_path:
            return
        self.page_lbl.config(text=tr("page_of", cur=self.page_num, total=self.num_pages))
        img = render_page_image(self.pdf_path, self.page_num - 1, dpi=140, password=self.pdf_password)
        self.canvas.update_idletasks()
        cw = max(500, self.canvas.winfo_width() - 16)
        ch = max(520, self.canvas.winfo_height() - 16)
        fitted, _ = _fit_image(img, cw, ch)
        self._img_size = fitted.size
        self._photo = ImageTk.PhotoImage(fitted)

        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self._photo)
        w, h = self._img_size
        for r in self.redactions.get(self.page_num, []):
            self.canvas.create_rectangle(
                r.x * w,
                r.y * h,
                (r.x + r.width) * w,
                (r.y + r.height) * h,
                fill="#000000",
                outline=DANGER,
                width=2,
            )
        self._update_counts()

    def _update_counts(self) -> None:
        on_page = len(self.redactions.get(self.page_num, []))
        total = sum(len(v) for v in self.redactions.values())
        self.count_lbl.config(text=tr("red_counts", on_page=on_page, total=total))

    def _on_down(self, event: tk.Event) -> None:
        if not self.pdf_path:
            return
        w, h = self._img_size
        x = max(0, min(w, event.x))
        y = max(0, min(h, event.y))
        self._drag_start = (x, y)
        self._draft_id = self.canvas.create_rectangle(x, y, x, y, outline=DANGER, width=2, dash=(4, 2))

    def _on_move(self, event: tk.Event) -> None:
        if self._drag_start is None or self._draft_id is None:
            return
        w, h = self._img_size
        x = max(0, min(w, event.x))
        y = max(0, min(h, event.y))
        self.canvas.coords(self._draft_id, self._drag_start[0], self._drag_start[1], x, y)

    def _on_up(self, event: tk.Event) -> None:
        if self._drag_start is None:
            return
        w, h = self._img_size
        x0, y0 = self._drag_start
        x1 = max(0, min(w, event.x))
        y1 = max(0, min(h, event.y))
        self._drag_start = None
        if self._draft_id is not None:
            self.canvas.delete(self._draft_id)
            self._draft_id = None

        left, right = sorted((x0, x1))
        top, bottom = sorted((y0, y1))
        if (right - left) < 6 or (bottom - top) < 5:
            return
        rect = RedactionRect(x=left / w, y=top / h, width=(right - left) / w, height=(bottom - top) / h)
        self.redactions.setdefault(self.page_num, []).append(rect)
        self._render_current()

    def _undo(self) -> None:
        rects = self.redactions.get(self.page_num, [])
        if rects:
            rects.pop()
            self._render_current()

    def _clear_page(self) -> None:
        self.redactions[self.page_num] = []
        self._render_current()

    def _export(self) -> None:
        total = sum(len(v) for v in self.redactions.values())
        if not self.pdf_path or total == 0:
            messagebox.showwarning(tr("red_nothing_title"), tr("red_nothing_msg"))
            return
        default_name = f"{Path(self.pdf_path).stem}-redacted.pdf"
        out = filedialog.asksaveasfilename(
            title=tr("red_save_title"),
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[(tr("filetype_pdf"), "*.pdf")],
        )
        if not out:
            return
        try:
            apply_true_redactions(
                self.pdf_path,
                self.redactions,
                out,
                dpi=200,
                strip_metadata=self.strip_meta_var.get(),
                password=self.pdf_password,
            )
            self.status_lbl.config(text=tr("red_saved", name=Path(out).name, total=total))
        except Exception as exc:
            messagebox.showerror(tr("red_failed"), str(exc))


# ---------------------------------------------------------------------------
# Tab 3: Sign & Legal Seal
# ---------------------------------------------------------------------------
class SignFillTab(ttk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent)
        self.pdf_path: str | None = None
        self.pdf_password: str | None = None
        self.incoming_report: VerificationReport | None = None
        self.num_pages = 0
        self.page_num = 1
        self.annotations: list[PageAnnotation] = []
        self.active_idx: int | None = None
        self.ink_color = "#0f172a"
        self.strip_meta_var = tk.BooleanVar(value=True)

        # Optional Password-Secured Legal PDF controls
        self.legal_mode_var = tk.BooleanVar(value=False)
        self.signer_role_var = tk.StringVar(value=tr("role_provider"))
        self.signer_name_var = tk.StringVar(value="")
        self.id_type_var = tk.StringVar(value=tr("id_dl"))
        self.id_ref_var = tk.StringVar(value="")
        self.id_doc_path: str = ""
        self.watermark_id_var = tk.BooleanVar(value=True)
        self.recipient_pw_var = tk.StringVar(value="")
        self.owner_pw_var = tk.StringVar(value="")
        self.show_pw_var = tk.BooleanVar(value=False)
        self.allow_print_var = tk.BooleanVar(value=True)

        self.sig_img = Image.new("RGBA", (1560, 300), (0, 0, 0, 0))
        self.sig_draw = ImageDraw.Draw(self.sig_img)
        self._sig_last: tuple[int, int] | None = None
        self._sig_has_ink = False

        self._page_photo: ImageTk.PhotoImage | None = None
        self._cached_page_key: tuple | None = None
        self._cached_page_img: Image.Image | None = None
        self._overlay_photos: list[ImageTk.PhotoImage] = []
        self._img_size = (1, 1)
        self._drag_offset: tuple[float, float] | None = None
        self._drag_mode: str | None = None
        self._resize_ratio: float = 0.28

        self._build_ui()

    def _build_ui(self) -> None:
        # Full-Width Spacious Signature Pad (3x wider x 2x taller)
        sig_top = tk.Frame(self, bg=SURFACE, padx=10, pady=8)
        sig_top.pack(fill="x", padx=8, pady=(8, 0))

        sig_hdr = tk.Frame(sig_top, bg=SURFACE)
        sig_hdr.pack(fill="x", pady=(0, 4))
        tk.Label(sig_hdr, text=tr("sign_draw_heading"), bg=SURFACE, fg=FG, font=("Segoe UI", 10, "bold")).pack(side="left")

        tk.Label(sig_hdr, text=tr("sign_ink"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(14, 4))
        for label, color in [(tr("ink_black"), "#0f172a"), (tr("ink_navy"), "#1d4ed8"), (tr("ink_green"), "#065f46")]:
            tk.Button(
                sig_hdr,
                text=label,
                bg=color,
                fg="#ffffff",
                relief="flat",
                padx=8,
                pady=2,
                font=("Segoe UI", 8, "bold"),
                command=lambda c=color: self._set_ink(c),
            ).pack(side="left", padx=3)

        ttk.Button(sig_hdr, text=tr("sign_clear_pad"), command=self._clear_sig).pack(side="right")
        ttk.Button(sig_hdr, text=tr("sign_place_drawn"), style="Accent.TButton", command=self._place_drawn_sig).pack(side="right", padx=(0, 6))

        self.sig_canvas = tk.Canvas(
            sig_top,
            bg="#ffffff",
            width=930,
            height=172,
            highlightthickness=1,
            highlightbackground=BORDER,
            cursor="crosshair",
        )
        self.sig_canvas.pack(fill="x")
        self.sig_canvas.bind("<ButtonPress-1>", self._sig_down)
        self.sig_canvas.bind("<B1-Motion>", self._sig_move)
        self.sig_canvas.bind("<ButtonRelease-1>", self._sig_up)

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=8, pady=8)

        left = tk.Frame(body, bg=SURFACE, padx=10, pady=10)
        left.pack(side="left", fill="both", expand=True)

        nav = tk.Frame(left, bg=SURFACE)
        nav.pack(fill="x", pady=(0, 6))
        ttk.Button(nav, text=tr("btn_open_pdf"), style="Accent.TButton", command=self._open_pdf).pack(side="left")
        ttk.Button(nav, text=tr("btn_prev"), command=lambda: self._goto(self.page_num - 1)).pack(side="left", padx=(10, 4))
        self.page_lbl = tk.Label(nav, text=tr("no_pdf_loaded"), bg=SURFACE, fg=FG, font=("Segoe UI", 9, "bold"))
        self.page_lbl.pack(side="left", padx=6)
        ttk.Button(nav, text=tr("btn_next"), command=lambda: self._goto(self.page_num + 1)).pack(side="left", padx=4)
        tk.Label(nav, text=tr("sign_hint"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 9)).pack(side="right")

        self.verify_banner = _make_wrapped_label(
            left,
            initial_wrap=500,
            text="",
            bg="#064e3b",
            fg="#a7f3d0",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=5,
        )

        self._pdf_wrap = tk.Frame(left, bg=SURFACE)
        self._pdf_wrap.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(self._pdf_wrap, bg="#070b14", highlightthickness=1, highlightbackground=BORDER)
        pdf_vsb = ttk.Scrollbar(self._pdf_wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=pdf_vsb.set)
        pdf_vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.canvas.bind("<ButtonPress-1>", self._canvas_down)
        self.canvas.bind("<B1-Motion>", self._canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._canvas_up)
        self.canvas.bind("<Motion>", self._canvas_hover)
        self.canvas.bind("<MouseWheel>", self._on_pdf_wheel)
        self.canvas.bind("<Configure>", self._on_pdf_resize)

        right_outer = tk.Frame(body, bg=SURFACE, width=380)
        right_outer.pack(side="right", fill="y", padx=(10, 0))
        right_outer.pack_propagate(False)

        self._side_canvas = tk.Canvas(right_outer, bg=SURFACE, highlightthickness=0, borderwidth=0)
        side_sb = ttk.Scrollbar(right_outer, orient="vertical", command=self._side_canvas.yview)
        self._side_canvas.configure(yscrollcommand=side_sb.set)
        side_sb.pack(side="right", fill="y")
        self._side_canvas.pack(side="left", fill="both", expand=True)

        right = tk.Frame(self._side_canvas, bg=SURFACE, padx=12, pady=10)
        self._side_window = self._side_canvas.create_window((0, 0), window=right, anchor="nw")

        def _sync_scroll(_e: tk.Event) -> None:
            self._side_canvas.configure(scrollregion=self._side_canvas.bbox("all"))

        def _sync_width(e: tk.Event) -> None:
            self._side_canvas.itemconfigure(self._side_window, width=e.width)

        right.bind("<Configure>", _sync_scroll)
        self._side_canvas.bind("<Configure>", _sync_width)

        tk.Label(right, text=tr("sign_or_type"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        typed_row = tk.Frame(right, bg=SURFACE)
        typed_row.pack(fill="x", pady=(2, 8))
        self.typed_entry = tk.Entry(typed_row, bg=SURFACE2, fg=FG, insertbackground=FG, relief="flat")
        self.typed_entry.pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 6))
        ttk.Button(typed_row, text=tr("sign_place_btn"), command=self._place_typed_sig).pack(side="right")

        tk.Label(right, text=tr("sign_add_text"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        self.text_entry = tk.Entry(right, bg=SURFACE2, fg=FG, insertbackground=FG, relief="flat")
        self.text_entry.pack(fill="x", ipady=4, pady=(2, 4))
        txt_btns = tk.Frame(right, bg=SURFACE)
        txt_btns.pack(fill="x", pady=(0, 8))
        ttk.Button(txt_btns, text=tr("sign_place_text"), command=self._place_text).pack(side="left", padx=(0, 6))
        ttk.Button(txt_btns, text=tr("sign_today"), command=self._place_today).pack(side="left")

        tk.Label(right, text=tr("sign_item_size"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        self.size_scale = tk.Scale(
            right,
            from_=5,
            to=75,
            orient="horizontal",
            bg=SURFACE,
            fg=FG,
            troughcolor=SURFACE2,
            highlightthickness=0,
            command=self._resize_active,
        )
        self.size_scale.set(22)
        self.size_scale.pack(fill="x", pady=(0, 6))

        ttk.Button(right, text=tr("sign_delete_item"), style="Danger.TButton", command=self._delete_active).pack(fill="x", pady=(0, 10))

        # --- Optional Password-Secured Legal PDF Section ---
        sep = tk.Frame(right, bg=BORDER, height=1)
        sep.pack(fill="x", pady=(2, 8))

        ttk.Checkbutton(
            right,
            text=tr("sign_legal_toggle"),
            variable=self.legal_mode_var,
            command=self._toggle_legal_panel,
        ).pack(anchor="w")
        _make_wrapped_label(
            right,
            initial_wrap=300,
            text=tr("sign_legal_sub"),
            bg=SURFACE,
            fg=MUTED,
            font=("Segoe UI", 8),
        ).pack(fill="x", anchor="w", pady=(2, 6))

        self.legal_frame = tk.Frame(right, bg=SURFACE2, padx=10, pady=8, highlightthickness=1, highlightbackground=BORDER)

        tk.Label(self.legal_frame, text=tr("sign_role_lbl"), bg=SURFACE2, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        ttk.Combobox(
            self.legal_frame,
            textvariable=self.signer_role_var,
            values=[tr("role_provider"), tr("role_recipient"), tr("role_cosigner"), tr("role_witness")],
            state="readonly",
        ).pack(fill="x", pady=(2, 6))

        tk.Label(self.legal_frame, text=tr("sign_name_lbl"), bg=SURFACE2, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Entry(self.legal_frame, textvariable=self.signer_name_var, bg=SURFACE, fg=FG, insertbackground=FG, relief="flat").pack(
            fill="x", ipady=4, pady=(2, 6)
        )

        tk.Label(self.legal_frame, text=tr("sign_id_lbl"), bg=SURFACE2, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        id_row = tk.Frame(self.legal_frame, bg=SURFACE2)
        id_row.pack(fill="x", pady=(2, 4))
        ttk.Combobox(
            id_row,
            textvariable=self.id_type_var,
            values=[tr("id_dl"), tr("id_passport"), tr("id_national"), tr("id_other")],
            state="readonly",
            width=18,
        ).pack(side="left", padx=(0, 6))
        tk.Entry(id_row, textvariable=self.id_ref_var, bg=SURFACE, fg=FG, insertbackground=FG, relief="flat").pack(
            side="left", fill="x", expand=True, ipady=3
        )
        tk.Label(self.legal_frame, text=tr("sign_id_ref_hint"), bg=SURFACE2, fg=MUTED, font=("Segoe UI", 7)).pack(anchor="w")

        id_btn_row = tk.Frame(self.legal_frame, bg=SURFACE2)
        id_btn_row.pack(fill="x", pady=(4, 2))
        ttk.Button(id_btn_row, text=tr("sign_attach_id"), command=self._pick_id_doc).pack(side="left")
        self.id_file_lbl = _make_wrapped_label(self.legal_frame, initial_wrap=280, text=tr("sign_no_id"), bg=SURFACE2, fg="#fde68a", font=("Segoe UI", 8))
        self.id_file_lbl.pack(fill="x", anchor="w", pady=(2, 4))

        ttk.Checkbutton(
            self.legal_frame,
            text=tr("sign_watermark_id"),
            variable=self.watermark_id_var,
        ).pack(anchor="w", pady=(0, 6))

        tk.Label(self.legal_frame, text=tr("sign_rec_pw_lbl"), bg=SURFACE2, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        pw_row = tk.Frame(self.legal_frame, bg=SURFACE2)
        pw_row.pack(fill="x", pady=(2, 4))
        self.rec_pw_entry = tk.Entry(
            pw_row,
            textvariable=self.recipient_pw_var,
            show="•",
            bg=SURFACE,
            fg="#a7f3d0",
            insertbackground=FG,
            relief="flat",
            font=("Consolas", 9, "bold"),
        )
        self.rec_pw_entry.pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 4))
        ttk.Button(pw_row, text=tr("sign_issue_pw"), command=self._issue_random_pw).pack(side="left", padx=(0, 4))
        ttk.Button(pw_row, text=tr("btn_copy"), command=self._copy_rec_pw).pack(side="left")

        pw_opts = tk.Frame(self.legal_frame, bg=SURFACE2)
        pw_opts.pack(fill="x", pady=(0, 6))
        ttk.Checkbutton(pw_opts, text=tr("sign_show_pw"), variable=self.show_pw_var, command=self._toggle_pw_visibility).pack(side="left")
        ttk.Checkbutton(pw_opts, text=tr("sign_allow_print"), variable=self.allow_print_var).pack(side="right")

        _make_wrapped_label(self.legal_frame, initial_wrap=280, text=tr("sign_owner_pw_lbl"), bg=SURFACE2, fg=MUTED, font=("Segoe UI", 8)).pack(fill="x", anchor="w")
        self.owner_pw_entry = tk.Entry(
            self.legal_frame,
            textvariable=self.owner_pw_var,
            show="•",
            bg=SURFACE,
            fg=FG,
            insertbackground=FG,
            relief="flat",
            font=("Consolas", 9),
        )
        self.owner_pw_entry.pack(fill="x", ipady=4, pady=(2, 4))

        self.export_footer = tk.Frame(right, bg=SURFACE)
        self.export_footer.pack(fill="x", pady=(6, 0))
        ttk.Checkbutton(self.export_footer, text=tr("sign_strip_meta"), variable=self.strip_meta_var).pack(anchor="w", pady=(2, 6))
        self.save_btn = ttk.Button(self.export_footer, text=tr("sign_save_btn"), style="Accent.TButton", command=self._export)
        self.save_btn.pack(fill="x", pady=4)

        self.status_lbl = _make_wrapped_label(self.export_footer, initial_wrap=300, text="", bg=SURFACE, fg="#6ee7b7", font=("Segoe UI", 9))
        self.status_lbl.pack(fill="x", anchor="w", pady=(6, 0))

    def _toggle_legal_panel(self) -> None:
        if self.legal_mode_var.get():
            self.legal_frame.pack(fill="x", pady=(2, 8), before=self.export_footer)
            self.save_btn.config(text=tr("sign_save_legal_btn"))
            if not self.recipient_pw_var.get().strip():
                self._issue_random_pw()
        else:
            self.legal_frame.pack_forget()
            self.save_btn.config(text=tr("sign_save_btn"))
        self._side_canvas.configure(scrollregion=self._side_canvas.bbox("all"))

    def _issue_random_pw(self) -> None:
        self.recipient_pw_var.set(generate_document_password())
        self.show_pw_var.set(True)
        self._toggle_pw_visibility()

    def _copy_rec_pw(self) -> None:
        pw = self.recipient_pw_var.get().strip()
        if not pw:
            return
        self.clipboard_clear()
        self.clipboard_append(pw)
        self.update()
        self.status_lbl.config(text=tr("sign_copied_pw"))

    def _toggle_pw_visibility(self) -> None:
        ch = "" if self.show_pw_var.get() else "•"
        self.rec_pw_entry.config(show=ch)
        self.owner_pw_entry.config(show=ch)

    def _pick_id_doc(self) -> None:
        path = filedialog.askopenfilename(
            title=tr("sign_pick_id_title"),
            filetypes=[
                (tr("filetype_pdf_or_img"), "*.pdf *.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff"),
                (tr("filetype_pdf"), "*.pdf"),
                (tr("filetype_img"), "*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff"),
            ],
        )
        if not path:
            return
        self.id_doc_path = path
        self.id_file_lbl.config(text=tr("sign_id_attached", name=Path(path).name), fg="#6ee7b7")

    def _set_ink(self, color: str) -> None:
        self.ink_color = color

    def _sig_down(self, event: tk.Event) -> None:
        self._sig_last = (event.x, event.y)
        self._sig_has_ink = True

    def _sig_move(self, event: tk.Event) -> None:
        if self._sig_last is None:
            return
        x0, y0 = self._sig_last
        x1, y1 = event.x, event.y
        self.sig_canvas.create_line(x0, y0, x1, y1, fill=self.ink_color, width=3, capstyle="round", smooth=True)

        cw = max(1, self.sig_canvas.winfo_width())
        ch = max(1, self.sig_canvas.winfo_height())
        sx = 1560 / cw
        sy = 300 / ch
        self.sig_draw.line([x0 * sx, y0 * sy, x1 * sx, y1 * sy], fill=self.ink_color, width=7)
        self._sig_last = (x1, y1)

    def _sig_up(self, _event: tk.Event) -> None:
        self._sig_last = None

    def _clear_sig(self) -> None:
        self.sig_canvas.delete("all")
        self.sig_img = Image.new("RGBA", (1560, 300), (0, 0, 0, 0))
        self.sig_draw = ImageDraw.Draw(self.sig_img)
        self._sig_has_ink = False

    def _open_pdf(self) -> None:
        path = filedialog.askopenfilename(title=tr("sign_open_title"), filetypes=[(tr("filetype_pdf"), "*.pdf")])
        if not path:
            return
        try:
            ok, pw = _ask_pdf_password(self, path)
            if not ok:
                return
            self.num_pages = get_page_count(path, password=pw)
            self.pdf_path = path
            self.pdf_password = pw
            self.page_num = 1
            self.annotations = []
            self.active_idx = None

            self.incoming_report = None
            self.verify_banner.pack_forget()
            try:
                rep = verify_legal_pdf(path, password=pw)
                self.incoming_report = rep
                if rep.status == "VALID" and rep.stages:
                    last = rep.stages[-1]
                    self.verify_banner.config(
                        text=tr(
                            "sign_banner_valid",
                            stage=last.stage_number,
                            name=last.signer_name,
                            role=last.signer_role,
                            fp=last.key_fingerprint,
                            next_stage=len(rep.stages) + 1,
                        ),
                        bg="#064e3b",
                        fg="#a7f3d0",
                    )
                    self.verify_banner.pack(fill="x", pady=(0, 6), before=self._pdf_wrap)
                    self.signer_role_var.set(tr("role_recipient"))
                    if not self.legal_mode_var.get():
                        self.legal_mode_var.set(True)
                        self._toggle_legal_panel()
                elif rep.status == "TAMPERED":
                    self.verify_banner.config(
                        text=tr("sign_banner_tampered"),
                        bg="#7f1d1d",
                        fg="#fecaca",
                    )
                    self.verify_banner.pack(fill="x", pady=(0, 6), before=self._pdf_wrap)
            except Exception:
                pass

            self._render_current()
            self.status_lbl.config(
                text=tr("sign_opened_unlocked", name=Path(path).name) if pw else tr("sign_opened_plain", name=Path(path).name)
            )
        except Exception as exc:
            messagebox.showerror(tr("error_title"), str(exc))

    def _goto(self, num: int) -> None:
        if not self.pdf_path or not (1 <= num <= self.num_pages):
            return
        self.page_num = num
        self.active_idx = None
        self._render_current()

    def _place_drawn_sig(self) -> None:
        if not self.pdf_path:
            messagebox.showwarning(tr("no_pdf_title"), tr("open_pdf_first"))
            return
        if not self._sig_has_ink:
            messagebox.showwarning(tr("sign_empty_pad_title"), tr("sign_empty_pad_msg"))
            return
        bbox = self.sig_img.getbbox()
        if bbox is not None:
            pad = 18
            x0 = max(0, bbox[0] - pad)
            y0 = max(0, bbox[1] - pad)
            x1 = min(self.sig_img.width, bbox[2] + pad)
            y1 = min(self.sig_img.height, bbox[3] + pad)
            cropped = self.sig_img.crop((x0, y0, x1, y1))
        else:
            cropped = self.sig_img.copy()

        pw, ph = self._img_size
        page_aspect = (pw / max(1, ph)) if pw > 1 and ph > 1 else 0.77
        sig_aspect = cropped.height / max(1, cropped.width)
        width_norm = 0.22
        height_norm = max(0.03, min(0.20, width_norm * page_aspect * sig_aspect))

        # Place in the currently scrolled viewport area so the user sees it immediately
        vis_y = self._visible_center_y()
        ann = PageAnnotation(
            page_number=self.page_num,
            kind="signature",
            x=0.28,
            y=max(0.02, min(1.0 - height_norm - 0.02, vis_y - height_norm / 2)),
            width=width_norm,
            height=height_norm,
            image=cropped,
        )
        self.annotations.append(ann)
        self.active_idx = len(self.annotations) - 1
        self.size_scale.set(int(round(width_norm * 100)))
        self._render_current()

    def _place_typed_sig(self) -> None:
        if not self.pdf_path:
            messagebox.showwarning(tr("no_pdf_title"), tr("open_pdf_first"))
            return
        name = self.typed_entry.get().strip()
        if not name:
            return
        img = render_typed_signature(name, color=self.ink_color)
        vis_y = self._visible_center_y()
        ann = PageAnnotation(
            page_number=self.page_num,
            kind="signature",
            x=0.28,
            y=max(0.02, min(0.90, vis_y - 0.035)),
            width=0.24,
            height=0.068,
            image=img,
        )
        self.annotations.append(ann)
        self.active_idx = len(self.annotations) - 1
        self.size_scale.set(24)
        self._render_current()

    def _place_text(self, custom: str | None = None) -> None:
        if not self.pdf_path:
            messagebox.showwarning(tr("no_pdf_title"), tr("open_pdf_first"))
            return
        txt = (custom if custom is not None else self.text_entry.get()).strip()
        if not txt:
            return
        ann = PageAnnotation(
            page_number=self.page_num,
            kind="text",
            x=0.18,
            y=0.50,
            width=0.35,
            height=0.05,
            text=txt,
            font_size=14,
            color=self.ink_color,
        )
        self.annotations.append(ann)
        self.active_idx = len(self.annotations) - 1
        self.size_scale.set(14)
        if custom is None:
            self.text_entry.delete(0, tk.END)
        self._render_current()

    def _place_today(self) -> None:
        self._place_text(datetime.date.today().strftime("%Y-%m-%d"))

    def _render_current(self) -> None:
        if not self.pdf_path:
            return
        self.page_lbl.config(text=tr("page_of", cur=self.page_num, total=self.num_pages))
        self.canvas.update_idletasks()
        cw = max(540, self.canvas.winfo_width() - 12)
        cache_key = (self.pdf_path, self.page_num, self.pdf_password, cw)
        if self._cached_page_key != cache_key or self._cached_page_img is None:
            raw_img = render_page_image(self.pdf_path, self.page_num - 1, dpi=150, password=self.pdf_password)
            scale = cw / max(1, raw_img.width)
            target_h = max(1, int(round(raw_img.height * scale)))
            fitted = raw_img.resize((cw, target_h), Image.Resampling.LANCZOS)
            self._cached_page_key = cache_key
            self._cached_page_img = fitted
            self._page_photo = ImageTk.PhotoImage(fitted)
            self._img_size = fitted.size

        w, h = self._img_size
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self._page_photo)
        self.canvas.configure(scrollregion=(0, 0, w, h))
        self._overlay_photos = []

        for idx, ann in enumerate(self.annotations):
            if ann.page_number != self.page_num:
                continue
            x0, y0 = ann.x * w, ann.y * h
            bw, bh = max(18, int(ann.width * w)), max(14, int(ann.height * h))
            is_active = idx == self.active_idx
            outline = "#34d399" if is_active else "#64748b"

            if ann.kind == "signature" and ann.image is not None:
                preview = ann.image.resize((bw, bh), Image.Resampling.LANCZOS)
                ph = ImageTk.PhotoImage(preview)
                self._overlay_photos.append(ph)
                self.canvas.create_image(x0, y0, anchor="nw", image=ph)
                self.canvas.create_rectangle(x0, y0, x0 + bw, y0 + bh, outline=outline, width=2 if is_active else 1, dash=(3, 2))
                if is_active:
                    hs = 11
                    self.canvas.create_rectangle(
                        x0 + bw - hs, y0 + bh - hs, x0 + bw + 2, y0 + bh + 2,
                        fill="#10b981", outline="#052e16", width=1,
                    )
            else:
                tb_h = max(24, ann.font_size + 10)
                self.canvas.create_text(x0 + 3, y0 + 2, anchor="nw", text=ann.text, fill=ann.color, font=("Segoe UI", max(8, ann.font_size)))
                self.canvas.create_rectangle(x0, y0, x0 + bw, y0 + tb_h, outline=outline, width=2 if is_active else 1, dash=(3, 2))
                if is_active:
                    hs = 10
                    self.canvas.create_rectangle(
                        x0 + bw - hs, y0 + tb_h - hs, x0 + bw + 2, y0 + tb_h + 2,
                        fill="#10b981", outline="#052e16", width=1,
                    )

    def _visible_center_y(self) -> float:
        w, h = self._img_size
        if h <= 1:
            return 0.50
        vh = max(1, self.canvas.winfo_height())
        cy = self.canvas.canvasy(vh // 2)
        return max(0.05, min(0.92, cy / h))

    def _on_pdf_wheel(self, event: tk.Event) -> None:
        if not self.pdf_path:
            return
        delta = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(delta * 3, "units")

    def _on_pdf_resize(self, _event: tk.Event) -> None:
        if self.pdf_path:
            self._render_current()

    def _hit_resize_handle(self, a: PageAnnotation, cx: float, cy: float, w: int, h: int) -> bool:
        x0, y0 = a.x * w, a.y * h
        bw = max(18, int(a.width * w))
        bh = max(14, int(a.height * h)) if a.kind == "signature" else max(24, a.font_size + 10)
        return (x0 + bw - 14 <= cx <= x0 + bw + 8) and (y0 + bh - 14 <= cy <= y0 + bh + 8)

    def _canvas_hover(self, event: tk.Event) -> None:
        if not self.pdf_path:
            return
        w, h = self._img_size
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        if self.active_idx is not None and 0 <= self.active_idx < len(self.annotations):
            act = self.annotations[self.active_idx]
            if act.page_number == self.page_num and self._hit_resize_handle(act, cx, cy, w, h):
                self.canvas.configure(cursor="size_nw_se")
                return
        nx, ny = cx / max(1, w), cy / max(1, h)
        for a in reversed(self.annotations):
            if a.page_number != self.page_num:
                continue
            ah = a.height if a.kind == "signature" else max(0.04, (a.font_size + 12) / max(1, h))
            if a.x <= nx <= a.x + a.width and a.y <= ny <= a.y + ah:
                self.canvas.configure(cursor="fleur")
                return
        self.canvas.configure(cursor="")

    def _canvas_down(self, event: tk.Event) -> None:
        if not self.pdf_path:
            return
        w, h = self._img_size
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        nx, ny = cx / max(1, w), cy / max(1, h)

        # Check active item's bottom-right resize handle first
        if self.active_idx is not None and 0 <= self.active_idx < len(self.annotations):
            act = self.annotations[self.active_idx]
            if act.page_number == self.page_num and self._hit_resize_handle(act, cx, cy, w, h):
                self._drag_mode = "resize"
                self._resize_ratio = act.height / max(0.01, act.width)
                self._drag_offset = (nx, ny)
                return

        hit: int | None = None
        for idx in range(len(self.annotations) - 1, -1, -1):
            a = self.annotations[idx]
            if a.page_number != self.page_num:
                continue
            ah = a.height if a.kind == "signature" else max(0.04, (a.font_size + 12) / max(1, h))
            if a.x <= nx <= a.x + a.width and a.y <= ny <= a.y + ah:
                hit = idx
                break
        self.active_idx = hit
        if hit is not None:
            a = self.annotations[hit]
            self._drag_mode = "move"
            self._drag_offset = (nx - a.x, ny - a.y)
            self.size_scale.set(int(round(a.width * 100)) if a.kind == "signature" else a.font_size)
        else:
            self._drag_mode = None
            self._drag_offset = None
        self._render_current()

    def _canvas_drag(self, event: tk.Event) -> None:
        if self.active_idx is None or self._drag_offset is None:
            return
        w, h = self._img_size
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        nx_raw, ny_raw = cx / max(1, w), cy / max(1, h)
        a = self.annotations[self.active_idx]

        if self._drag_mode == "resize":
            new_w = max(0.05, min(0.85, nx_raw - a.x))
            if a.kind == "signature":
                a.width = new_w
                a.height = max(0.02, min(0.35, new_w * self._resize_ratio))
                self.size_scale.set(int(round(a.width * 100)))
            else:
                a.width = new_w
                a.font_size = max(8, min(42, int(round((ny_raw - a.y) * h - 10))))
                self.size_scale.set(a.font_size)
            self._render_current()
            return

        nx = max(0.0, min(1.0 - a.width, nx_raw - self._drag_offset[0]))
        ny = max(0.0, min(0.96, ny_raw - self._drag_offset[1]))
        a.x, a.y = nx, ny
        self._render_current()

    def _canvas_up(self, _event: tk.Event) -> None:
        self._drag_offset = None
        self._drag_mode = None

    def _resize_active(self, val_str: str) -> None:
        if self.active_idx is None or not (0 <= self.active_idx < len(self.annotations)):
            return
        val = int(float(val_str))
        a = self.annotations[self.active_idx]
        if a.kind == "signature":
            ratio = a.height / max(0.01, a.width)
            a.width = max(0.05, val / 100.0)
            a.height = max(0.02, min(0.35, a.width * ratio))
        else:
            a.font_size = max(8, min(42, val))
        self._render_current()

    def _delete_active(self) -> None:
        if self.active_idx is None:
            return
        self.annotations.pop(self.active_idx)
        self.active_idx = None
        self._render_current()

    def _export(self) -> None:
        if not self.pdf_path or not self.annotations:
            messagebox.showwarning(tr("sign_nothing_title"), tr("sign_nothing_msg"))
            return

        if not self.legal_mode_var.get():
            default_name = f"{Path(self.pdf_path).stem}-signed.pdf"
            out = filedialog.asksaveasfilename(
                title=tr("sign_save_title"),
                defaultextension=".pdf",
                initialfile=default_name,
                filetypes=[(tr("filetype_pdf"), "*.pdf")],
            )
            if not out:
                return
            try:
                apply_annotations(
                    self.pdf_path,
                    self.annotations,
                    out,
                    strip_metadata=self.strip_meta_var.get(),
                    password=self.pdf_password,
                )
                self.status_lbl.config(text=tr("sign_saved_plain", name=Path(out).name, count=len(self.annotations)))
            except Exception as exc:
                messagebox.showerror(tr("sign_save_failed"), str(exc))
            return

        signer_name = self.signer_name_var.get().strip()
        if not signer_name:
            messagebox.showwarning(tr("sign_need_name_title"), tr("sign_need_name_msg"))
            return
        if not self.id_doc_path:
            messagebox.showwarning(tr("sign_need_id_title"), tr("sign_need_id_msg"))
            return
        rec_pw = self.recipient_pw_var.get().strip()
        if not rec_pw:
            if messagebox.askyesno(tr("sign_issue_pw_title"), tr("sign_issue_pw_msg")):
                self._issue_random_pw()
                rec_pw = self.recipient_pw_var.get().strip()
            else:
                return

        suffix = "legal-countersigned" if (self.incoming_report and self.incoming_report.stages) else "legal-protected"
        default_name = f"{Path(self.pdf_path).stem}-{suffix}.pdf"
        out = filedialog.asksaveasfilename(
            title=tr("sign_save_legal_title"),
            defaultextension=".pdf",
            initialfile=default_name,
            filetypes=[(tr("filetype_pdf"), "*.pdf")],
        )
        if not out:
            return

        cfg = LegalSignConfig(
            signer_name=signer_name,
            signer_role=self.signer_role_var.get(),
            id_type=self.id_type_var.get(),
            id_document_path=self.id_doc_path,
            id_reference=self.id_ref_var.get().strip(),
            watermark_id=self.watermark_id_var.get(),
            recipient_password=rec_pw,
            owner_password=self.owner_pw_var.get().strip(),
            allow_printing=self.allow_print_var.get(),
        )
        try:
            res = apply_legal_signature(
                self.pdf_path,
                self.annotations,
                out,
                config=cfg,
                input_password=self.pdf_password,
                strip_metadata=self.strip_meta_var.get(),
            )
            self.status_lbl.config(text=tr("sign_saved_legal", stage=res.stage_number, name=Path(out).name))
            _show_legal_handoff_dialog(self, res)
        except Exception as exc:
            messagebox.showerror(tr("sign_legal_failed"), str(exc))


# ---------------------------------------------------------------------------
# Tab 4: Compress & Clean Metadata
# ---------------------------------------------------------------------------
class CompressCleanTab(ttk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent)
        self.pdf_path: str | None = None
        self.pdf_password: str | None = None
        self.preset_var = tk.StringVar(value="balanced")
        self.strip_meta_var = tk.BooleanVar(value=True)
        self._build_ui()

    def _build_ui(self) -> None:
        wrap = tk.Frame(self, bg=BG)
        wrap.pack(fill="both", expand=True, padx=12, pady=12)

        top = tk.Frame(wrap, bg=SURFACE, padx=14, pady=12)
        top.pack(fill="x", pady=(0, 10))
        ttk.Button(top, text=tr("clean_open_btn"), style="Accent.TButton", command=self._open_pdf).pack(side="left")
        self.file_lbl = tk.Label(top, text=tr("clean_none"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 10))
        self.file_lbl.pack(side="left", padx=14)

        meta_card = tk.Frame(wrap, bg=SURFACE, padx=14, pady=12)
        meta_card.pack(fill="x", pady=(0, 10))
        tk.Label(meta_card, text=tr("clean_audit_heading"), bg=SURFACE, fg=FG, font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 6))
        self.meta_text = tk.Text(meta_card, height=9, bg=SURFACE2, fg=FG, font=("Consolas", 9), relief="flat", padx=10, pady=8, state="disabled")
        self.meta_text.pack(fill="x", pady=(0, 8))
        ttk.Button(meta_card, text=tr("clean_strip_btn"), command=self._strip_only).pack(anchor="w")

        comp_card = tk.Frame(wrap, bg=SURFACE, padx=14, pady=12)
        comp_card.pack(fill="x")
        tk.Label(comp_card, text=tr("clean_comp_heading"), bg=SURFACE, fg=FG, font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 6))

        presets = tk.Frame(comp_card, bg=SURFACE)
        presets.pack(fill="x", pady=(0, 8))
        for val, text in [
            ("small", tr("clean_preset_small")),
            ("balanced", tr("clean_preset_balanced")),
            ("high", tr("clean_preset_high")),
        ]:
            ttk.Radiobutton(presets, text=text, value=val, variable=self.preset_var).pack(side="left", padx=(0, 18))

        ttk.Checkbutton(comp_card, text=tr("clean_also_strip"), variable=self.strip_meta_var).pack(anchor="w", pady=(0, 8))
        ttk.Button(comp_card, text=tr("clean_comp_btn"), style="Accent.TButton", command=self._compress).pack(anchor="w")

        self.result_lbl = tk.Label(comp_card, text="", bg=SURFACE, fg="#6ee7b7", font=("Segoe UI", 10, "bold"), justify="left")
        self.result_lbl.pack(anchor="w", pady=(10, 0))

    def _open_pdf(self) -> None:
        path = filedialog.askopenfilename(title=tr("btn_open_pdf"), filetypes=[(tr("filetype_pdf"), "*.pdf")])
        if not path:
            return
        try:
            ok, pw = _ask_pdf_password(self, path)
            if not ok:
                return
            info = read_metadata(path, password=pw)
            self.pdf_path = path
            self.pdf_password = pw
            self.file_lbl.config(
                text=tr("clean_file_info", name=Path(path).name, pages=info.page_count, size=format_bytes(info.file_size)),
                fg=FG,
            )
            empty = tr("clean_empty")
            lines = [
                f"{tr('clean_meta_title')}: {info.title or empty}",
                f"{tr('clean_meta_author')}: {info.author or empty}",
                f"{tr('clean_meta_creator')}: {info.creator or empty}",
                f"{tr('clean_meta_producer')}: {info.producer or empty}",
                f"{tr('clean_meta_subject')}: {info.subject or empty}",
                f"{tr('clean_meta_keywords')}: {info.keywords or empty}",
                f"{tr('clean_meta_created')}: {info.creation_date or empty}",
                f"{tr('clean_meta_modified')}: {info.modification_date or empty}",
            ]
            self.meta_text.config(state="normal")
            self.meta_text.delete("1.0", tk.END)
            self.meta_text.insert("1.0", "\n".join(lines))
            self.meta_text.config(state="disabled")
            self.result_lbl.config(text="")
        except Exception as exc:
            messagebox.showerror(tr("error_title"), str(exc))

    def _strip_only(self) -> None:
        if not self.pdf_path:
            messagebox.showwarning(tr("no_pdf_title"), tr("open_pdf_first"))
            return
        out = filedialog.asksaveasfilename(
            title=tr("clean_save_title"),
            defaultextension=".pdf",
            initialfile=f"{Path(self.pdf_path).stem}-clean.pdf",
            filetypes=[(tr("filetype_pdf"), "*.pdf")],
        )
        if not out:
            return
        try:
            old_sz, new_sz = strip_metadata_only(self.pdf_path, out, password=self.pdf_password)
            self.result_lbl.config(
                text=tr("clean_stripped_msg", old=format_bytes(old_sz), new=format_bytes(new_sz), name=Path(out).name)
            )
        except Exception as exc:
            messagebox.showerror(tr("clean_failed"), str(exc))

    def _compress(self) -> None:
        if not self.pdf_path:
            messagebox.showwarning(tr("no_pdf_title"), tr("open_pdf_first"))
            return
        out = filedialog.asksaveasfilename(
            title=tr("clean_save_comp_title"),
            defaultextension=".pdf",
            initialfile=f"{Path(self.pdf_path).stem}-compressed.pdf",
            filetypes=[(tr("filetype_pdf"), "*.pdf")],
        )
        if not out:
            return
        preset_map = {"small": (108, 62), "balanced": (144, 75), "high": (180, 85)}
        dpi, qual = preset_map[self.preset_var.get()]
        try:
            old_sz, new_sz = compress_pdf(
                self.pdf_path,
                out,
                dpi=dpi,
                jpeg_quality=qual,
                strip_metadata=self.strip_meta_var.get(),
                password=self.pdf_password,
            )
            pct = round((old_sz - new_sz) / max(1, old_sz) * 100)
            sign = f"-{pct}%" if pct >= 0 else f"+{abs(pct)}%"
            self.result_lbl.config(
                text=tr("clean_comp_saved", name=Path(out).name, old=format_bytes(old_sz), new=format_bytes(new_sz), pct=sign)
            )
        except Exception as exc:
            messagebox.showerror(tr("clean_comp_failed"), str(exc))


# ---------------------------------------------------------------------------
# Tab 5: Scan / Photos to PDF
# ---------------------------------------------------------------------------
class ScanToPdfTab(ttk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent)
        self.scans: list[ScanPageSpec] = []
        self.active_idx: int | None = None
        self.filter_var = tk.StringVar(value="document-bw")
        self.page_mode_var = tk.StringVar(value="a4")
        self._photo: ImageTk.PhotoImage | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=8, pady=8)

        left = tk.Frame(body, bg=SURFACE, padx=10, pady=10)
        left.pack(side="left", fill="both", expand=True)

        bar = tk.Frame(left, bg=SURFACE)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text=tr("scan_add_btn"), style="Accent.TButton", command=self._add_images).pack(side="left")
        ttk.Button(bar, text=tr("btn_prev"), command=lambda: self._select_delta(-1)).pack(side="left", padx=(10, 4))
        self.page_lbl = tk.Label(bar, text=tr("scan_no_images"), bg=SURFACE, fg=FG, font=("Segoe UI", 9, "bold"))
        self.page_lbl.pack(side="left", padx=6)
        ttk.Button(bar, text=tr("btn_next"), command=lambda: self._select_delta(1)).pack(side="left", padx=4)

        self.preview_lbl = tk.Label(left, text=tr("scan_preview_empty"), bg="#070b14", fg=MUTED)
        self.preview_lbl.pack(fill="both", expand=True)

        right = tk.Frame(body, bg=SURFACE, width=320, padx=14, pady=10)
        right.pack(side="right", fill="y", padx=(10, 0))
        right.pack_propagate(False)

        tk.Label(right, text=tr("scan_filter_heading"), bg=SURFACE, fg=FG, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 4))
        for val, label in [
            ("document-bw", tr("scan_filter_bw")),
            ("boost", tr("scan_filter_boost")),
            ("grayscale", tr("scan_filter_gray")),
            ("original", tr("scan_filter_orig")),
        ]:
            ttk.Radiobutton(right, text=label, value=val, variable=self.filter_var, command=self._apply_controls).pack(anchor="w", pady=1)

        act_row = tk.Frame(right, bg=SURFACE)
        act_row.pack(fill="x", pady=8)
        ttk.Button(act_row, text=tr("scan_rotate"), command=self._rotate).pack(side="left", padx=(0, 6))
        ttk.Button(act_row, text=tr("scan_delete"), style="Danger.TButton", command=self._delete).pack(side="left")

        tk.Label(right, text=tr("scan_trim_heading"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 2))
        self.trim_scales: dict[str, tk.Scale] = {}
        for edge, lbl_key in [("top", "edge_top"), ("bottom", "edge_bottom"), ("left", "edge_left"), ("right", "edge_right")]:
            row = tk.Frame(right, bg=SURFACE)
            row.pack(fill="x")
            tk.Label(row, text=tr(lbl_key), width=7, anchor="w", bg=SURFACE, fg=MUTED, font=("Segoe UI", 8)).pack(side="left")
            sc = tk.Scale(row, from_=0, to=35, orient="horizontal", bg=SURFACE, fg=FG, troughcolor=SURFACE2, highlightthickness=0, command=lambda _v: self._apply_controls())
            sc.pack(side="left", fill="x", expand=True)
            self.trim_scales[edge] = sc

        tk.Label(right, text=tr("scan_page_size"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(10, 2))
        for val, label in [("a4", tr("scan_a4")), ("letter", tr("scan_letter")), ("auto", tr("scan_auto"))]:
            ttk.Radiobutton(right, text=label, value=val, variable=self.page_mode_var).pack(anchor="w")

        ttk.Button(right, text=tr("scan_export_btn"), style="Accent.TButton", command=self._export).pack(fill="x", pady=(12, 4))
        self.status_lbl = _make_wrapped_label(right, initial_wrap=260, text="", bg=SURFACE, fg="#6ee7b7", font=("Segoe UI", 9))
        self.status_lbl.pack(fill="x", anchor="w", pady=(6, 0))

    def _add_images(self) -> None:
        paths = filedialog.askopenfilenames(
            title=tr("scan_select_title"),
            filetypes=[(tr("filetype_img"), "*.jpg *.jpeg *.png *.bmp *.webp *.tif *.tiff")],
        )
        if not paths:
            return
        for p in paths:
            self.scans.append(ScanPageSpec(path=p))
        if self.active_idx is None:
            self.active_idx = 0
        self._sync_controls_from_active()
        self._render_preview()

    def _select_delta(self, delta: int) -> None:
        if self.active_idx is None:
            return
        nxt = self.active_idx + delta
        if 0 <= nxt < len(self.scans):
            self.active_idx = nxt
            self._sync_controls_from_active()
            self._render_preview()

    def _sync_controls_from_active(self) -> None:
        if self.active_idx is None or not self.scans:
            return
        s = self.scans[self.active_idx]
        self.filter_var.set(s.filter_mode)
        self.trim_scales["top"].set(int(s.crop.top * 100))
        self.trim_scales["bottom"].set(int(s.crop.bottom * 100))
        self.trim_scales["left"].set(int(s.crop.left * 100))
        self.trim_scales["right"].set(int(s.crop.right * 100))

    def _apply_controls(self) -> None:
        if self.active_idx is None or not self.scans:
            return
        s = self.scans[self.active_idx]
        s.filter_mode = self.filter_var.get()
        s.crop = CropMargins(
            top=self.trim_scales["top"].get() / 100.0,
            bottom=self.trim_scales["bottom"].get() / 100.0,
            left=self.trim_scales["left"].get() / 100.0,
            right=self.trim_scales["right"].get() / 100.0,
        )
        self._render_preview()

    def _rotate(self) -> None:
        if self.active_idx is None:
            return
        self.scans[self.active_idx].rotation = (self.scans[self.active_idx].rotation + 90) % 360
        self._render_preview()

    def _delete(self) -> None:
        if self.active_idx is None:
            return
        self.scans.pop(self.active_idx)
        if not self.scans:
            self.active_idx = None
            self.page_lbl.config(text=tr("scan_no_images"))
            self.preview_lbl.config(image="", text=tr("scan_preview_empty"))
            return
        self.active_idx = min(self.active_idx, len(self.scans) - 1)
        self._sync_controls_from_active()
        self._render_preview()

    def _render_preview(self) -> None:
        if self.active_idx is None or not self.scans:
            return
        s = self.scans[self.active_idx]
        self.page_lbl.config(text=tr("scan_img_of", cur=self.active_idx + 1, total=len(self.scans), name=Path(s.path).name))
        img = process_scan_image(s.path, filter_mode=s.filter_mode, rotation=s.rotation, crop=s.crop, max_dim=900)
        fitted, _ = _fit_image(img, 620, 560)
        self._photo = ImageTk.PhotoImage(fitted)
        self.preview_lbl.config(image=self._photo, text="")

    def _export(self) -> None:
        if not self.scans:
            messagebox.showwarning(tr("scan_no_img_title"), tr("scan_no_img_msg"))
            return
        stamp = datetime.date.today().strftime("%Y-%m-%d")
        out = filedialog.asksaveasfilename(
            title=tr("scan_save_title"),
            defaultextension=".pdf",
            initialfile=f"clearpdf-scan-{stamp}.pdf",
            filetypes=[(tr("filetype_pdf"), "*.pdf")],
        )
        if not out:
            return
        try:
            build_pdf_from_scans(self.scans, out, page_mode=self.page_mode_var.get(), strip_metadata=True)
            self.status_lbl.config(text=tr("scan_exported", count=len(self.scans), name=Path(out).name))
        except Exception as exc:
            messagebox.showerror(tr("org_export_failed"), str(exc))


# ---------------------------------------------------------------------------
# Tab 6: Verify & Security (Legal Verification + Signer Identity + Password Lock)
# ---------------------------------------------------------------------------
class VerifySecurityTab(ttk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent)
        self.identity = load_or_create_signer_identity()
        self.lock_pdf_path: str | None = None
        self.lock_input_pw: str | None = None
        self.lock_rec_pw_var = tk.StringVar(value="")
        self.lock_owner_pw_var = tk.StringVar(value="")
        self.lock_allow_print_var = tk.BooleanVar(value=True)
        self._build_ui()

    def _build_ui(self) -> None:
        wrap = tk.Frame(self, bg=BG)
        wrap.pack(fill="both", expand=True, padx=12, pady=12)

        left = tk.Frame(wrap, bg=SURFACE, padx=14, pady=12)
        left.pack(side="left", fill="both", expand=True)

        top = tk.Frame(left, bg=SURFACE)
        top.pack(fill="x", pady=(0, 8))
        tk.Label(top, text=tr("ver_heading"), bg=SURFACE, fg=FG, font=("Segoe UI", 11, "bold")).pack(side="left")
        ttk.Button(top, text=tr("ver_open_btn"), style="Accent.TButton", command=self._verify_pdf).pack(side="right")

        self.verdict_lbl = _make_wrapped_label(
            left,
            initial_wrap=520,
            text=tr("ver_default_banner"),
            bg=SURFACE2,
            fg=MUTED,
            font=("Segoe UI", 10, "bold"),
            padx=12,
            pady=10,
        )
        self.verdict_lbl.pack(fill="x", pady=(0, 8))

        self.report_text = tk.Text(
            left,
            bg=SURFACE2,
            fg=FG,
            font=("Consolas", 9),
            relief="flat",
            padx=12,
            pady=10,
            state="disabled",
            wrap="word",
        )
        self.report_text.pack(fill="both", expand=True)

        right = tk.Frame(wrap, bg=BG, width=380)
        right.pack(side="right", fill="y", padx=(12, 0))
        right.pack_propagate(False)

        id_card = tk.Frame(right, bg=SURFACE, padx=14, pady=12)
        id_card.pack(fill="x", pady=(0, 10))
        _make_wrapped_label(id_card, initial_wrap=320, text=tr("ver_key_heading"), bg=SURFACE, fg=FG, font=("Segoe UI", 10, "bold")).pack(fill="x", anchor="w")
        _make_wrapped_label(
            id_card,
            initial_wrap=320,
            text=tr("ver_key_desc"),
            bg=SURFACE,
            fg=MUTED,
            font=("Segoe UI", 8),
        ).pack(fill="x", anchor="w", pady=(4, 8))

        self.fp_entry = tk.Entry(id_card, bg=SURFACE2, fg="#a7f3d0", font=("Consolas", 10, "bold"), relief="flat")
        self.fp_entry.insert(0, self.identity.fingerprint)
        self.fp_entry.config(state="readonly", readonlybackground=SURFACE2)
        self.fp_entry.pack(fill="x", ipady=6, pady=(0, 8))

        fp_btns = tk.Frame(id_card, bg=SURFACE)
        fp_btns.pack(fill="x")
        ttk.Button(fp_btns, text=tr("ver_copy_fp"), style="Accent.TButton", command=self._copy_fp).pack(side="left", padx=(0, 6))
        ttk.Button(fp_btns, text=tr("ver_rotate_key"), style="Danger.TButton", command=self._rotate_key).pack(side="left")

        lock_card = tk.Frame(right, bg=SURFACE, padx=14, pady=12)
        lock_card.pack(fill="x")
        _make_wrapped_label(lock_card, initial_wrap=320, text=tr("ver_lock_heading"), bg=SURFACE, fg=FG, font=("Segoe UI", 10, "bold")).pack(fill="x", anchor="w")
        _make_wrapped_label(
            lock_card,
            initial_wrap=320,
            text=tr("ver_lock_desc"),
            bg=SURFACE,
            fg=MUTED,
            font=("Segoe UI", 8),
        ).pack(fill="x", anchor="w", pady=(4, 8))

        ttk.Button(lock_card, text=tr("ver_choose_lock_btn"), command=self._pick_lock_pdf).pack(anchor="w")
        self.lock_file_lbl = _make_wrapped_label(lock_card, initial_wrap=320, text=tr("ver_no_lock_pdf"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 8))
        self.lock_file_lbl.pack(fill="x", anchor="w", pady=(4, 8))

        tk.Label(lock_card, text=tr("ver_rec_pw_lbl"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        lpw_row = tk.Frame(lock_card, bg=SURFACE)
        lpw_row.pack(fill="x", pady=(2, 6))
        tk.Entry(lpw_row, textvariable=self.lock_rec_pw_var, bg=SURFACE2, fg="#a7f3d0", insertbackground=FG, relief="flat", font=("Consolas", 9, "bold")).pack(
            side="left", fill="x", expand=True, ipady=4, padx=(0, 4)
        )
        ttk.Button(lpw_row, text=tr("sign_issue_pw"), command=lambda: self.lock_rec_pw_var.set(generate_document_password())).pack(side="left")

        tk.Label(lock_card, text=tr("ver_owner_pw_lbl"), bg=SURFACE, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w")
        tk.Entry(lock_card, textvariable=self.lock_owner_pw_var, bg=SURFACE2, fg=FG, insertbackground=FG, relief="flat", font=("Consolas", 9)).pack(
            fill="x", ipady=4, pady=(2, 6)
        )
        ttk.Checkbutton(lock_card, text=tr("ver_allow_print"), variable=self.lock_allow_print_var).pack(anchor="w", pady=(0, 8))
        ttk.Button(lock_card, text=tr("ver_encrypt_btn"), style="Accent.TButton", command=self._save_locked_pdf).pack(fill="x")
        self.lock_status_lbl = _make_wrapped_label(lock_card, initial_wrap=320, text="", bg=SURFACE, fg="#6ee7b7", font=("Segoe UI", 8))
        self.lock_status_lbl.pack(fill="x", anchor="w", pady=(6, 0))

    def _copy_fp(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.identity.fingerprint)
        self.update()
        messagebox.showinfo(tr("ver_copied_title"), tr("ver_copied_msg", fp=self.identity.fingerprint))

    def _rotate_key(self) -> None:
        if not messagebox.askyesno(tr("ver_rotate_title"), tr("ver_rotate_msg")):
            return
        self.identity = load_or_create_signer_identity(force_regenerate=True)
        self.fp_entry.config(state="normal")
        self.fp_entry.delete(0, tk.END)
        self.fp_entry.insert(0, self.identity.fingerprint)
        self.fp_entry.config(state="readonly")

    def _verify_pdf(self) -> None:
        path = filedialog.askopenfilename(title=tr("ver_open_title"), filetypes=[(tr("filetype_pdf"), "*.pdf")])
        if not path:
            return
        ok, pw = _ask_pdf_password(self, path)
        if not ok:
            return
        try:
            rep = verify_legal_pdf(path, password=pw)
        except Exception as exc:
            messagebox.showerror(tr("ver_err_title"), str(exc))
            return

        if rep.status == "VALID":
            self.verdict_lbl.config(text=f"✅ {rep.summary}", bg="#064e3b", fg="#a7f3d0")
        elif rep.status == "TAMPERED":
            self.verdict_lbl.config(text=f"❌ {rep.summary}", bg="#7f1d1d", fg="#fecaca")
        else:
            self.verdict_lbl.config(text=f"ℹ {rep.summary}", bg=SURFACE2, fg="#fde68a")

        lines = [
            f"{tr('ver_file_lbl')}: {Path(path).name}",
            f"{tr('ver_pages_lbl')}: {rep.total_pages}",
            f"{tr('ver_pw_lbl')}: {tr('ver_pw_yes') if rep.encrypted else tr('ver_pw_no')}",
            f"{tr('ver_perm_lbl')}: {tr('ver_perm_locked') if rep.permissions_restricted else tr('ver_perm_unlocked')}",
            f"{tr('ver_stages_lbl')}: {len(rep.stages)}",
            "",
        ]
        for st in rep.stages:
            badge = tr("ver_pass") if st.passed else tr("ver_fail")
            id_pages = ", ".join(str(i + 1) for i in st.id_page_indices) if st.id_page_indices else tr("ver_missing")
            lines.extend(
                [
                    tr("ver_stage_hdr", stage=st.stage_number, role=st.signer_role, badge=badge),
                    f"{tr('ver_signer_lbl')}: {st.signer_name}",
                    f"{tr('ver_id_lbl')}: {st.id_type}" + (f" ({st.id_reference})" if st.id_reference else "") + tr("ver_id_pages", pages=id_pages),
                    f"{tr('ver_time_lbl')}: {st.signed_at_utc}",
                    f"{tr('ver_fp_lbl')}: {st.key_fingerprint}",
                    f"{tr('ver_ecdsa_lbl')}: {tr('ver_valid') if st.signature_valid else tr('ver_invalid')}",
                    f"{tr('ver_id_intact_lbl')}: {tr('ver_intact') if st.id_page_intact else tr('ver_tampered')}",
                    f"{tr('ver_contract_lbl')}: {tr('ver_intact') if st.contract_pages_intact else tr('ver_tampered')}",
                    f"{tr('ver_chain_lbl')}: {tr('ver_valid') if st.chain_link_valid else tr('ver_broken')}",
                ]
            )
            for note in st.notes:
                lines.append(f"  • {note}")
            lines.append("")

        if not rep.stages:
            lines.append(tr("ver_tip_1"))
            lines.append(tr("ver_tip_2"))

        self.report_text.config(state="normal")
        self.report_text.delete("1.0", tk.END)
        self.report_text.insert("1.0", "\n".join(lines))
        self.report_text.config(state="disabled")

    def _pick_lock_pdf(self) -> None:
        path = filedialog.askopenfilename(title=tr("ver_pick_lock_title"), filetypes=[(tr("filetype_pdf"), "*.pdf")])
        if not path:
            return
        ok, pw = _ask_pdf_password(self, path)
        if not ok:
            return
        self.lock_pdf_path = path
        self.lock_input_pw = pw
        self.lock_file_lbl.config(text=tr("ver_selected_lock_pdf", name=Path(path).name), fg=FG)
        if not self.lock_rec_pw_var.get().strip():
            self.lock_rec_pw_var.set(generate_document_password())

    def _save_locked_pdf(self) -> None:
        if not self.lock_pdf_path:
            messagebox.showwarning(tr("no_pdf_title"), tr("ver_need_lock_pdf"))
            return
        rec_pw = self.lock_rec_pw_var.get().strip()
        if not rec_pw:
            messagebox.showwarning(tr("ver_need_lock_pw_title"), tr("ver_need_lock_pw_msg"))
            return
        out = filedialog.asksaveasfilename(
            title=tr("ver_save_lock_title"),
            defaultextension=".pdf",
            initialfile=f"{Path(self.lock_pdf_path).stem}-protected.pdf",
            filetypes=[(tr("filetype_pdf"), "*.pdf")],
        )
        if not out:
            return
        try:
            user_pw, _owner_pw = protect_pdf_with_password(
                self.lock_pdf_path,
                out,
                recipient_password=rec_pw,
                owner_password=self.lock_owner_pw_var.get().strip() or None,
                input_password=self.lock_input_pw,
                allow_printing=self.lock_allow_print_var.get(),
            )
            self.clipboard_clear()
            self.clipboard_append(user_pw)
            self.update()
            self.lock_status_lbl.config(text=tr("ver_saved_lock", name=Path(out).name))
        except Exception as exc:
            messagebox.showerror(tr("ver_enc_failed"), str(exc))


def launch_desktop_app() -> None:
    root = tk.Tk()
    ClearPdfDesktopApp(root)
    root.mainloop()
