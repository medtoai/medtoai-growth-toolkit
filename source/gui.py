"""Modern, dependency-free Tkinter GUI for Health Micro-Insights (WHO Clinical Toolkit)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import sys
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

# Allow direct execution via `python source/gui.py` as well as package import
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from source import __copyright__, __version__
from source.core.bmi import BMIResult, analyze_bmi
from source.core.pediatric_growth import PediatricGrowthResult, analyze_pediatric_growth
from source.core.sleep import SleepInsight, analyze_sleep
from source.core.water import WaterInsight, analyze_water_intake
from source.i18n import (
    DEFAULT_LANGUAGE,
    SUPPORTED_LANGUAGES,
    format_bmi_result,
    format_data_provenance_text,
    format_error,
    format_pediatric_result,
    format_sleep_result,
    format_water_result,
    parse_date_flexible,
    parse_float,
    parse_optional_float,
    tr,
)


class MicroInsightsApp(tk.Tk):
    """Offline desktop clinical calculator with WHO 0-19y Pediatric Growth & Adult tools."""

    BG = "#F4F7FB"
    CARD = "#FFFFFF"
    TEXT = "#172033"
    MUTED = "#667085"
    PRIMARY = "#2563EB"
    PRIMARY_DARK = "#1D4ED8"
    BORDER = "#D9E1EC"

    BADGE_PALETTE = {
        "success": ("#DCFCE7", "#166534"),
        "warning": ("#FEF3C7", "#92400E"),
        "danger": ("#FEE2E2", "#991B1B"),
        "info": ("#DBEAFE", "#1E40AF"),
        "neutral": ("#F1F5F9", "#475569"),
    }

    DOT_COLORS = {
        "success": "#16A34A",
        "warning": "#D97706",
        "danger": "#DC2626",
        "info": "#2563EB",
    }

    CONSENT_VERSION = "2026-01-noncommercial-v1"

    @classmethod
    def _consent_file_path(cls) -> Path:
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) / "HealthMicroInsights" if appdata else Path.home() / ".health_micro_insights"
        return base / "consent.json"

    @classmethod
    def has_accepted_consent(cls) -> bool:
        path = cls._consent_file_path()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data.get("accepted_version") == cls.CONSENT_VERSION
        except Exception:
            return False

    @classmethod
    def _save_consent(cls, lang: str) -> None:
        path = cls._consent_file_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "accepted_version": cls.CONSENT_VERSION,
                "language": lang,
                "accepted_at_utc": datetime.now(timezone.utc).isoformat(),
            }
            path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            # Do not block app startup if user config directory is read-only.
            pass

    def __init__(self) -> None:
        super().__init__()

        self.current_lang = DEFAULT_LANGUAGE
        self._last_pediatric: PediatricGrowthResult | None = None
        self._last_pediatric_ahbs: str = ""
        self._last_bmi: BMIResult | None = None
        self._last_sleep: SleepInsight | None = None
        self._last_water: WaterInsight | None = None

        self.geometry("1040x800")
        self.minsize(960, 700)
        self.configure(bg=self.BG)

        self._setup_style()
        self._build_shell()
        self._build_pediatric_tab()
        self._build_bmi_tab()
        self._build_sleep_tab()
        self._build_water_tab()
        self._update_ui_language()

    # ---------------- Appearance ----------------
    def _setup_style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("App.TFrame", background=self.BG)
        style.configure("Card.TFrame", background=self.CARD, relief="flat")
        style.configure(
            "Title.TLabel",
            background=self.BG,
            foreground=self.TEXT,
            font=("Segoe UI", 20, "bold"),
        )
        style.configure(
            "Subtitle.TLabel",
            background=self.BG,
            foreground=self.MUTED,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Section.TLabel",
            background=self.CARD,
            foreground=self.TEXT,
            font=("Segoe UI", 11, "bold"),
        )
        style.configure(
            "Body.TLabel",
            background=self.CARD,
            foreground=self.TEXT,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Card.TRadiobutton",
            background=self.CARD,
            foreground=self.TEXT,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Primary.TButton",
            font=("Segoe UI", 9, "bold"),
            padding=(16, 8),
            background=self.PRIMARY,
            foreground="white",
            borderwidth=0,
        )
        style.map(
            "Primary.TButton",
            background=[
                ("disabled", "#94A3B8"),
                ("active", self.PRIMARY_DARK),
                ("pressed", self.PRIMARY_DARK),
            ],
            foreground=[
                ("disabled", "#F8FAFC"),
                ("active", "white"),
                ("pressed", "white"),
            ],
        )
        style.configure(
            "Secondary.TButton",
            font=("Segoe UI", 9),
            padding=(14, 8),
            background="#E9EEF7",
            foreground=self.TEXT,
            borderwidth=0,
        )
        style.map(
            "Secondary.TButton",
            background=[("active", "#DDE5F2"), ("pressed", "#DDE5F2")],
        )
        style.configure(
            "Modern.TEntry",
            padding=6,
            fieldbackground="white",
            foreground=self.TEXT,
            bordercolor=self.BORDER,
            lightcolor=self.BORDER,
            darkcolor=self.BORDER,
        )
        style.configure(
            "Modern.TCombobox",
            padding=5,
            fieldbackground="white",
            foreground=self.TEXT,
        )
        style.configure(
            "Modern.TNotebook",
            background=self.BG,
            borderwidth=0,
            tabmargins=(0, 0, 0, 0),
        )
        style.configure(
            "Modern.TNotebook.Tab",
            padding=(18, 10),
            background="#E9EEF7",
            foreground=self.MUTED,
            font=("Segoe UI", 10, "bold"),
            borderwidth=0,
        )
        style.map(
            "Modern.TNotebook.Tab",
            background=[("selected", self.CARD)],
            foreground=[("selected", self.PRIMARY)],
        )

    def _card(self, parent: tk.Misc, **kwargs) -> tk.Frame:
        return tk.Frame(
            parent,
            bg=self.CARD,
            highlightbackground=self.BORDER,
            highlightthickness=1,
            bd=0,
            **kwargs,
        )

    def _build_shell(self) -> None:
        root = tk.Frame(self, bg=self.BG)
        root.pack(fill="both", expand=True, padx=22, pady=18)

        top = tk.Frame(root, bg=self.BG)
        top.pack(fill="x", pady=(0, 12))

        title_area = tk.Frame(top, bg=self.BG)
        title_area.pack(side="left", fill="x", expand=True)

        self.header = ttk.Label(title_area, style="Title.TLabel")
        self.header.pack(anchor="w")

        self.sub = ttk.Label(title_area, style="Subtitle.TLabel")
        self.sub.pack(anchor="w", pady=(3, 0))

        right_controls = tk.Frame(top, bg=self.BG)
        right_controls.pack(side="right", anchor="n")

        self.btn_sources_top = ttk.Button(
            right_controls,
            style="Secondary.TButton",
            command=self._show_provenance_dialog,
        )
        self.btn_sources_top.pack(side="left", padx=(0, 10))

        self.lang_var = tk.StringVar(value=self.current_lang)
        self.lang_combo = ttk.Combobox(
            right_controls,
            textvariable=self.lang_var,
            values=list(SUPPORTED_LANGUAGES),
            state="readonly",
            width=6,
            style="Modern.TCombobox",
        )
        self.lang_combo.pack(side="left")
        self.lang_combo.bind("<<ComboboxSelected>>", self._on_language_change)

        self.notebook = ttk.Notebook(root, style="Modern.TNotebook")
        self.notebook.pack(fill="both", expand=True)

        legal_bar = tk.Frame(
            root,
            bg="#FFFBEB",
            highlightbackground="#FDE68A",
            highlightthickness=1,
            bd=0,
        )
        legal_bar.pack(fill="x", pady=(8, 0))

        self.legal_label = tk.Label(
            legal_bar,
            bg="#FFFBEB",
            fg="#92400E",
            font=("Segoe UI", 8, "bold"),
            padx=10,
            pady=4,
            anchor="w",
        )
        self.legal_label.pack(side="left", fill="x", expand=True)

        footer = tk.Frame(root, bg=self.BG)
        footer.pack(fill="x", pady=(6, 0))

        self.footer = ttk.Label(footer, style="Subtitle.TLabel")
        self.footer.pack(side="left")

        self.version = ttk.Label(
            footer,
            text=f"{__copyright__}  •  v{__version__}",
            style="Subtitle.TLabel",
        )
        self.version.pack(side="right")

    def _make_tab(self) -> tk.Frame:
        return tk.Frame(self.notebook, bg=self.BG)

    def _build_action_row(self, parent: tk.Misc) -> tk.Frame:
        row = tk.Frame(parent, bg=self.BG)
        row.pack(fill="x", pady=(0, 10))
        return row

    def _make_badge(self, parent: tk.Misc) -> tk.Label:
        return tk.Label(
            parent,
            text="",
            font=("Segoe UI", 10, "bold"),
            padx=12,
            pady=5,
            bd=0,
        )

    def _set_badge(self, badge: tk.Label, text: str | None, severity: str = "neutral") -> None:
        if not text:
            badge.pack_forget()
            return
        bg, fg = self.BADGE_PALETTE.get(severity, self.BADGE_PALETTE["neutral"])
        badge.configure(text=text, bg=bg, fg=fg)
        if not badge.winfo_ismapped():
            badge.pack(side="left", padx=(12, 0))

    def _set_text(self, widget: tk.Text, text: str) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        widget.yview_moveto(0.0)
        widget.configure(state="disabled")

    def _make_result_text(self, parent: tk.Misc, height: int = 9) -> tk.Text:
        container = tk.Frame(parent, bg=self.CARD)
        container.pack(fill="both", expand=True, padx=0, pady=(0, 10))

        scrollbar = ttk.Scrollbar(container, orient="vertical")
        scrollbar.pack(side="right", fill="y", padx=(0, 6))

        text = tk.Text(
            container,
            height=height,
            wrap="word",
            bg=self.CARD,
            fg=self.TEXT,
            insertbackground=self.TEXT,
            selectbackground="#DCE8FF",
            selectforeground=self.TEXT,
            relief="flat",
            bd=0,
            highlightthickness=0,
            font=("Segoe UI", 10),
            padx=16,
            pady=8,
            yscrollcommand=scrollbar.set,
        )
        text.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=text.yview)
        text.configure(state="disabled")
        return text

    # ---------------- First-Launch Clickwrap Consent Dialog ----------------
    def ensure_license_accepted(self) -> bool:
        """Show mandatory TR/EN/FI clickwrap license & medical disclaimer on first launch."""
        if self.has_accepted_consent():
            return True

        accepted = False
        dlg_lang_var = tk.StringVar(value=self.current_lang)
        agree_var = tk.BooleanVar(value=False)

        win = tk.Toplevel(self)
        win.geometry("760x580")
        win.minsize(640, 500)
        win.configure(bg=self.BG)
        win.resizable(True, True)

        outer = tk.Frame(win, bg=self.BG)
        outer.pack(fill="both", expand=True, padx=18, pady=16)

        top_row = tk.Frame(outer, bg=self.BG)
        top_row.pack(fill="x", pady=(0, 10))

        title_lbl = ttk.Label(top_row, style="Title.TLabel")
        title_lbl.configure(font=("Segoe UI", 14, "bold"))
        title_lbl.pack(side="left", fill="x", expand=True)

        lang_combo = ttk.Combobox(
            top_row,
            textvariable=dlg_lang_var,
            values=list(SUPPORTED_LANGUAGES),
            state="readonly",
            width=6,
            style="Modern.TCombobox",
        )
        lang_combo.pack(side="right", padx=(10, 0))

        banner_frame = tk.Frame(
            outer,
            bg="#FFFBEB",
            highlightbackground="#F59E0B",
            highlightthickness=1,
            bd=0,
        )
        banner_frame.pack(fill="x", pady=(0, 10))

        banner_lbl = tk.Label(
            banner_frame,
            bg="#FFFBEB",
            fg="#92400E",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=8,
            anchor="w",
            justify="left",
            wraplength=700,
        )
        banner_lbl.pack(fill="x")

        card = self._card(outer)
        card.pack(fill="both", expand=True, pady=(0, 10))

        txt = self._make_result_text(card, height=16)

        chk = tk.Checkbutton(
            outer,
            variable=agree_var,
            bg=self.BG,
            activebackground=self.BG,
            fg=self.TEXT,
            font=("Segoe UI", 9, "bold"),
            anchor="w",
            justify="left",
            wraplength=700,
            cursor="hand2",
        )
        chk.pack(fill="x", pady=(0, 12))

        btn_row = tk.Frame(outer, bg=self.BG)
        btn_row.pack(fill="x")

        def _on_decline() -> None:
            nonlocal accepted
            accepted = False
            win.destroy()

        def _on_accept() -> None:
            nonlocal accepted
            if not agree_var.get():
                return
            lang = dlg_lang_var.get()
            self._save_consent(lang)
            self.current_lang = lang
            self.lang_var.set(lang)
            self._update_ui_language()
            accepted = True
            win.destroy()

        btn_decline = ttk.Button(
            btn_row,
            style="Secondary.TButton",
            command=_on_decline,
        )
        btn_decline.pack(side="left")

        btn_accept = ttk.Button(
            btn_row,
            style="Primary.TButton",
            command=_on_accept,
            state="disabled",
        )
        btn_accept.pack(side="right")

        def _sync_accept_state(*_args) -> None:
            btn_accept.configure(state="normal" if agree_var.get() else "disabled")

        agree_var.trace_add("write", _sync_accept_state)

        def _refresh_dialog_language(_event=None) -> None:
            lang = dlg_lang_var.get()
            win.title(tr(lang, "consent_title"))
            title_lbl.configure(text=tr(lang, "consent_title"))
            banner_lbl.configure(text=tr(lang, "consent_banner"))
            self._set_text(txt, tr(lang, "consent_body"))
            chk.configure(text=tr(lang, "consent_checkbox"))
            btn_accept.configure(text=tr(lang, "consent_accept"))
            btn_decline.configure(text=tr(lang, "consent_decline"))

        lang_combo.bind("<<ComboboxSelected>>", _refresh_dialog_language)
        _refresh_dialog_language()

        win.protocol("WM_DELETE_WINDOW", _on_decline)
        win.update_idletasks()
        x = max(0, (win.winfo_screenwidth() - win.winfo_width()) // 2)
        y = max(0, (win.winfo_screenheight() - win.winfo_height()) // 2)
        win.geometry(f"+{x}+{y}")
        win.lift()
        win.focus_force()
        win.grab_set()
        self.wait_window(win)
        return accepted

    # ---------------- Provenance Dialog ----------------
    def _show_provenance_dialog(self) -> None:
        lang = self.current_lang
        win = tk.Toplevel(self)
        win.title(tr(lang, "prov_title"))
        win.geometry("700x520")
        win.minsize(600, 420)
        win.configure(bg=self.BG)
        win.transient(self)

        card = self._card(win)
        card.pack(fill="both", expand=True, padx=18, pady=18)

        title = ttk.Label(card, text=tr(lang, "prov_title"), style="Section.TLabel")
        title.pack(anchor="w", padx=16, pady=(14, 6))

        txt = self._make_result_text(card, height=18)
        self._set_text(txt, format_data_provenance_text(lang))

        btn_row = tk.Frame(win, bg=self.BG)
        btn_row.pack(fill="x", padx=18, pady=(0, 14))
        ttk.Button(btn_row, text="OK", style="Primary.TButton", command=win.destroy).pack(
            side="right"
        )

    # ---------------- Language ----------------
    def _on_language_change(self, _event=None) -> None:
        self.current_lang = self.lang_var.get()
        self._update_ui_language()

    def _update_ui_language(self) -> None:
        lang = self.current_lang

        self.title(tr(lang, "win_title"))
        self.header.config(text=tr(lang, "header"))
        self.sub.config(text=tr(lang, "sub"))
        self.legal_label.config(text=tr(lang, "legal_banner"))
        self.footer.config(text=tr(lang, "footer"))
        self.btn_sources_top.config(text=tr(lang, "btn_sources"))

        self.notebook.tab(0, text=f"  {tr(lang, 'tab_pediatric')}  ")
        self.notebook.tab(1, text=f"  {tr(lang, 'tab_bmi')}  ")
        self.notebook.tab(2, text=f"  {tr(lang, 'tab_sleep')}  ")
        self.notebook.tab(3, text=f"  {tr(lang, 'tab_water')}  ")

        # Pediatric tab labels
        self.ped_basic_title.config(text=tr(lang, "ped_sec_basic"))
        self.ped_opt_title.config(text=tr(lang, "ped_sec_optional"))
        self.ped_lbl_sex.config(text=tr(lang, "ped_lbl_sex"))
        self.ped_rb_m.config(text=tr(lang, "ped_sex_m"))
        self.ped_rb_f.config(text=tr(lang, "ped_sex_f"))
        self.ped_lbl_age_mode.config(text=tr(lang, "ped_lbl_age_mode"))
        self.ped_rb_ym.config(text=tr(lang, "ped_mode_ym"))
        self.ped_rb_dob.config(text=tr(lang, "ped_mode_dob"))
        self.ped_lbl_years.config(text=tr(lang, "ped_lbl_years"))
        self.ped_lbl_months.config(text=tr(lang, "ped_lbl_months"))
        self.ped_lbl_dob.config(text=tr(lang, "ped_lbl_dob"))
        self.ped_lbl_height.config(text=tr(lang, "ped_lbl_height"))
        self.ped_lbl_weight.config(text=tr(lang, "ped_lbl_weight"))
        self.ped_lbl_pos.config(text=tr(lang, "ped_lbl_pos"))
        pos_idx = max(0, self.ped_pos_combo.current())
        self.ped_pos_combo.config(
            values=[
                tr(lang, "ped_pos_auto"),
                tr(lang, "ped_pos_lying"),
                tr(lang, "ped_pos_standing"),
            ]
        )
        self.ped_pos_combo.current(pos_idx)
        self.ped_lbl_hc.config(text=tr(lang, "ped_lbl_hc"))
        self.ped_lbl_ga.config(text=tr(lang, "ped_lbl_ga"))
        self.ped_lbl_mother.config(text=tr(lang, "ped_lbl_mother"))
        self.ped_lbl_father.config(text=tr(lang, "ped_lbl_father"))
        self.ped_lbl_prev_h.config(text=tr(lang, "ped_lbl_prev_h"))
        self.ped_lbl_prev_m.config(text=tr(lang, "ped_lbl_prev_m"))
        self.btn_ped_analyze.config(text=tr(lang, "btn_analyze"))
        self.btn_ped_clear.config(text=tr(lang, "btn_clear"))
        self.btn_ped_copy.config(text=tr(lang, "btn_copy_ahbs"))
        self.ped_results_title.config(text=tr(lang, "lbl_result"))
        self.ped_visual_title.config(text=tr(lang, "ped_sec_visual"))

        # Adult BMI / Sleep / Water labels
        self.bmi_inputs_title.config(text=tr(lang, "lbl_inputs"))
        self.bmi_results_title.config(text=tr(lang, "lbl_result"))
        self.lbl_bmi_height.config(text=tr(lang, "lbl_height"))
        self.lbl_bmi_weight.config(text=tr(lang, "lbl_weight"))
        self.btn_bmi_calc.config(text=tr(lang, "btn_calc"))
        self.btn_bmi_clear.config(text=tr(lang, "btn_clear"))

        self.sleep_inputs_title.config(text=tr(lang, "lbl_inputs"))
        self.sleep_results_title.config(text=tr(lang, "lbl_result"))
        self.lbl_sleep_hours.config(text=tr(lang, "lbl_sleep_hours"))
        self.btn_sleep_analyze.config(text=tr(lang, "btn_analyze"))
        self.btn_sleep_clear.config(text=tr(lang, "btn_clear"))

        self.water_inputs_title.config(text=tr(lang, "lbl_inputs"))
        self.water_results_title.config(text=tr(lang, "lbl_result"))
        self.lbl_water_weight.config(text=tr(lang, "lbl_weight"))
        self.btn_water_estimate.config(text=tr(lang, "btn_estimate"))
        self.btn_water_clear.config(text=tr(lang, "btn_clear"))

        # Re-render all active results immediately
        self._render_pediatric_result()
        self._render_bmi_result()
        self._render_sleep_result()
        self._render_water_result()

    # ---------------- Pediatric Growth (0-19y) ----------------
    def _build_pediatric_tab(self) -> None:
        tab = self._make_tab()
        self.notebook.add(tab, text="  Pediatric  ")

        content = tk.Frame(tab, bg=self.BG)
        content.pack(fill="both", expand=True, padx=14, pady=12)

        # Card 1: Required child measurements
        basic_card = self._card(content)
        basic_card.pack(fill="x", pady=(0, 8))

        self.ped_basic_title = ttk.Label(basic_card, style="Section.TLabel")
        self.ped_basic_title.pack(anchor="w", padx=16, pady=(10, 6))

        basic_grid = tk.Frame(basic_card, bg=self.CARD)
        basic_grid.pack(fill="x", padx=16, pady=(0, 10))
        for col in (1, 3, 5):
            basic_grid.grid_columnconfigure(col, weight=1)

        # Row 0: Sex + Age Mode + Age Inputs
        self.ped_lbl_sex = ttk.Label(basic_grid, style="Body.TLabel")
        self.ped_lbl_sex.grid(row=0, column=0, sticky="w", padx=(0, 6), pady=3)

        sex_box = tk.Frame(basic_grid, bg=self.CARD)
        sex_box.grid(row=0, column=1, sticky="w", padx=(0, 14), pady=3)
        self.ped_sex_var = tk.StringVar(value="M")
        self.ped_rb_m = ttk.Radiobutton(
            sex_box, variable=self.ped_sex_var, value="M", style="Card.TRadiobutton"
        )
        self.ped_rb_m.pack(side="left", padx=(0, 8))
        self.ped_rb_f = ttk.Radiobutton(
            sex_box, variable=self.ped_sex_var, value="F", style="Card.TRadiobutton"
        )
        self.ped_rb_f.pack(side="left")

        self.ped_lbl_age_mode = ttk.Label(basic_grid, style="Body.TLabel")
        self.ped_lbl_age_mode.grid(row=0, column=2, sticky="w", padx=(0, 6), pady=3)

        mode_box = tk.Frame(basic_grid, bg=self.CARD)
        mode_box.grid(row=0, column=3, sticky="w", padx=(0, 14), pady=3)
        self.ped_age_mode_var = tk.StringVar(value="ym")
        self.ped_rb_ym = ttk.Radiobutton(
            mode_box,
            variable=self.ped_age_mode_var,
            value="ym",
            style="Card.TRadiobutton",
            command=self._toggle_ped_age_mode,
        )
        self.ped_rb_ym.pack(side="left", padx=(0, 8))
        self.ped_rb_dob = ttk.Radiobutton(
            mode_box,
            variable=self.ped_age_mode_var,
            value="dob",
            style="Card.TRadiobutton",
            command=self._toggle_ped_age_mode,
        )
        self.ped_rb_dob.pack(side="left")

        # Dynamic age container in columns 4-5
        self.ped_age_container = tk.Frame(basic_grid, bg=self.CARD)
        self.ped_age_container.grid(row=0, column=4, columnspan=2, sticky="ew", pady=3)

        self.ped_ym_frame = tk.Frame(self.ped_age_container, bg=self.CARD)
        self.ped_lbl_years = ttk.Label(self.ped_ym_frame, style="Body.TLabel")
        self.ped_lbl_years.pack(side="left", padx=(0, 4))
        self.ped_years = ttk.Entry(self.ped_ym_frame, width=6, style="Modern.TEntry")
        self.ped_years.pack(side="left", padx=(0, 10))
        self.ped_years.bind("<Return>", lambda _e: self._on_pediatric_analyze())

        self.ped_lbl_months = ttk.Label(self.ped_ym_frame, style="Body.TLabel")
        self.ped_lbl_months.pack(side="left", padx=(0, 4))
        self.ped_months = ttk.Entry(self.ped_ym_frame, width=6, style="Modern.TEntry")
        self.ped_months.pack(side="left")
        self.ped_months.bind("<Return>", lambda _e: self._on_pediatric_analyze())

        self.ped_dob_frame = tk.Frame(self.ped_age_container, bg=self.CARD)
        self.ped_lbl_dob = ttk.Label(self.ped_dob_frame, style="Body.TLabel")
        self.ped_lbl_dob.pack(side="left", padx=(0, 6))
        self.ped_dob = ttk.Entry(self.ped_dob_frame, width=14, style="Modern.TEntry")
        self.ped_dob.pack(side="left")
        self.ped_dob.bind("<Return>", lambda _e: self._on_pediatric_analyze())

        self.ped_ym_frame.pack(side="left")

        # Row 1: Height, Weight, Position
        self.ped_lbl_height = ttk.Label(basic_grid, style="Body.TLabel")
        self.ped_lbl_height.grid(row=1, column=0, sticky="w", padx=(0, 6), pady=4)
        self.ped_height = ttk.Entry(basic_grid, width=12, style="Modern.TEntry")
        self.ped_height.grid(row=1, column=1, sticky="ew", padx=(0, 14), pady=4)
        self.ped_height.bind("<Return>", lambda _e: self._on_pediatric_analyze())

        self.ped_lbl_weight = ttk.Label(basic_grid, style="Body.TLabel")
        self.ped_lbl_weight.grid(row=1, column=2, sticky="w", padx=(0, 6), pady=4)
        self.ped_weight = ttk.Entry(basic_grid, width=12, style="Modern.TEntry")
        self.ped_weight.grid(row=1, column=3, sticky="ew", padx=(0, 14), pady=4)
        self.ped_weight.bind("<Return>", lambda _e: self._on_pediatric_analyze())

        self.ped_lbl_pos = ttk.Label(basic_grid, style="Body.TLabel")
        self.ped_lbl_pos.grid(row=1, column=4, sticky="w", padx=(0, 6), pady=4)
        self.ped_pos_combo = ttk.Combobox(
            basic_grid,
            values=["Auto", "Lying", "Standing"],
            state="readonly",
            width=16,
            style="Modern.TCombobox",
        )
        self.ped_pos_combo.current(0)
        self.ped_pos_combo.grid(row=1, column=5, sticky="ew", pady=4)

        # Card 2: Optional clinical inputs
        opt_card = self._card(content)
        opt_card.pack(fill="x", pady=(0, 8))

        self.ped_opt_title = ttk.Label(opt_card, style="Section.TLabel")
        self.ped_opt_title.pack(anchor="w", padx=16, pady=(10, 6))

        opt_grid = tk.Frame(opt_card, bg=self.CARD)
        opt_grid.pack(fill="x", padx=16, pady=(0, 10))
        for col in (1, 3, 5):
            opt_grid.grid_columnconfigure(col, weight=1)

        self.ped_lbl_mother = ttk.Label(opt_grid, style="Body.TLabel")
        self.ped_lbl_mother.grid(row=0, column=0, sticky="w", padx=(0, 6), pady=3)
        self.ped_mother = ttk.Entry(opt_grid, width=10, style="Modern.TEntry")
        self.ped_mother.grid(row=0, column=1, sticky="ew", padx=(0, 14), pady=3)
        self.ped_mother.bind("<Return>", lambda _e: self._on_pediatric_analyze())

        self.ped_lbl_father = ttk.Label(opt_grid, style="Body.TLabel")
        self.ped_lbl_father.grid(row=0, column=2, sticky="w", padx=(0, 6), pady=3)
        self.ped_father = ttk.Entry(opt_grid, width=10, style="Modern.TEntry")
        self.ped_father.grid(row=0, column=3, sticky="ew", padx=(0, 14), pady=3)
        self.ped_father.bind("<Return>", lambda _e: self._on_pediatric_analyze())

        self.ped_lbl_hc = ttk.Label(opt_grid, style="Body.TLabel")
        self.ped_lbl_hc.grid(row=0, column=4, sticky="w", padx=(0, 6), pady=3)
        self.ped_hc = ttk.Entry(opt_grid, width=10, style="Modern.TEntry")
        self.ped_hc.grid(row=0, column=5, sticky="ew", pady=3)
        self.ped_hc.bind("<Return>", lambda _e: self._on_pediatric_analyze())

        self.ped_lbl_prev_h = ttk.Label(opt_grid, style="Body.TLabel")
        self.ped_lbl_prev_h.grid(row=1, column=0, sticky="w", padx=(0, 6), pady=3)
        self.ped_prev_h = ttk.Entry(opt_grid, width=10, style="Modern.TEntry")
        self.ped_prev_h.grid(row=1, column=1, sticky="ew", padx=(0, 14), pady=3)
        self.ped_prev_h.bind("<Return>", lambda _e: self._on_pediatric_analyze())

        self.ped_lbl_prev_m = ttk.Label(opt_grid, style="Body.TLabel")
        self.ped_lbl_prev_m.grid(row=1, column=2, sticky="w", padx=(0, 6), pady=3)
        self.ped_prev_m = ttk.Entry(opt_grid, width=10, style="Modern.TEntry")
        self.ped_prev_m.grid(row=1, column=3, sticky="ew", padx=(0, 14), pady=3)
        self.ped_prev_m.bind("<Return>", lambda _e: self._on_pediatric_analyze())

        self.ped_lbl_ga = ttk.Label(opt_grid, style="Body.TLabel")
        self.ped_lbl_ga.grid(row=1, column=4, sticky="w", padx=(0, 6), pady=3)
        self.ped_ga = ttk.Entry(opt_grid, width=10, style="Modern.TEntry")
        self.ped_ga.grid(row=1, column=5, sticky="ew", pady=3)
        self.ped_ga.bind("<Return>", lambda _e: self._on_pediatric_analyze())

        # Action row
        actions = self._build_action_row(content)
        self.btn_ped_analyze = ttk.Button(
            actions, style="Primary.TButton", command=self._on_pediatric_analyze
        )
        self.btn_ped_analyze.pack(side="left")

        self.btn_ped_clear = ttk.Button(
            actions, style="Secondary.TButton", command=self._on_pediatric_clear
        )
        self.btn_ped_clear.pack(side="left", padx=8)

        self.btn_ped_copy = ttk.Button(
            actions, style="Secondary.TButton", command=self._on_pediatric_copy_ahbs
        )
        self.btn_ped_copy.pack(side="left", padx=(4, 0))
        self.btn_ped_copy.state(["disabled"])

        # Result card with badge + visual Z-score canvas + full report text
        result_card = self._card(content)
        result_card.pack(fill="both", expand=True)

        header_row = tk.Frame(result_card, bg=self.CARD)
        header_row.pack(fill="x", padx=16, pady=(10, 4))
        self.ped_results_title = ttk.Label(header_row, style="Section.TLabel")
        self.ped_results_title.pack(side="left")

        self.ped_badge = self._make_badge(header_row)

        self.ped_visual_title = ttk.Label(result_card, style="Body.TLabel")
        self.ped_visual_canvas = tk.Canvas(
            result_card,
            height=135,
            bg=self.CARD,
            highlightthickness=0,
            bd=0,
        )
        self.ped_visual_canvas.bind("<Configure>", lambda _e: self._redraw_pediatric_chart())
        self._last_chart_items: list[dict] = []

        self.ped_result = self._make_result_text(result_card, height=9)

    def _toggle_ped_age_mode(self) -> None:
        if self.ped_age_mode_var.get() == "dob":
            self.ped_ym_frame.pack_forget()
            self.ped_dob_frame.pack(side="left")
        else:
            self.ped_dob_frame.pack_forget()
            self.ped_ym_frame.pack(side="left")

    def _redraw_pediatric_chart(self) -> None:
        canvas = self.ped_visual_canvas
        canvas.delete("all")
        items = self._last_chart_items
        if not items:
            return

        w = max(canvas.winfo_width(), 640)
        row_h = 26
        top_pad = 18
        needed_h = top_pad + len(items) * row_h + 14
        canvas.configure(height=needed_h)

        left_label_x = 16
        bar_x0 = 180
        bar_x1 = w - 165
        if bar_x1 <= bar_x0 + 120:
            bar_x1 = bar_x0 + 180
        bar_w = bar_x1 - bar_x0

        def z_to_x(z: float) -> float:
            clamped = max(-3.5, min(3.5, z))
            return bar_x0 + ((clamped + 3.5) / 7.0) * bar_w

        # Axis ticks at -3, -2, -1, 0, +1, +2, +3
        for tick in (-3, -2, -1, 0, 1, 2, 3):
            tx = z_to_x(float(tick))
            lbl = f"{tick:+d}" if tick != 0 else "0 SD"
            canvas.create_text(
                tx, 8, text=lbl, fill=self.MUTED, font=("Segoe UI", 8), anchor="center"
            )
            dash = (2, 2) if tick != 0 else ()
            line_col = "#94A3B8" if tick == 0 else "#E2E8F0"
            canvas.create_line(tx, top_pad, tx, needed_h - 6, fill=line_col, dash=dash)

        for idx, item in enumerate(items):
            cy = top_pad + idx * row_h + row_h / 2
            y0, y1 = cy - 6, cy + 6

            # Background color zones: <-2 red-tint, -2..+2 green-tint, >+2 amber/red-tint
            canvas.create_rectangle(
                bar_x0, y0, z_to_x(-2.0), y1, fill="#FEE2E2", outline=""
            )
            canvas.create_rectangle(
                z_to_x(-2.0), y0, z_to_x(2.0), y1, fill="#DCFCE7", outline=""
            )
            canvas.create_rectangle(
                z_to_x(2.0), y0, bar_x1, y1, fill="#FEF3C7", outline=""
            )
            canvas.create_rectangle(
                bar_x0, y0, bar_x1, y1, fill="", outline="#CBD5E1", width=1
            )

            # Label on left
            canvas.create_text(
                left_label_x,
                cy,
                text=item["label"],
                fill=self.TEXT,
                font=("Segoe UI", 9, "bold"),
                anchor="w",
            )

            # Dot at Z-score
            zx = z_to_x(float(item["zscore"]))
            dot_col = self.DOT_COLORS.get(item["severity"], self.PRIMARY)
            canvas.create_oval(
                zx - 6, cy - 6, zx + 6, cy + 6, fill=dot_col, outline="white", width=2
            )

            # Numeric SDS + percentile on right
            right_txt = f"{item['zscore']:+.2f} SD ({item['percentile_str']})"
            canvas.create_text(
                bar_x1 + 10,
                cy,
                text=right_txt,
                fill=self.TEXT,
                font=("Segoe UI", 9),
                anchor="w",
            )

    def _render_pediatric_result(self) -> None:
        if self._last_pediatric is None:
            self._set_badge(self.ped_badge, None)
            self._last_chart_items = []
            self.ped_visual_title.pack_forget()
            self.ped_visual_canvas.pack_forget()
            self._set_text(self.ped_result, "")
            self._last_pediatric_ahbs = ""
            self.btn_ped_copy.state(["disabled"])
            return

        formatted = format_pediatric_result(self._last_pediatric, self.current_lang)
        self._set_badge(self.ped_badge, formatted["badge"], formatted["severity"])
        self._last_chart_items = formatted["chart_items"]
        self._last_pediatric_ahbs = formatted["ahbs_note"]
        self.btn_ped_copy.state(["!disabled"])

        if not self.ped_visual_title.winfo_ismapped():
            self.ped_visual_title.pack(
                anchor="w", padx=16, pady=(4, 0), before=self.ped_result.master
            )
            self.ped_visual_canvas.pack(
                fill="x", padx=0, pady=(2, 4), before=self.ped_result.master
            )
        self._redraw_pediatric_chart()
        self._set_text(self.ped_result, formatted["body"])

    def _on_pediatric_analyze(self) -> None:
        lang = self.current_lang
        try:
            sex = self.ped_sex_var.get()
            birth_date = None
            age_months = None
            if self.ped_age_mode_var.get() == "dob":
                birth_date = parse_date_flexible(self.ped_dob.get(), "field_birth_date", lang)
            else:
                yrs = parse_optional_float(self.ped_years.get(), "field_age_years", lang)
                mos = parse_optional_float(self.ped_months.get(), "field_age_months", lang)
                if yrs is None and mos is None:
                    age_months = None
                else:
                    age_months = (yrs or 0.0) * 12.0 + (mos or 0.0)

            height_cm = parse_float(self.ped_height.get(), "field_height", lang)
            weight_kg = parse_float(self.ped_weight.get(), "field_weight", lang)

            pos_map = {0: "auto", 1: "lying", 2: "standing"}
            measure_position = pos_map.get(self.ped_pos_combo.current(), "auto")

            head_circ = parse_optional_float(self.ped_hc.get(), "field_head_circ", lang)
            ga_weeks = parse_optional_float(self.ped_ga.get(), "field_ga_weeks", lang)
            mother_h = parse_optional_float(self.ped_mother.get(), "field_mother_height", lang)
            father_h = parse_optional_float(self.ped_father.get(), "field_father_height", lang)
            prev_h = parse_optional_float(self.ped_prev_h.get(), "field_prev_height", lang)
            prev_m = parse_optional_float(self.ped_prev_m.get(), "field_prev_months", lang)

            self._last_pediatric = analyze_pediatric_growth(
                sex=sex,
                height_cm=height_cm,
                weight_kg=weight_kg,
                age_months=age_months,
                birth_date=birth_date,
                measure_position=measure_position,
                head_circ_cm=head_circ,
                gestational_weeks=ga_weeks,
                mother_height_cm=mother_h,
                father_height_cm=father_h,
                prev_height_cm=prev_h,
                prev_months_ago=prev_m,
            )
            self._render_pediatric_result()
        except Exception as exc:
            messagebox.showerror(tr(lang, "err_title"), format_error(exc, lang))

    def _on_pediatric_copy_ahbs(self) -> None:
        if not self._last_pediatric_ahbs:
            return
        self.clipboard_clear()
        self.clipboard_append(self._last_pediatric_ahbs)
        self.update_idletasks()
        self.btn_ped_copy.config(text=tr(self.current_lang, "btn_copied"))
        self.after(
            1800,
            lambda: self.btn_ped_copy.config(text=tr(self.current_lang, "btn_copy_ahbs")),
        )

    def _on_pediatric_clear(self) -> None:
        for entry in (
            self.ped_years,
            self.ped_months,
            self.ped_dob,
            self.ped_height,
            self.ped_weight,
            self.ped_hc,
            self.ped_ga,
            self.ped_mother,
            self.ped_father,
            self.ped_prev_h,
            self.ped_prev_m,
        ):
            entry.delete(0, "end")
        self.ped_pos_combo.current(0)
        self._last_pediatric = None
        self._render_pediatric_result()

    # ---------------- Adult BMI ----------------
    def _build_bmi_tab(self) -> None:
        tab = self._make_tab()
        self.notebook.add(tab, text="  BMI  ")

        content = tk.Frame(tab, bg=self.BG)
        content.pack(fill="both", expand=True, padx=16, pady=16)

        self.bmi_input_card = self._card(content)
        self.bmi_input_card.pack(fill="x", pady=(0, 12))

        self.bmi_inputs_title = ttk.Label(self.bmi_input_card, style="Section.TLabel")
        self.bmi_inputs_title.pack(anchor="w", padx=18, pady=(14, 10))

        form = tk.Frame(self.bmi_input_card, bg=self.CARD)
        form.pack(fill="x", padx=18, pady=(0, 14))
        form.grid_columnconfigure(1, weight=1)
        form.grid_columnconfigure(3, weight=1)

        self.lbl_bmi_height = ttk.Label(form, style="Body.TLabel")
        self.lbl_bmi_height.grid(row=0, column=0, sticky="w", padx=(0, 10))

        self.bmi_height = ttk.Entry(form, width=18, style="Modern.TEntry")
        self.bmi_height.grid(row=0, column=1, sticky="ew", padx=(0, 24))
        self.bmi_height.bind("<Return>", lambda _e: self._on_bmi_calculate())

        self.lbl_bmi_weight = ttk.Label(form, style="Body.TLabel")
        self.lbl_bmi_weight.grid(row=0, column=2, sticky="w", padx=(0, 10))

        self.bmi_weight = ttk.Entry(form, width=18, style="Modern.TEntry")
        self.bmi_weight.grid(row=0, column=3, sticky="ew")
        self.bmi_weight.bind("<Return>", lambda _e: self._on_bmi_calculate())

        actions = self._build_action_row(content)

        self.btn_bmi_calc = ttk.Button(
            actions, style="Primary.TButton", command=self._on_bmi_calculate
        )
        self.btn_bmi_calc.pack(side="left")

        self.btn_bmi_clear = ttk.Button(
            actions, style="Secondary.TButton", command=self._on_bmi_clear
        )
        self.btn_bmi_clear.pack(side="left", padx=10)

        result_card = self._card(content)
        result_card.pack(fill="both", expand=True)

        bmi_header = tk.Frame(result_card, bg=self.CARD)
        bmi_header.pack(fill="x", padx=18, pady=(14, 4))
        self.bmi_results_title = ttk.Label(bmi_header, style="Section.TLabel")
        self.bmi_results_title.pack(side="left")

        self.bmi_badge = self._make_badge(bmi_header)
        self.bmi_result = self._make_result_text(result_card, height=9)

    def _render_bmi_result(self) -> None:
        if self._last_bmi is None:
            self._set_badge(self.bmi_badge, None)
            self._set_text(self.bmi_result, "")
            return
        formatted = format_bmi_result(self._last_bmi, self.current_lang)
        self._set_badge(self.bmi_badge, formatted["badge"], formatted["severity"])
        self._set_text(self.bmi_result, formatted["body"])

    def _on_bmi_calculate(self) -> None:
        try:
            height_cm = parse_float(self.bmi_height.get(), "field_height", self.current_lang)
            weight_kg = parse_float(self.bmi_weight.get(), "field_weight", self.current_lang)
            self._last_bmi = analyze_bmi(weight_kg=weight_kg, height_cm=height_cm)
            self._render_bmi_result()
        except Exception as exc:
            messagebox.showerror(
                tr(self.current_lang, "err_title"),
                format_error(exc, self.current_lang),
            )

    def _on_bmi_clear(self) -> None:
        self.bmi_height.delete(0, "end")
        self.bmi_weight.delete(0, "end")
        self._last_bmi = None
        self._render_bmi_result()

    # ---------------- Sleep ----------------
    def _build_sleep_tab(self) -> None:
        tab = self._make_tab()
        self.notebook.add(tab, text="  Sleep  ")

        content = tk.Frame(tab, bg=self.BG)
        content.pack(fill="both", expand=True, padx=16, pady=16)

        self.sleep_input_card = self._card(content)
        self.sleep_input_card.pack(fill="x", pady=(0, 12))

        self.sleep_inputs_title = ttk.Label(self.sleep_input_card, style="Section.TLabel")
        self.sleep_inputs_title.pack(anchor="w", padx=18, pady=(14, 10))

        form = tk.Frame(self.sleep_input_card, bg=self.CARD)
        form.pack(fill="x", padx=18, pady=(0, 14))

        self.lbl_sleep_hours = ttk.Label(form, style="Body.TLabel")
        self.lbl_sleep_hours.pack(side="left", padx=(0, 12))

        self.sleep_hours = ttk.Entry(form, width=20, style="Modern.TEntry")
        self.sleep_hours.pack(side="left")
        self.sleep_hours.bind("<Return>", lambda _e: self._on_sleep_analyze())

        actions = self._build_action_row(content)

        self.btn_sleep_analyze = ttk.Button(
            actions, style="Primary.TButton", command=self._on_sleep_analyze
        )
        self.btn_sleep_analyze.pack(side="left")

        self.btn_sleep_clear = ttk.Button(
            actions, style="Secondary.TButton", command=self._on_sleep_clear
        )
        self.btn_sleep_clear.pack(side="left", padx=10)

        result_card = self._card(content)
        result_card.pack(fill="both", expand=True)

        sleep_header = tk.Frame(result_card, bg=self.CARD)
        sleep_header.pack(fill="x", padx=18, pady=(14, 4))
        self.sleep_results_title = ttk.Label(sleep_header, style="Section.TLabel")
        self.sleep_results_title.pack(side="left")

        self.sleep_badge = self._make_badge(sleep_header)
        self.sleep_result = self._make_result_text(result_card, height=9)

    def _render_sleep_result(self) -> None:
        if self._last_sleep is None:
            self._set_badge(self.sleep_badge, None)
            self._set_text(self.sleep_result, "")
            return
        formatted = format_sleep_result(self._last_sleep, self.current_lang)
        self._set_badge(self.sleep_badge, formatted["badge"], formatted["severity"])
        self._set_text(self.sleep_result, formatted["body"])

    def _on_sleep_analyze(self) -> None:
        try:
            hours = parse_float(self.sleep_hours.get(), "field_sleep", self.current_lang)
            self._last_sleep = analyze_sleep(hours)
            self._render_sleep_result()
        except Exception as exc:
            messagebox.showerror(
                tr(self.current_lang, "err_title"),
                format_error(exc, self.current_lang),
            )

    def _on_sleep_clear(self) -> None:
        self.sleep_hours.delete(0, "end")
        self._last_sleep = None
        self._render_sleep_result()

    # ---------------- Water ----------------
    def _build_water_tab(self) -> None:
        tab = self._make_tab()
        self.notebook.add(tab, text="  Water  ")

        content = tk.Frame(tab, bg=self.BG)
        content.pack(fill="both", expand=True, padx=16, pady=16)

        self.water_input_card = self._card(content)
        self.water_input_card.pack(fill="x", pady=(0, 12))

        self.water_inputs_title = ttk.Label(self.water_input_card, style="Section.TLabel")
        self.water_inputs_title.pack(anchor="w", padx=18, pady=(14, 10))

        form = tk.Frame(self.water_input_card, bg=self.CARD)
        form.pack(fill="x", padx=18, pady=(0, 14))

        self.lbl_water_weight = ttk.Label(form, style="Body.TLabel")
        self.lbl_water_weight.pack(side="left", padx=(0, 12))

        self.water_weight = ttk.Entry(form, width=20, style="Modern.TEntry")
        self.water_weight.pack(side="left")
        self.water_weight.bind("<Return>", lambda _e: self._on_water_estimate())

        actions = self._build_action_row(content)

        self.btn_water_estimate = ttk.Button(
            actions, style="Primary.TButton", command=self._on_water_estimate
        )
        self.btn_water_estimate.pack(side="left")

        self.btn_water_clear = ttk.Button(
            actions, style="Secondary.TButton", command=self._on_water_clear
        )
        self.btn_water_clear.pack(side="left", padx=10)

        result_card = self._card(content)
        result_card.pack(fill="both", expand=True)

        water_header = tk.Frame(result_card, bg=self.CARD)
        water_header.pack(fill="x", padx=18, pady=(14, 4))
        self.water_results_title = ttk.Label(water_header, style="Section.TLabel")
        self.water_results_title.pack(side="left")

        self.water_badge = self._make_badge(water_header)
        self.water_result = self._make_result_text(result_card, height=9)

    def _render_water_result(self) -> None:
        if self._last_water is None:
            self._set_badge(self.water_badge, None)
            self._set_text(self.water_result, "")
            return
        formatted = format_water_result(self._last_water, self.current_lang)
        self._set_badge(self.water_badge, formatted["badge"], formatted["severity"])
        self._set_text(self.water_result, formatted["body"])

    def _on_water_estimate(self) -> None:
        try:
            weight_kg = parse_float(self.water_weight.get(), "field_weight", self.current_lang)
            self._last_water = analyze_water_intake(weight_kg)
            self._render_water_result()
        except Exception as exc:
            messagebox.showerror(
                tr(self.current_lang, "err_title"),
                format_error(exc, self.current_lang),
            )

    def _on_water_clear(self) -> None:
        self.water_weight.delete(0, "end")
        self._last_water = None
        self._render_water_result()


def run_gui() -> None:
    app = MicroInsightsApp()
    if not app.has_accepted_consent():
        app.withdraw()
        if not app.ensure_license_accepted():
            app.destroy()
            return
        app.deiconify()
    app.mainloop()


if __name__ == "__main__":
    run_gui()
