"""
X-Mol 文献初筛 - Configuration & i18n
配置与国际化
"""

import os
import json

_DATA_DIR = os.path.join("C:\\Users\\Public", ".xmol-screener")
SETTINGS_FILE = os.path.join(_DATA_DIR, "settings.json")
AUTH_DIR = os.path.join(_DATA_DIR, "auth")

DEFAULT_SETTINGS = {
    "language": "zh",
    "save_path": os.path.expanduser("~/Desktop"),
    "max_total_results": 100,
    "year_from": 2020,
    "year_to": 2026,
    "articles_per_file": 50,
    "headless": False,
    "browser_channel": "msedge",
    "detail_timeout": 10,
    "skip_year_input": False,
}

TEXTS = {
    "zh": {
        "window_title": "X-mol文献初筛",
        "language_label": "界面语言 / Language:",
        # Search scope
        "search_scope_label": "检索范围:",
        "scope_title_abstract": "在标题和摘要中搜索",
        "scope_title_only": "只在标题中搜索",
        # Keywords
        "keyword_label": "检索关键词:",
        "keyword_placeholder": "一个输入框里的多个词条，会按照一个词组对待，不会分开搜索",
        "keyword_add": "+ 添加关键词组",
        # Authors
        "author_label": "作者:",
        "author_placeholder": "输入作者英文名，多个作者逗号分隔",
        # Affiliation
        "affiliation_label": "作者单位:",
        "affiliation_placeholder": "输入作者单位的英文名称进行搜索",
        # Journal
        "journal_label": "期刊名称:",
        "journal_placeholder": "输入期刊英文名称",
        # Year
        "headless_label": "隐藏浏览器",
        "browser_label": "浏览器:",
        "detail_timeout_label": "等待时间:",
        "detail_timeout_hint": "详情页加载等待秒数",
        "skip_year_label": "不输入出版时间",
        "year_label": "出版时间:",
        "year_from": "从",
        "year_to": "到",
        "if_label": "IF范围:",
        "if_placeholder": "不填则不限制IF范围",
        # Max results
        "max_results_label": "最大结果数(0=无上限):",
        # Save path
        "save_path_label": "保存路径:",
        "browse_btn": "浏览...",
        # Buttons
        "login_btn": "登录 X-Mol",
        "logout_btn": "清除登录状态",
        "search_btn": "开始检索",
        "stop_btn": "停止",
        "export_btn": "导出选中",
        # Status
        "preview_label": "检索结果预览:",
        "status_ready": "就绪。请先登录 X-Mol 再检索。",
        "status_login_required": "请先登录 X-Mol",
        "status_logging_in": "正在打开浏览器登录... 请在浏览器中完成登录。",
        "status_logged_in": "已登录 X-Mol",
        "status_not_logged_in": "未登录",
        "status_logout_done": "已清除登录状态",
        "status_searching": "正在检索 X-Mol (第{page}页)...",
        "status_found": "已找到 {count} 篇文献",
        "status_done": "检索完成！共找到 {count} 篇文献，保存到 {files} 个文件",
        "status_stopped": "检索已停止，共找到 {count} 篇文献",
        "status_error": "错误: {error}",
        "status_saving": "正在保存到文件...",
        "status_no_results": "未找到匹配的文献",
        "status_dedup": "正在去重...",
        # Errors
        "error_no_keyword": "请输入至少一个关键词",
        "error_year_invalid": "年份范围无效",
        "error_not_logged_in": "请先登录 X-Mol",
        "error_network": "网络请求失败: {error}",
        "error_save": "文件保存失败: {error}",
        # File export
        "file_prefix": "高级文献检索结果",
        "col_title": "标题",
        "col_authors": "作者",
        "col_year": "年份",
        "col_journal": "期刊",
        "col_citations": "IF",
        "col_doi": "DOI",
        # Dialogs
        "confirm_stop": "确定要停止检索吗？",
        "login_instruction_title": "登录说明",
        "login_instruction": "即将打开浏览器窗口。\n\n请在浏览器中手动登录 X-Mol：\n- 通过手机号/邮箱或微信登录\n\n登录成功后，返回此窗口点击 [确认] 继续。\n\n注意：登录状态会被保存，下次无需重复登录。",
        "checking_login": "正在检查登录状态...",
        "browser_close_hint": "登录完成后请勿关闭浏览器，先点击下方\"确认\"按钮。",
    },
    "en": {
        "window_title": "X-mol文献初筛",
        "language_label": "Language:",
        "search_scope_label": "Search Scope:",
        "scope_title_abstract": "Title & Abstract",
        "scope_title_only": "Title Only",
        "keyword_label": "Keywords:",
        "keyword_placeholder": "Multiple words in one box treated as a phrase",
        "keyword_add": "+ Add Keyword Group",
        "author_label": "Authors:",
        "author_placeholder": "Enter author name(s), comma separated",
        "affiliation_label": "Affiliation:",
        "affiliation_placeholder": "Enter institution name in English",
        "journal_label": "Journal:",
        "journal_placeholder": "Enter journal name in English",
        "headless_label": "Hide Browser",
        "browser_label": "Browser:",
        "detail_timeout_label": "Timeout:",
        "detail_timeout_hint": "Detail page load wait (s)",
        "skip_year_label": "Skip publication year",
        "year_label": "Publication Time:",
        "year_from": "From",
        "year_to": "To",
        "if_label": "IF Range:",
        "if_placeholder": "Leave empty to skip IF filter",
        "max_results_label": "Max Results (0=unlimited):",
        "save_path_label": "Save Path:",
        "browse_btn": "Browse...",
        "login_btn": "Login to X-Mol",
        "logout_btn": "Clear Login",
        "search_btn": "Search",
        "stop_btn": "Stop",
        "export_btn": "Export Selected",
        "preview_label": "Search Results Preview:",
        "status_ready": "Ready. Please login to X-Mol first.",
        "status_login_required": "Please login to X-Mol first",
        "status_logging_in": "Opening browser for login... Please login in the browser.",
        "status_logged_in": "Logged in: X-Mol",
        "status_not_logged_in": "Not logged in",
        "status_logout_done": "Login state cleared",
        "status_searching": "Searching X-Mol (page {page})...",
        "status_found": "Found {count} articles",
        "status_done": "Search complete! Found {count} articles, saved to {files} file(s)",
        "status_stopped": "Search stopped. Found {count} articles",
        "status_error": "Error: {error}",
        "status_saving": "Saving to files...",
        "status_no_results": "No matching articles found",
        "status_dedup": "Deduplicating...",
        "error_no_keyword": "Please enter at least one keyword",
        "error_year_invalid": "Invalid year range",
        "error_not_logged_in": "Please login to X-Mol first",
        "error_network": "Network request failed: {error}",
        "error_save": "File save failed: {error}",
        "file_prefix": "Advance_Literature_Results",
        "col_title": "Title",
        "col_authors": "Authors",
        "col_year": "Year",
        "col_journal": "Journal",
        "col_citations": "IF",
        "col_doi": "DOI",
        "confirm_stop": "Are you sure you want to stop the search?",
        "login_instruction_title": "Login Instructions",
        "login_instruction": "A browser window will open.\n\nPlease login manually to X-Mol:\n- Via phone/email or WeChat\n\nAfter successful login, return here and click \"Confirm\".\n\nNote: Login state will be saved for future use.",
        "checking_login": "Checking login status...",
        "browser_close_hint": "Do not close the browser after login. Click \"Confirm\" button below first.",
    }
}


def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
            for key, val in DEFAULT_SETTINGS.items():
                if key not in saved:
                    saved[key] = val
            return saved
        except Exception:
            return dict(DEFAULT_SETTINGS)
    return dict(DEFAULT_SETTINGS)


def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def t(key, lang="zh"):
    return TEXTS.get(lang, TEXTS["zh"]).get(key, TEXTS["zh"].get(key, key))
