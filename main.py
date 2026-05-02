"""
X-Mol 文献初筛 - Main GUI
主界面

tkinter GUI with Playwright browser automation for X-Mol.
"""

import os
import sys
import shutil
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import t, load_settings, save_settings, AUTH_DIR
from translator import translate_keywords, save_cache
from writer import write_articles_to_markdown

LANG_TO_DISPLAY = {"zh": "中文", "en": "English"}
DISPLAY_TO_LANG = {"中文": "zh", "English": "en"}

MAX_KW_GROUPS = 10


class AdvanceLiteratureApp:
    """Main GUI for X-Mol literature search."""

    def __init__(self):
        self.settings = load_settings()
        self._lang_code = self.settings.get("language", "zh")
        self.articles = []
        self.search_thread = None
        self.stop_requested = False
        self.searching = False
        self._xmol_logged_in = False
        self._start_time = None
        self._elapsed_timer_id = None

        self._kw_vars = []
        self._kw_rows = []

        self.root = tk.Tk()
        self.root.title(t("window_title", self._lang_code))
        self.root.geometry("1080x820")
        self.root.minsize(950, 700)

        self._setup_style()
        self._build_ui()
        self._load_settings()
        self._hide_terminal()
        self._update_language()
        self._check_saved_auth()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    @property
    def lang(self):
        return self._lang_code

    # ---- Style ----

    def _setup_style(self):
        style = ttk.Style(self.root)
        available = style.theme_names()
        if "clam" in available:
            style.theme_use("clam")
        elif "vista" in available:
            style.theme_use("vista")
        style.configure("Title.TLabel", font=("Microsoft YaHei", 14, "bold"))
        style.configure("Section.TLabel", font=("Microsoft YaHei", 10, "bold"))
        style.configure("Status.TLabel", font=("Microsoft YaHei", 9))
        style.configure("LoginOK.TLabel", foreground="green",
                        font=("Microsoft YaHei", 9))
        style.configure("LoginFail.TLabel", foreground="red",
                        font=("Microsoft YaHei", 9))

    # ---- UI Construction ----

    def _build_ui(self):
        root = self.root
        pad = {"padx": 8, "pady": 4}

        # ==== Title bar ====
        title_frame = ttk.Frame(root)
        title_frame.pack(fill="x", padx=10, pady=(8, 0))
        self.title_label = ttk.Label(title_frame, text="", style="Title.TLabel")
        self.title_label.pack(side="left")

        lang_frame = ttk.Frame(title_frame)
        lang_frame.pack(side="right")
        self.lang_label = ttk.Label(lang_frame, text="")
        self.lang_label.pack(side="left", **pad)
        self.lang_display = tk.StringVar()
        self.lang_combo = ttk.Combobox(
            lang_frame, textvariable=self.lang_display,
            state="readonly", values=["中文", "English"], width=14)
        self.lang_combo.pack(side="left")
        self.lang_combo.bind("<<ComboboxSelected>>",
                             lambda e: self._set_lang(self.lang_display.get()))

        # ==== Login Panel ====
        login_frame = ttk.LabelFrame(root, padding=8)
        login_frame.pack(fill="x", padx=10, pady=4)

        btn_row = ttk.Frame(login_frame)
        btn_row.pack(fill="x")
        self.login_btn = ttk.Button(btn_row, text="", command=self._do_login)
        self.login_btn.pack(side="left", padx=(0, 8))
        self.logout_btn = ttk.Button(btn_row, text="", command=self._do_logout)
        self.logout_btn.pack(side="left", padx=(0, 16))
        self.login_status_lbl = ttk.Label(btn_row, text="",
                                          style="LoginFail.TLabel")
        self.login_status_lbl.pack(side="left")

        # ==== Search Parameters ====
        param_frame = ttk.LabelFrame(root, padding=8)
        param_frame.pack(fill="x", padx=10, pady=4)

        # Search scope
        scope_row = ttk.Frame(param_frame)
        scope_row.pack(fill="x", pady=(0, 4))
        self.scope_label = ttk.Label(scope_row, text="", style="Section.TLabel")
        self.scope_label.pack(side="left", padx=(0, 8))
        self.scope_var = tk.StringVar(value="title_abstract")
        self.scope_rb1 = ttk.Radiobutton(
            scope_row, variable=self.scope_var, value="title_abstract")
        self.scope_rb1.pack(side="left", padx=(0, 16))
        self.scope_rb2 = ttk.Radiobutton(
            scope_row, variable=self.scope_var, value="title_only")
        self.scope_rb2.pack(side="left")

        # Keywords
        self.kw_label = ttk.Label(param_frame, text="", style="Section.TLabel")
        self.kw_label.pack(anchor="w")

        self.kw_container = ttk.Frame(param_frame)
        self.kw_container.pack(fill="x")

        add_btn_row = ttk.Frame(param_frame)
        add_btn_row.pack(fill="x", pady=(2, 6))
        self.kw_add_btn = ttk.Button(add_btn_row, text="",
                                     command=self._add_kw_row)
        self.kw_add_btn.pack(side="left")

        # Authors
        auth_row = ttk.Frame(param_frame)
        auth_row.pack(fill="x", pady=2)
        self.author_label = ttk.Label(auth_row, text="", width=12, anchor="e")
        self.author_label.pack(side="left", padx=(0, 4))
        self.author_var = tk.StringVar()
        self.author_entry = ttk.Entry(auth_row, textvariable=self.author_var,
                                      width=60)
        self.author_entry.pack(side="left", fill="x", expand=True)

        # Affiliation
        aff_row = ttk.Frame(param_frame)
        aff_row.pack(fill="x", pady=2)
        self.affiliation_label = ttk.Label(aff_row, text="", width=12,
                                           anchor="e")
        self.affiliation_label.pack(side="left", padx=(0, 4))
        self.affiliation_var = tk.StringVar()
        self.affiliation_entry = ttk.Entry(aff_row,
                                           textvariable=self.affiliation_var,
                                           width=60)
        self.affiliation_entry.pack(side="left", fill="x", expand=True)

        # Journal
        journal_row = ttk.Frame(param_frame)
        journal_row.pack(fill="x", pady=2)
        self.journal_label = ttk.Label(journal_row, text="", width=12,
                                       anchor="e")
        self.journal_label.pack(side="left", padx=(0, 4))
        self.journal_var = tk.StringVar()
        self.journal_entry = ttk.Entry(journal_row,
                                       textvariable=self.journal_var, width=60)
        self.journal_entry.pack(side="left", fill="x", expand=True)

        # IF Range
        if_row = ttk.Frame(param_frame)
        if_row.pack(fill="x", pady=2)
        self.if_label = ttk.Label(if_row, text="", width=12, anchor="e")
        self.if_label.pack(side="left", padx=(0, 4))
        self.if_from_var = tk.DoubleVar(value=0.0)
        self.if_from_spin = ttk.Spinbox(
            if_row, from_=0, to=100, increment=0.5,
            textvariable=self.if_from_var, width=7)
        self.if_from_spin.pack(side="left")
        self.if_to_label = ttk.Label(if_row, text=" - ")
        self.if_to_label.pack(side="left")
        self.if_to_var = tk.DoubleVar(value=0.0)
        self.if_to_spin = ttk.Spinbox(
            if_row, from_=0, to=100, increment=0.5,
            textvariable=self.if_to_var, width=7)
        self.if_to_spin.pack(side="left")
        self.if_hint_label = ttk.Label(if_row, text="")
        self.if_hint_label.pack(side="left", padx=(8, 0))

        # Detail page timeout
        timeout_row = ttk.Frame(param_frame)
        timeout_row.pack(fill="x", pady=2)
        self.timeout_label = ttk.Label(timeout_row, text="", width=12, anchor="e")
        self.timeout_label.pack(side="left", padx=(0, 4))
        self.timeout_var = tk.IntVar(value=10)
        self.timeout_spin = ttk.Spinbox(
            timeout_row, from_=2, to=30, increment=1,
            textvariable=self.timeout_var, width=5)
        self.timeout_spin.pack(side="left")
        self.timeout_hint = ttk.Label(timeout_row, text="")
        self.timeout_hint.pack(side="left", padx=(8, 0))

        self.headless_var = tk.BooleanVar(value=False)
        self.headless_cb = ttk.Checkbutton(
            timeout_row, text="", variable=self.headless_var, padding=(12, 0))
        self.headless_cb.pack(side="left")

        self.browser_label = ttk.Label(timeout_row, text="")
        self.browser_label.pack(side="left", padx=(12, 4))
        self.browser_var = tk.StringVar(value="msedge")
        self.browser_combo = ttk.Combobox(
            timeout_row, textvariable=self.browser_var,
            values=["msedge", "chrome"], state="readonly", width=8)
        self.browser_combo.pack(side="left")

        # Year + Max results
        row2 = ttk.Frame(param_frame)
        row2.pack(fill="x", pady=4)

        self.year_label = ttk.Label(row2, text="")
        self.year_label.pack(side="left", **pad)
        self.year_from_var = tk.IntVar(value=2020)
        self.year_from_spin = ttk.Spinbox(
            row2, from_=1950, to=2026, textvariable=self.year_from_var, width=7)
        self.year_from_spin.pack(side="left")
        self.year_to_label = ttk.Label(row2, text=" - ")
        self.year_to_label.pack(side="left")
        self.year_to_var = tk.IntVar(value=2026)
        self.year_to_spin = ttk.Spinbox(
            row2, from_=1950, to=2026, textvariable=self.year_to_var, width=7)
        self.year_to_spin.pack(side="left")

        self.skip_year_var = tk.BooleanVar(value=False)
        self.skip_year_cb = ttk.Checkbutton(
            row2, text="", variable=self.skip_year_var, padding=(6, 0))
        self.skip_year_cb.pack(side="left")

        self.max_label = ttk.Label(row2, text="")
        self.max_label.pack(side="left", padx=(16, 4))
        self.max_var = tk.IntVar(value=100)
        self.max_spin = ttk.Spinbox(
            row2, from_=0, to=300, increment=10,
            textvariable=self.max_var, width=7)
        self.max_spin.pack(side="left")

        # Save path
        path_row = ttk.Frame(param_frame)
        path_row.pack(fill="x")
        self.save_label = ttk.Label(path_row, text="")
        self.save_label.pack(side="left", **pad)
        self.save_path_var = tk.StringVar()
        self.save_entry = ttk.Entry(path_row, textvariable=self.save_path_var,
                                    width=55)
        self.save_entry.pack(side="left", fill="x", expand=True)
        self.browse_btn = ttk.Button(path_row, text="",
                                     command=self._browse_path)
        self.browse_btn.pack(side="left", padx=(4, 0))

        # ==== Buttons ====
        btn_frame = ttk.Frame(root)
        btn_frame.pack(fill="x", padx=10, pady=8)
        self.search_btn = ttk.Button(btn_frame, text="",
                                     command=self._start_search)
        self.search_btn.pack(side="left", padx=(0, 8))
        self.stop_btn = ttk.Button(btn_frame, text="", command=self._stop_search,
                                   state="disabled")
        self.stop_btn.pack(side="left", padx=(0, 8))
        self.export_btn = ttk.Button(btn_frame, text="",
                                     command=self._export_results)
        self.export_btn.pack(side="left")

        # Progress
        self.progress = ttk.Progressbar(root, mode="determinate")
        self.progress.pack(fill="x", padx=10, pady=(0, 2))

        # Detailed status frame
        status_frame = ttk.Frame(root)
        status_frame.pack(fill="x", padx=10, pady=(0, 2))

        # Row 0: stage + elapsed
        stage_row = ttk.Frame(status_frame)
        stage_row.pack(fill="x")
        self.stage_var = tk.StringVar(value="")
        self.stage_label = ttk.Label(
            stage_row, textvariable=self.stage_var,
            style="Status.TLabel")
        self.stage_label.pack(side="left")
        self.elapsed_var = tk.StringVar(value="")
        self.elapsed_label = ttk.Label(
            stage_row, textvariable=self.elapsed_var,
            style="Status.TLabel", anchor="e")
        self.elapsed_label.pack(side="right")

        # Row 1: current article
        self.article_var = tk.StringVar(value="")
        self.article_label = ttk.Label(
            status_frame, textvariable=self.article_var,
            style="Status.TLabel", wraplength=1000, foreground="#555555")
        self.article_label.pack(fill="x")

        # Row 2: detail progress
        self.detail_var = tk.StringVar(value="")
        self.detail_label = ttk.Label(
            status_frame, textvariable=self.detail_var,
            style="Status.TLabel", wraplength=1000, foreground="#666666")
        self.detail_label.pack(fill="x")

        # Legacy status var (kept for compatibility)
        self.status_var = tk.StringVar(value="")
        self.status_label = ttk.Label(
            root, textvariable=self.status_var,
            style="Status.TLabel", wraplength=1000)
        self.status_label.pack(fill="x", padx=10, pady=(0, 2))

        # ==== Results ====
        results_frame = ttk.LabelFrame(root, padding=4)
        results_frame.pack(fill="both", expand=True, padx=10, pady=(2, 8))
        self.results_label = ttk.Label(results_frame, text="",
                                       style="Section.TLabel")
        self.results_label.pack(anchor="w", padx=4, pady=(2, 0))

        tree_frame = ttk.Frame(results_frame)
        tree_frame.pack(fill="both", expand=True, padx=4, pady=4)

        columns = ("title", "authors", "year", "journal", "citations", "doi")
        self.tree = ttk.Treeview(
            tree_frame, columns=columns, show="headings",
            selectmode="extended", height=14)
        self.tree.heading("title", text="Title")
        self.tree.heading("authors", text="Authors")
        self.tree.heading("year", text="Year")
        self.tree.heading("journal", text="Journal")
        self.tree.heading("citations", text="IF")
        self.tree.heading("doi", text="DOI")
        self.tree.column("title", width=340, minwidth=150)
        self.tree.column("authors", width=150, minwidth=80)
        self.tree.column("year", width=50, minwidth=40, anchor="center")
        self.tree.column("journal", width=190, minwidth=80)
        self.tree.column("citations", width=70, minwidth=50, anchor="center")
        self.tree.column("doi", width=190, minwidth=100)

        tree_scroll_y = ttk.Scrollbar(tree_frame, orient="vertical",
                                      command=self.tree.yview)
        tree_scroll_x = ttk.Scrollbar(tree_frame, orient="horizontal",
                                      command=self.tree.xview)
        self.tree.configure(yscrollcommand=tree_scroll_y.set,
                            xscrollcommand=tree_scroll_x.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        tree_scroll_y.grid(row=0, column=1, sticky="ns")
        tree_scroll_x.grid(row=1, column=0, sticky="ew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", self._show_abstract)

    # ---- Keyword Group Rows ----

    def _add_kw_row(self):
        if len(self._kw_vars) >= MAX_KW_GROUPS:
            return

        var = tk.StringVar()
        self._kw_vars.append(var)

        row_frame = ttk.Frame(self.kw_container)
        row_frame.pack(fill="x", pady=1)

        entry = ttk.Entry(row_frame, textvariable=var, width=60,
                          font=("Microsoft YaHei", 9))
        entry.pack(side="left", fill="x", expand=True)

        remove_btn = ttk.Button(row_frame, text="✕", width=3,
                                command=lambda rf=row_frame: self._remove_kw_row(rf))
        self._kw_rows.append((row_frame, entry, remove_btn))

        self._update_kw_remove_buttons()

    def _remove_kw_row(self, row_frame):
        if len(self._kw_vars) <= 1:
            return

        for i, (rf, entry, btn) in enumerate(self._kw_rows):
            if rf is row_frame:
                self._kw_vars.pop(i)
                self._kw_rows.pop(i)
                rf.destroy()
                break

        self._update_kw_remove_buttons()

    def _update_kw_remove_buttons(self):
        show = len(self._kw_vars) > 1
        for rf, entry, btn in self._kw_rows:
            if show:
                btn.pack(side="left", padx=(4, 0))
            else:
                btn.pack_forget()

    def _get_keyword_groups(self):
        return [v.get().strip() for v in self._kw_vars if v.get().strip()]

    # ---- Language ----

    def _set_lang(self, display_value):
        code = DISPLAY_TO_LANG.get(display_value, "zh")
        if code != self._lang_code:
            self._lang_code = code
            self._update_language()

    def _update_language(self, *_):
        lang = self._lang_code
        self.settings["language"] = lang
        save_settings(self.settings)

        self.root.title(t("window_title", lang))
        self.title_label.config(text=t("window_title", lang))
        self.lang_label.config(text=t("language_label", lang))

        self.login_btn.config(text=t("login_btn", lang))
        self.logout_btn.config(text=t("logout_btn", lang))

        self.scope_label.config(text=t("search_scope_label", lang))
        self.scope_rb1.config(text=t("scope_title_abstract", lang))
        self.scope_rb2.config(text=t("scope_title_only", lang))

        self.kw_label.config(text=t("keyword_label", lang))
        self.kw_add_btn.config(text=t("keyword_add", lang))

        self.author_label.config(text=t("author_label", lang))
        self.affiliation_label.config(text=t("affiliation_label", lang))
        self.journal_label.config(text=t("journal_label", lang))
        self.if_label.config(text=t("if_label", lang))
        self.if_hint_label.config(text=t("if_placeholder", lang))

        self.timeout_label.config(text=t("detail_timeout_label", lang))
        self.timeout_hint.config(text=t("detail_timeout_hint", lang))
        self.headless_cb.config(text=t("headless_label", lang))
        self.browser_label.config(text=t("browser_label", lang))
        self.skip_year_cb.config(text=t("skip_year_label", lang))

        self.year_label.config(text=t("year_label", lang))
        self.max_label.config(text=t("max_results_label", lang))
        self.save_label.config(text=t("save_path_label", lang))
        self.browse_btn.config(text=t("browse_btn", lang))
        self.search_btn.config(text=t("search_btn", lang))
        self.stop_btn.config(text=t("stop_btn", lang))
        self.export_btn.config(text=t("export_btn", lang))
        self.results_label.config(text=t("preview_label", lang))

        self.tree.heading("title", text=t("col_title", lang))
        self.tree.heading("authors", text=t("col_authors", lang))
        self.tree.heading("year", text=t("col_year", lang))
        self.tree.heading("journal", text=t("col_journal", lang))
        self.tree.heading("citations", text=t("col_citations", lang))
        self.tree.heading("doi", text=t("col_doi", lang))

        if not self.searching:
            self.status_var.set(t("status_ready", lang))
        self._update_login_status()
        self._refresh_tree()

    # ---- Login Management ----

    def _check_saved_auth(self):
        from scraper import XMolScraper
        xmol_auth = os.path.join(AUTH_DIR, "xmol_auth", "auth.json")
        xmol = XMolScraper(xmol_auth,
                           channel=self.settings.get("browser_channel", "msedge"))
        self._xmol_logged_in = xmol.check_login_quick()
        self._update_login_status()

    def _update_login_status(self):
        lang = self._lang_code
        if self._xmol_logged_in:
            self.login_status_lbl.config(
                text="✓ " + t("status_logged_in", lang),
                style="LoginOK.TLabel")
        else:
            self.login_status_lbl.config(
                text="✗ " + t("status_not_logged_in", lang),
                style="LoginFail.TLabel")
        self.logout_btn.config(
            state="normal" if self._xmol_logged_in else "disabled")

    def _do_login(self):
        lang = self._lang_code

        result = messagebox.askokcancel(
            t("login_instruction_title", lang),
            t("login_instruction", lang),
            parent=self.root)
        if not result:
            return

        self.login_btn.config(state="disabled")
        self.status_var.set(t("status_logging_in", lang))

        channel = self.settings.get("browser_channel", "msedge")
        auth_file = os.path.join(AUTH_DIR, "xmol_auth", "auth.json")
        from scraper import XMolScraper
        scraper = XMolScraper(auth_file, channel=channel)

        def run():
            try:
                scraper._init_browser()
                page = scraper._context.new_page()
                page.goto(scraper.SEARCH_URL,
                          wait_until="domcontentloaded", timeout=20000)
                self.root.after(0, lambda: self._show_login_wait(scraper))
            except Exception as e:
                self.root.after(0, lambda: self._on_login_error(str(e)))

        threading.Thread(target=run, daemon=True).start()

    def _show_login_wait(self, scraper):
        lang = self._lang_code

        wait_win = tk.Toplevel(self.root)
        wait_win.title("Login - X-Mol")
        wait_win.geometry("400x180")
        wait_win.transient(self.root)
        wait_win.resizable(False, False)

        msg = ("请在浏览器中完成 X-Mol 的登录。\n\n"
               "登录成功后，点击下方 [确认完成] 按钮。\n\n"
               "注意：确认前请勿关闭浏览器。") if lang == "zh" else \
              ("Please login to X-Mol in the browser.\n\n"
               "After successful login, click [Confirm] below.\n\n"
               "Note: Do not close the browser before confirming.")

        ttk.Label(wait_win, text=msg, wraplength=360, justify="center").pack(
            expand=True, pady=20)
        ttk.Label(wait_win, text=t("browser_close_hint", lang),
                  foreground="red").pack()

        def on_confirm():
            scraper.dispose()
            self._xmol_logged_in = True
            self._update_login_status()
            self.status_var.set(t("status_logged_in", lang))
            wait_win.destroy()
            self.login_btn.config(state="normal")

        def on_cancel():
            scraper.dispose()
            wait_win.destroy()
            self.login_btn.config(state="normal")
            self.status_var.set(t("status_ready", lang))

        ttk.Button(wait_win, text="确认完成" if lang == "zh" else "Confirm",
                   command=on_confirm).pack(pady=(0, 4))
        ttk.Button(wait_win, text="取消" if lang == "zh" else "Cancel",
                   command=on_cancel).pack(pady=(0, 10))

        wait_win.protocol("WM_DELETE_WINDOW", on_cancel)
        wait_win.grab_set()

    def _on_login_error(self, error_msg):
        self.login_btn.config(state="normal")
        lang = self.lang
        self.status_var.set(t("status_error", lang).format(error=error_msg))
        messagebox.showerror(
            "Login Error" if lang == "en" else "登录失败 - X-Mol",
            (f"Failed to open browser for X-Mol:\n\n{error_msg}\n\n"
             "Please ensure Microsoft Edge is installed and Playwright is "
             "configured.\nRun: python -m playwright install chromium"
             if lang == "en" else
             f"打开 X-Mol 浏览器失败：\n\n{error_msg}\n\n"
             "请确认已安装 Microsoft Edge，且 Playwright 已配置。"))

    def _do_logout(self):
        lang = self._lang_code
        import shutil

        if messagebox.askyesno(
                "Clear Login" if lang == "en" else "清除登录",
                ("Clear saved login state for X-Mol?"
                 if lang == "en" else "确定要清除 X-Mol 登录状态吗？")):
            path = os.path.join(AUTH_DIR, "xmol_auth")
            if os.path.exists(path):
                shutil.rmtree(path, ignore_errors=True)
            self._xmol_logged_in = False
            self._update_login_status()
            self.status_var.set(t("status_logout_done", lang))

    # ---- Settings ----

    def _load_settings(self):
        s = self.settings
        self.lang_display.set(LANG_TO_DISPLAY.get(self._lang_code, "中文"))
        self.year_from_var.set(s.get("year_from", 2020))
        self.year_to_var.set(s.get("year_to", 2026))
        self.max_var.set(s.get("max_total_results", 100))
        self.save_path_var.set(s.get("save_path", os.path.expanduser("~/Desktop")))
        self.scope_var.set(s.get("search_scope", "title_abstract"))
        self.author_var.set(s.get("author", ""))
        self.affiliation_var.set(s.get("affiliation", ""))
        self.journal_var.set(s.get("journal", ""))
        self.if_from_var.set(s.get("if_from", 0.0))
        self.if_to_var.set(s.get("if_to", 0.0))
        self.timeout_var.set(s.get("detail_timeout", 10))
        self.skip_year_var.set(s.get("skip_year_input", False))
        self.headless_var.set(s.get("headless", False))
        self.browser_var.set(s.get("browser_channel", "msedge"))

        saved_kw = s.get("keyword_groups", [])
        if not saved_kw:
            saved_kw = ["", ""]

        for kw_text in saved_kw:
            self._add_kw_row()
            self._kw_vars[-1].set(kw_text)

    def _save_settings(self):
        self.settings["language"] = self._lang_code
        self.settings["year_from"] = self.year_from_var.get()
        self.settings["year_to"] = self.year_to_var.get()
        self.settings["max_total_results"] = self.max_var.get()
        self.settings["save_path"] = self.save_path_var.get()
        self.settings["search_scope"] = self.scope_var.get()
        self.settings["author"] = self.author_var.get()
        self.settings["affiliation"] = self.affiliation_var.get()
        self.settings["journal"] = self.journal_var.get()
        self.settings["if_from"] = self.if_from_var.get()
        self.settings["if_to"] = self.if_to_var.get()
        self.settings["detail_timeout"] = self.timeout_var.get()
        self.settings["skip_year_input"] = self.skip_year_var.get()
        self.settings["headless"] = self.headless_var.get()
        self.settings["browser_channel"] = self.browser_var.get()
        self.settings["keyword_groups"] = [v.get() for v in self._kw_vars]
        save_settings(self.settings)

    def _browse_path(self):
        path = filedialog.askdirectory(
            title="Select Save Directory" if self.lang == "en" else "选择保存目录",
            initialdir=self.save_path_var.get())
        if path:
            self.save_path_var.set(path)
            self._save_settings()

    # ---- Validation ----

    def _validate_inputs(self):
        lang = self.lang
        kw_groups = self._get_keyword_groups()
        if not kw_groups:
            raise ValueError(t("error_no_keyword", lang))

        yf = self.year_from_var.get()
        yt = self.year_to_var.get()
        if yf > yt:
            raise ValueError(t("error_year_invalid", lang))

        if not self._xmol_logged_in:
            raise ValueError(t("error_not_logged_in", lang))

        if_from = self.if_from_var.get()
        if_to = self.if_to_var.get()
        if if_from < 0:
            if_from = 0.0
        if if_to < 0:
            if_to = 0.0

        detail_timeout = self.timeout_var.get()
        skip_year = self.skip_year_var.get()
        headless = self.headless_var.get()

        return (
            kw_groups, yf, yt,
            self.max_var.get(),
            self.scope_var.get(),
            self.author_var.get().strip(),
            self.affiliation_var.get().strip(),
            self.journal_var.get().strip(),
            if_from if if_from > 0 else None,
            if_to if if_to > 0 else None,
            detail_timeout,
            skip_year,
            headless,
        )

    # ---- Search ----

    def _start_search(self):
        if self.searching:
            return

        try:
            (kw_groups, yf, yt, max_results,
             search_scope, authors, affiliation, journal,
             if_from, if_to,
             detail_timeout, skip_year, headless) = self._validate_inputs()
        except ValueError as e:
            messagebox.showwarning(
                "Input Error" if self.lang == "en" else "输入错误", str(e))
            return

        # 0 = unlimited, use a large number for progress bar
        progress_max = max_results if max_results > 0 else 9999

        translated_groups = []
        for group in kw_groups:
            translated = translate_keywords([group])
            if translated:
                translated_groups.append(translated[0])
            else:
                translated_groups.append(group)

        if translated_groups != kw_groups:
            if self.lang == "zh":
                self.status_var.set(
                    f"关键词翻译: {'; '.join(kw_groups)}  →  "
                    f"{'; '.join(translated_groups)}")
            else:
                self.status_var.set(
                    f"Keywords translated: {'; '.join(kw_groups)}  →  "
                    f"{'; '.join(translated_groups)}")

        self._save_settings()

        self.articles = []
        for item in self.tree.get_children():
            self.tree.delete(item)

        self.searching = True
        self.stop_requested = False
        self.search_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.progress.config(value=0, maximum=progress_max)

        # Reset status display
        self.stage_var.set("")
        self.article_var.set("")
        self.detail_var.set("")
        self.elapsed_var.set("00:00")
        self._start_elapsed_timer()

        def run_search():
            from scraper import search_all
            try:
                # detail_pages_html as project cache
                project_dir = os.path.dirname(os.path.abspath(__file__))
                html_dir = os.path.join(project_dir, "detail_pages_html")

                unique = search_all(
                    keyword_groups=translated_groups,
                    year_from=yf, year_to=yt,
                    max_results=max_results,
                    auth_dir=AUTH_DIR,
                    search_scope=search_scope,
                    authors=authors,
                    affiliation=affiliation,
                    journal=journal,
                    if_from=if_from,
                    if_to=if_to,
                    detail_timeout=detail_timeout,
                    skip_year=skip_year,
                    html_dir=html_dir,
                    progress_callback=self._progress_callback,
                    stop_flag=lambda: self.stop_requested,
                    channel=self.settings.get("browser_channel", "msedge"),
                    headless=headless,
                )
                self.articles = unique
                if not unique:
                    self.root.after(0, self._on_search_no_results)
                else:
                    self.root.after(0, lambda: self._on_search_done(
                        len(unique), translated_groups, yf, yt))
            except Exception as e:
                import traceback
                traceback.print_exc()
                self.root.after(0, lambda: self._on_search_error(str(e)))

        self.search_thread = threading.Thread(target=run_search, daemon=True)
        self.search_thread.start()

    def _progress_callback(self, source, fetched, total, **kwargs):
        lang = self.lang
        stage = kwargs.get("stage", "")

        def update():
            self.progress.config(value=min(fetched, int(
                self.progress.cget("maximum"))))

            if stage == "search_page":
                page = kwargs.get("page", 1)
                self.stage_var.set(
                    f"🔍  {t('status_searching', lang).format(page=page)}")
                self.detail_var.set(
                    f"{t('status_found', lang).format(count=fetched)}"
                    f"  |  Page {page}")
                self.article_var.set("")

            elif stage == "extract":
                page = kwargs.get("page", 1)
                card = kwargs.get("card", 1)
                card_total = kwargs.get("card_total", 1)
                title = kwargs.get("title", "")
                self.stage_var.set(
                    f"📄  {t('status_found', lang).format(count=fetched)}"
                    f"  —  Page {page}, Card {card}/{card_total}")
                self.detail_var.set(
                    f"Max: {total if total < 9999999 else '∞'}"
                    f"  |  Found: {fetched}"
                    f"  |  Elapsed: {self.elapsed_var.get()}")
                self.article_var.set(f"📌  {title}" if title else "")

            elif stage == "detail_wait":
                title = kwargs.get("title", "")
                self.stage_var.set(
                    f"⏳  Loading detail page..."
                    f"  (timeout: {self.timeout_var.get()}s)")
                self.article_var.set(f"📌  {title}" if title else "")

            elif stage == "detail_ok":
                title = kwargs.get("title", "")
                self.stage_var.set(
                    f"✅  Extracted detail — {fetched}/{total if total < 9999999 else '∞'}")
                self.article_var.set(f"📌  {title}" if title else "")

            elif stage == "dedup":
                self.stage_var.set(t("status_dedup", lang))
                self.article_var.set("")
                self.detail_var.set("")

            elif stage == "error":
                err = kwargs.get("error", "")
                self.stage_var.set(
                    t("status_error", lang).format(error=err[:80]))
                self.article_var.set("")
                self.detail_var.set("")

            else:
                # fallback
                self.stage_var.set(
                    f"{source}  {t('status_found', lang).format(count=fetched)}")

            # Legacy status
            self.status_var.set(self.stage_var.get())

        self.root.after(0, update)

    def _start_elapsed_timer(self):
        import time
        self._start_time = time.time()
        self._update_elapsed()

    def _stop_elapsed_timer(self):
        if self._elapsed_timer_id is not None:
            try:
                self.root.after_cancel(self._elapsed_timer_id)
            except Exception:
                pass
            self._elapsed_timer_id = None

    def _update_elapsed(self):
        if self._start_time is None:
            return
        import time
        elapsed = int(time.time() - self._start_time)
        mins, secs = divmod(elapsed, 60)
        self.elapsed_var.set(f"{mins:02d}:{secs:02d}")
        self._elapsed_timer_id = self.root.after(1000, self._update_elapsed)

    def _on_search_done(self, count, keyword_groups, yf, yt):
        self.searching = False
        self._stop_elapsed_timer()
        self.search_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        lang = self.lang

        for i, article in enumerate(self.articles, 1):
            self._insert_article(i, article)

        self.progress.config(value=min(count, int(
            self.progress.cget("maximum"))))

        if count == 0:
            self.status_var.set(t("status_no_results", lang))
            return

        self.stage_var.set(t("status_saving", lang))
        self.status_var.set(t("status_saving", lang))
        save_path = self.save_path_var.get().strip()
        if not save_path:
            save_path = os.path.expanduser("~/Desktop")
            self.save_path_var.set(save_path)

        try:
            files = write_articles_to_markdown(
                articles=self.articles, save_dir=save_path,
                keywords=keyword_groups, year_from=yf, year_to=yt,
                sources={"X-Mol": True}, lang=lang)
            msg = t("status_done", lang).format(count=count, files=len(files))
            self.stage_var.set(f"✅  {msg}")
            self.status_var.set(msg)
            self.article_var.set("")
            self.detail_var.set("")
            save_cache()
            # Clean up detail page cache
            try:
                project_dir = os.path.dirname(os.path.abspath(__file__))
                cache_dir = os.path.join(project_dir, "detail_pages_html")
                if os.path.isdir(cache_dir):
                    shutil.rmtree(cache_dir)
            except Exception:
                pass
            if sys.platform == "win32":
                os.startfile(save_path)
        except Exception as e:
            self.status_var.set(t("status_error", lang).format(error=str(e)))

    def _on_search_error(self, error_msg):
        self.searching = False
        self._stop_elapsed_timer()
        self.search_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        save_cache()
        lang = self.lang
        self.status_var.set(t("status_error", lang).format(error=error_msg))
        messagebox.showerror(
            "Search Error" if lang == "en" else "检索错误",
            ("Search failed:\n\n"
             f"{error_msg}\n\n"
             "Please check that:\n"
             "- You are logged in to X-Mol\n"
             "- The browser window is not closed during search\n"
             "- The website layout has not changed"
             if lang == "en" else
             f"检索失败：\n\n{error_msg}\n\n"
             "请确认：\n"
             "- 已登录 X-Mol\n"
             "- 检索过程中浏览器窗口未被关闭\n"
             "- 网站页面结构未发生变化"))

    def _on_search_no_results(self):
        self.searching = False
        self._stop_elapsed_timer()
        self.search_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        save_cache()
        lang = self.lang
        self.status_var.set(t("status_no_results", lang))
        messagebox.showwarning(
            "No Results" if lang == "en" else "无结果",
            ("No articles found.\n\n"
             "Possible reasons:\n"
             "- The search returned zero results\n"
             "- The website selectors may have changed\n"
             "- Try different keywords or year range\n\n"
             "Please check the browser window for details."
             if lang == "en" else
             "未找到文献。\n\n"
             "可能原因：\n"
             "- 检索结果确实为空\n"
             "- 网站页面结构已变化，未能解析结果\n"
             "- 尝试更换关键词或年份范围\n\n"
             "请查看浏览器窗口了解详情。"))

    def _stop_search(self):
        if not self.searching:
            return
        lang = self.lang
        if messagebox.askyesno(
                "Stop Search" if lang == "en" else "停止检索",
                t("confirm_stop", lang)):
            self.stop_requested = True
            self._stop_elapsed_timer()
            msg = t("status_stopped", lang).format(count=len(self.articles))
            self.stage_var.set(f"⏹  {msg}")
            self.status_var.set(msg)

    # ---- Tree Helpers ----

    def _insert_article(self, index, article):
        authors_short = ", ".join(article.authors[:3])
        if len(article.authors) > 3:
            authors_short += " et al."
        self.tree.insert("", "end", iid=str(index), values=(
            article.title[:120],
            authors_short,
            article.year,
            article.journal[:60],
            article.citation_count,
            article.doi,
        ))

    def _refresh_tree(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for i, art in enumerate(self.articles, 1):
            self._insert_article(i, art)

    # ---- Export ----

    def _export_results(self):
        if not self.articles:
            return
        lang = self.lang
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo(
                "Info" if lang == "en" else "提示",
                "Please select articles first." if lang == "en" else "请先选择文献")
            return

        selected = []
        for item_id in selection:
            try:
                idx = int(item_id) - 1
                if 0 <= idx < len(self.articles):
                    selected.append(self.articles[idx])
            except ValueError:
                pass
        if not selected:
            return

        filepath = filedialog.asksaveasfilename(
            title="Export Selected" if lang == "en" else "导出选中文献",
            initialdir=self.save_path_var.get().strip(),
            defaultextension=".md",
            filetypes=[("Markdown", "*.md"), ("All Files", "*.*")],
            initialfile="Selected_Articles.md")
        if not filepath:
            return

        try:
            kw_groups = self._get_keyword_groups()
            files = write_articles_to_markdown(
                articles=selected,
                save_dir=os.path.dirname(filepath),
                keywords=kw_groups,
                year_from=self.year_from_var.get(),
                year_to=self.year_to_var.get(),
                sources={"X-Mol": True},
                lang=lang,
                articles_per_file=len(selected) + 1,
            )
            if files and os.path.basename(files[0]) != os.path.basename(filepath):
                if os.path.exists(filepath):
                    os.remove(filepath)
                os.rename(files[0], filepath)
            messagebox.showinfo(
                "Done" if lang == "en" else "完成",
                ("Exported {n} articles.".format(n=len(selected))
                 if lang == "en" else f"已导出 {len(selected)} 篇文献"))
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ---- Abstract Viewer ----

    def _show_abstract(self, event):
        lang = self.lang
        selection = self.tree.selection()
        if not selection:
            return
        try:
            idx = int(selection[0]) - 1
            if idx < 0 or idx >= len(self.articles):
                return
        except ValueError:
            return

        article = self.articles[idx]
        win = tk.Toplevel(self.root)
        win.title(f"{article.title[:60]}...")
        win.geometry("700x450")
        win.minsize(400, 300)
        win.transient(self.root)

        info_lines = [
            f"Title: {article.title}",
            f"Authors: {', '.join(article.authors)}",
            f"Year: {article.year}  |  Journal: {article.journal}",
            f"IF: {article.citation_count}  |  Source: {article.source}",
        ]
        if article.doi:
            info_lines.append(f"DOI: {article.doi}")
        if article.keywords:
            info_lines.append(f"Keywords: {', '.join(article.keywords)}")

        info_frame = ttk.Frame(win, padding=8)
        info_frame.pack(fill="x")
        info_text = tk.Text(info_frame, height=6, width=80, wrap="word",
                            font=("Microsoft YaHei", 9))
        info_text.pack(fill="x")
        info_text.insert("1.0", "\n".join(info_lines))
        info_text.config(state="disabled")

        ttk.Label(win, text="Abstract:" if lang == "en" else "摘要:",
                  style="Section.TLabel").pack(anchor="w", padx=10, pady=(8, 0))

        abs_frame = ttk.Frame(win, padding=8)
        abs_frame.pack(fill="both", expand=True)
        abs_text = tk.Text(abs_frame, wrap="word", font=("Microsoft YaHei", 10))
        abs_text.pack(fill="both", expand=True, side="left")
        abs_scroll = ttk.Scrollbar(abs_frame, orient="vertical",
                                   command=abs_text.yview)
        abs_text.configure(yscrollcommand=abs_scroll.set)
        abs_scroll.pack(side="right", fill="y")

        abstract = article.abstract or (
            "(No abstract available)" if lang == "en" else "(无摘要)")
        abs_text.insert("1.0", abstract)
        abs_text.config(state="disabled")

    # ---- Close ----

    @staticmethod
    def _hide_terminal():
        """Hide the Windows console window."""
        try:
            import ctypes
            hwnd = ctypes.windll.kernel32.GetConsoleWindow()
            if hwnd:
                ctypes.windll.user32.ShowWindow(hwnd, 0)  # SW_HIDE
        except Exception:
            pass

    def _on_close(self):
        self._save_settings()
        save_cache()
        if self.searching:
            self.stop_requested = True
        self.root.destroy()

    def run(self):
        self.status_var.set(t("status_ready", self.lang))
        self.root.mainloop()


def main():
    app = AdvanceLiteratureApp()
    app.run()


if __name__ == "__main__":
    main()
