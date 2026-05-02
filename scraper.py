"""
X-Mol 文献初筛 - Browser-based scraper
Uses Playwright to automate browser with cookie-based authentication.
"""

import os
import re
import time
from collections import OrderedDict
from playwright.sync_api import sync_playwright


# ---- Article Data Class ----

class Article:
    __slots__ = ("title", "authors", "year", "journal", "doi",
                 "abstract", "keywords", "citation_count", "source",
                 "publication_date", "link")

    def __init__(self):
        self.title = ""
        self.authors = []
        self.year = ""
        self.journal = ""
        self.doi = ""
        self.abstract = ""
        self.keywords = []
        self.citation_count = 0
        self.source = "X-Mol"
        self.publication_date = ""
        self.link = ""

    def dedup_key(self):
        if self.doi:
            return self.doi.lower().strip()
        t = self.title.lower().strip().rstrip(".")
        return "".join(c for c in t if c.isalnum() or c.isspace())[:200]


def deduplicate_articles(articles):
    seen = OrderedDict()
    for a in articles:
        key = a.dedup_key()
        if key not in seen:
            seen[key] = a
        else:
            existing = seen[key]
            if (not existing.abstract or
                    (a.abstract and len(a.abstract) > len(existing.abstract))):
                existing.abstract = a.abstract
            if not existing.journal and a.journal:
                existing.journal = a.journal
            if existing.citation_count < a.citation_count:
                existing.citation_count = a.citation_count
    return list(seen.values())


# ---- Extraction Helpers ----

def _safe_inner_text(el):
    try:
        return el.inner_text().strip()
    except Exception:
        return ""


def _safe_text_content(el):
    """Get textContent — includes text in hidden (display:none) elements."""
    try:
        text = el.text_content()
        return text.strip() if text else ""
    except Exception:
        return ""


def _extract_from_detail_page(detail_page):
    """
    Extract full article info from a detail page (already loaded / visible).
    Returns an Article; fields are empty strings if extraction fails.
    """
    article = Article()
    article.source = "X-Mol"

    # ---- Title ----
    try:
        el = detail_page.query_selector(
            '[class*="PaperInfo"][class*="title"]')
        if el:
            article.title = _safe_inner_text(el)
    except Exception:
        pass

    # ---- Journal ----
    try:
        el = detail_page.query_selector(
            '[class*="PaperInfo"][class*="journal"]')
        if el:
            article.journal = _safe_inner_text(el)
    except Exception:
        pass

    # ---- Impact Factor ----
    try:
        el = detail_page.query_selector(
            '[class*="PaperInfo"][class*="ifValue"]')
        if el:
            val = _safe_inner_text(el)
            if val:
                article.citation_count = float(val)
    except Exception:
        pass

    # ---- Authors ----
    try:
        els = detail_page.query_selector_all(
            '[class*="PaperInfo"][class*="authorWithAffiliation"]')
        if els:
            names = [_safe_inner_text(a) for a in els]
            article.authors = [n for n in names if n]
    except Exception:
        pass

    # ---- DOI & Year (extracted from meta text) ----
    try:
        el = detail_page.query_selector(
            '[class*="PaperInfo"][class*="meta"]')
        if el:
            text = _safe_inner_text(el)
            doi_m = re.search(r'DOI\s*:\s*(10\.\S+)', text)
            if doi_m:
                article.doi = doi_m.group(1).rstrip(".,;")
            date_m = re.search(r'Pub Date\s*:\s*(\d{4})', text)
            if date_m:
                article.year = date_m.group(1)
    except Exception:
        pass

    # ---- Link ----
    try:
        article.link = detail_page.url
    except Exception:
        pass

    # ---- English Abstract ----
    try:
        el = detail_page.query_selector(
            '[class*="PaperContent"][class*="abstract"]')
        if el:
            article.abstract = _safe_inner_text(el)
            if not article.abstract:
                article.abstract = _safe_text_content(el)
                if article.abstract:
                    article.abstract = re.sub(
                        r'\s+', ' ', article.abstract).strip()
    except Exception:
        pass

    # ---- Chinese Abstract (may be hidden, use text_content) ----
    try:
        el = detail_page.query_selector(
            '[class*="PaperContent"][class*="summaryZh"]')
        if el:
            zh = _safe_text_content(el)
            if zh:
                zh = re.sub(r'\s+', ' ', zh).strip()
                if article.abstract:
                    article.abstract += "\n\n【中文摘要】\n" + zh
                else:
                    article.abstract = "【中文摘要】\n" + zh
    except Exception:
        pass

    return article


# ---- X-Mol Scraper ----

class XMolScraper:
    """Scrape X-Mol paper search with Playwright browser automation."""

    SOURCE_NAME = "X-Mol"
    BASE = "https://www.x-mol.com"
    SEARCH_URL = f"{BASE}/paper/search"

    def __init__(self, auth_file, headless=False, channel="msedge",
                 html_dir=None, detail_timeout=10):
        self.auth_file = auth_file
        self.headless = headless
        self.channel = channel
        self.html_dir = html_dir
        self.detail_timeout = detail_timeout
        self._playwright = None
        self._context = None

    # -- Browser lifecycle --

    def _init_browser(self):
        os.makedirs(os.path.dirname(self.auth_file), exist_ok=True)
        self._playwright = sync_playwright().start()
        browser_args = [
            "--disable-blink-features=AutomationControlled",
            "--disable-features=AutomationControlled",
        ]
        self._context = self._playwright.chromium.launch_persistent_context(
            user_data_dir=os.path.dirname(self.auth_file),
            channel=self.channel,
            headless=self.headless,
            accept_downloads=False,
            args=browser_args,
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
        )

    def check_login_quick(self):
        auth_dir = os.path.dirname(self.auth_file)
        if not os.path.exists(auth_dir):
            return False
        try:
            contents = os.listdir(auth_dir)
        except OSError:
            return False
        return any(f in contents for f in
                   ["Preferences", "Cookies", "Local State", "Default"])

    def login(self, status_callback=None):
        if status_callback:
            status_callback("正在启动浏览器...")
        self._init_browser()
        page = self._context.new_page()
        page.goto(self.SEARCH_URL, wait_until="domcontentloaded",
                  timeout=20000)
        if status_callback:
            status_callback(
                "请在浏览器中登录 X-Mol，完成后手动关闭登录提示窗口...")
        return page

    def close_login(self):
        pass

    def dispose(self):
        try:
            if self._context:
                self._context.close()
        except Exception:
            pass
        try:
            if self._playwright:
                self._playwright.stop()
        except Exception:
            pass

    # -- Main search entry point --

    def search(self, keyword_groups, year_from, year_to, max_results,
               search_scope="title_abstract", authors="", affiliation="",
               journal="", if_from=None, if_to=None,
               skip_year=False,
               progress_callback=None, stop_flag=None):
        """
        Fill advanced search form → submit → for each result card,
        click → wait for detail page → extract → history.back →
        next card.  Yields Article objects.
        """
        if not self._context:
            self._init_browser()

        page = self._context.new_page()
        articles_found = 0
        if max_results <= 0:
            max_results = 9999999  # 0 = unlimited

        try:
            # Navigate to search page
            page.goto(self.SEARCH_URL, wait_until="domcontentloaded",
                      timeout=30000)
            try:
                page.wait_for_selector(
                    'button[type="submit"]', state="visible", timeout=20000)
            except Exception:
                pass

            # ---- Fill form ----
            if search_scope == "title_only":
                radios = page.query_selector_all('input[type="radio"]')
                if len(radios) >= 2:
                    try:
                        radios[1].click()
                        time.sleep(0.3)
                    except Exception:
                        pass

            kw_inputs = page.query_selector_all(
                'input[name*="keywordList"][name*="option"]')
            for i, kw in enumerate(keyword_groups):
                if not kw.strip():
                    continue
                if i < len(kw_inputs):
                    kw_inputs[i].click()
                    kw_inputs[i].fill("")
                    time.sleep(0.2)
                    kw_inputs[i].fill(kw.strip())
                    time.sleep(0.2)

            if authors and authors.strip():
                ai = page.query_selector_all(
                    'input[name*="authorList"][name*="option"]')
                if ai:
                    ai[0].click()
                    ai[0].fill("")
                    time.sleep(0.2)
                    ai[0].fill(authors.strip())
                    time.sleep(0.2)

            if affiliation and affiliation.strip():
                aff = page.query_selector('input[name="affiliation"]')
                if aff:
                    aff.click()
                    aff.fill("")
                    time.sleep(0.2)
                    aff.fill(affiliation.strip())
                    time.sleep(0.2)

            if journal and journal.strip():
                js = page.query_selector('[class*="journalInput"]')
                if js:
                    try:
                        js.click()
                        time.sleep(0.3)
                        inp = js.query_selector('input')
                        if inp:
                            inp.fill(journal.strip())
                            time.sleep(0.3)
                            inp.press("Enter")
                            time.sleep(0.5)
                    except Exception:
                        pass

            # Year range — Ant Design DatePicker (skip_year=True skips filling)
            if not skip_year:
                yf_s, yt_s = str(year_from), str(year_to)
                dl = page.locator('.ant-picker-input input')
                for i, val in enumerate([yf_s, yt_s]):
                    if i >= dl.count():
                        break
                    try:
                        inp = dl.nth(i)
                        inp.click()
                        time.sleep(0.5)
                        inp.evaluate("""(el, v) => {
                            const nativeSetter = Object.getOwnPropertyDescriptor(
                                window.HTMLInputElement.prototype, 'value'
                            ).set;
                            nativeSetter.call(el, v);
                            el.dispatchEvent(new Event('input', { bubbles: true }));
                            el.dispatchEvent(new Event('change', { bubbles: true }));
                        }""", val)
                        time.sleep(0.3)
                        inp.press("Escape")
                        time.sleep(0.4)
                    except Exception:
                        pass

            # IF range — number inputs (type="number") in the advanced sidebar
            if (if_from is not None and if_from > 0) or \
               (if_to is not None and if_to > 0):
                vals = [
                    str(int(if_from)) if if_from and if_from > 0 else "",
                    str(int(if_to)) if if_to and if_to > 0 else "",
                ]
                il = page.locator('input[type="number"]')
                for i, val in enumerate(vals):
                    if not val:
                        continue
                    try:
                        inp = il.nth(i)
                        inp.click()
                        inp.fill("")
                        time.sleep(0.2)
                        inp.fill(val)
                        time.sleep(0.2)
                    except Exception:
                        pass

            # ---- Submit ----
            btn = page.query_selector(
                'button[type="submit"]:has-text("搜")')
            if not btn:
                btn = page.query_selector(
                    'form[class*="searchBox"] button[type="submit"]')
            if not btn:
                btn = page.query_selector('button:has-text("搜索")')
            if btn:
                btn.click()
            elif kw_inputs:
                kw_inputs[0].press("Enter")

            # Wait for results
            try:
                page.wait_for_selector(
                    '[class*="resultCard"]', state="visible", timeout=30000)
            except Exception:
                pass

            # ---- Per-page loop (with lazy loading scroll + pagination) ----
            page_num = 0
            while articles_found < max_results:
                page_num += 1
                if stop_flag and stop_flag():
                    break

                if progress_callback:
                    progress_callback("X-Mol", articles_found, max_results,
                                      stage="search_page", page=page_num)

                # Scroll to bottom to trigger lazy loading of cards
                try:
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    time.sleep(2)
                except Exception:
                    pass

                cards = page.query_selector_all(
                    '[class*="SearchPaperListCard"][class*="resultCard"]')
                if not cards:
                    cards = page.query_selector_all('[class*="resultCard"]')
                if not cards:
                    break

                # Card-level data (fallback)
                card_articles = []
                for card in cards[:max_results - articles_found]:
                    a = self._extract_from_card(card)
                    if a and a.title:
                        card_articles.append(a)
                if not card_articles:
                    break

                for i, article in enumerate(card_articles):
                    if articles_found >= max_results:
                        break

                    if stop_flag and stop_flag():
                        yield article
                        articles_found += 1
                        continue

                    if progress_callback:
                        progress_callback(
                            "X-Mol", articles_found, max_results,
                            stage="extract", page=page_num,
                            card=i + 1, card_total=len(card_articles),
                            title=article.title[:100] if article.title else "")

                    # Re-query cards (DOM may shift between iterations)
                    current = page.query_selector_all(
                        '[class*="SearchPaperListCard"]'
                        '[class*="resultCard"]')
                    if not current:
                        current = page.query_selector_all(
                            '[class*="resultCard"]')

                    if i < len(current):
                        card = current[i]
                        target = (card.query_selector(
                                      '[class*="cardTitle"]') or card)

                        # X-Mol opens detail pages in a NEW TAB
                        # (target="_blank" / window.open), NOT via SPA
                        # pushState.  Use expect_page() to capture the
                        # new page that opens on click.
                        detail_page = None
                        detail_ok = False
                        try:
                            with self._context.expect_page(
                                    timeout=6000) as event:
                                target.click()
                            detail_page = event.value
                        except Exception:
                            pass

                        if detail_page:
                            try:
                                try:
                                    if progress_callback:
                                        progress_callback(
                                            "X-Mol", articles_found,
                                            max_results,
                                            stage="detail_wait",
                                            page=page_num,
                                            card=i + 1,
                                            card_total=len(
                                                card_articles),
                                            title=article.title[:100]
                                            if article.title else "")

                                    detail_page.wait_for_selector(
                                        '[class*="PaperContent"]'
                                        '[class*="abstract"]',
                                        state="visible",
                                        timeout=self.detail_timeout * 1000)

                                    dd = _extract_from_detail_page(
                                        detail_page)
                                    if dd and not dd.abstract:
                                        time.sleep(2)
                                        dd = _extract_from_detail_page(
                                            detail_page)

                                    if dd and (dd.title or dd.abstract):
                                        detail_ok = True
                                        if progress_callback:
                                            progress_callback(
                                                "X-Mol", articles_found,
                                                max_results,
                                                stage="detail_ok",
                                                page=page_num,
                                                card=i + 1,
                                                card_total=len(
                                                    card_articles),
                                                title=article.title[:100]
                                                if article.title
                                                else "")
                                        if dd.title:
                                            article.title = dd.title
                                        if dd.authors:
                                            article.authors = dd.authors
                                        if dd.year:
                                            article.year = dd.year
                                        if dd.journal:
                                            article.journal = dd.journal
                                        if dd.doi:
                                            article.doi = dd.doi
                                        if dd.abstract:
                                            article.abstract = dd.abstract
                                        if dd.citation_count:
                                            article.citation_count = \
                                                dd.citation_count
                                        article.link = (detail_page.url
                                                        or article.link)

                                    # Save HTML + TXT from detail page
                                    if self.html_dir and article.title:
                                        try:
                                            os.makedirs(self.html_dir,
                                                        exist_ok=True)
                                            safe = re.sub(
                                                r'[<>:"/\\|?*]', '_',
                                                article.title[:80])
                                            idx_s = \
                                                f"{articles_found + 1:03d}"
                                            hp = os.path.join(
                                                self.html_dir,
                                                f"{idx_s}_{safe}.html")
                                            with open(hp, "w",
                                                      encoding="utf-8") as f:
                                                f.write(
                                                    detail_page.content())
                                            tp = os.path.join(
                                                self.html_dir,
                                                f"{idx_s}_{safe}.txt")
                                            with open(tp, "w",
                                                      encoding="utf-8") as f:
                                                f.write(
                                                    f"Title: {article.title}\n"
                                                    f"Authors: {', '.join(article.authors)}\n"
                                                    f"Year: {article.year}\n"
                                                    f"Journal: {article.journal}\n"
                                                    f"IF: {article.citation_count}\n"
                                                    f"DOI: {article.doi}\n"
                                                    f"URL: {article.link}\n\n"
                                                    f"Abstract:\n{article.abstract}\n")
                                        except Exception:
                                            pass
                                except Exception:
                                    pass
                            finally:
                                try:
                                    detail_page.close()
                                except Exception:
                                    pass

                        if not detail_ok:
                            # yield card-level data to avoid unnecessary pagination
                            pass

                    yield article
                    articles_found += 1
                    if articles_found >= max_results:
                        break

                if articles_found >= max_results:
                    break

                # ---- Next page (scroll to bottom first to trigger lazy load) ----
                try:
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    time.sleep(1.5)
                except Exception:
                    pass

                next_btn = page.query_selector(
                    'li.ant-pagination-next'
                    ':not(.ant-pagination-disabled)')
                if not next_btn:
                    next_btn = page.query_selector(
                        '.ant-pagination-next:not(.ant-pagination-disabled)')
                if not next_btn:
                    next_btn = page.query_selector(
                        '[class*="pagination"] [class*="next"]'
                        ':not([class*="disabled"])')
                clicked = False
                if next_btn:
                    try:
                        target = (next_btn.query_selector('button')
                                  or next_btn.query_selector('a')
                                  or next_btn)
                        target.click()
                        clicked = True
                        time.sleep(1)
                        page.wait_for_selector(
                            '[class*="resultCard"]',
                            state="visible", timeout=15000)
                    except Exception:
                        pass
                if not clicked:
                    for sel in ['button:has-text("下一页")',
                                 'a:has-text("下一页")',
                                 '[aria-label="Next page"]',
                                 ]:
                        try:
                            b = page.query_selector(sel)
                            if b and b.is_enabled():
                                b.click()
                                clicked = True
                                time.sleep(1)
                                page.wait_for_selector(
                                    '[class*="resultCard"]',
                                    state="visible", timeout=15000)
                                break
                        except Exception:
                            continue
                if not clicked:
                    break

            page.close()

        except Exception as e:
            try:
                page.close()
            except Exception:
                pass
            raise RuntimeError(f"X-Mol search error: {e}")

    # -- Card-level extraction (search results page) --

    def _extract_from_card(self, card):
        article = Article()
        try:
            title_el = card.query_selector('[class*="cardTitle"]')
            if title_el:
                article.title = _safe_inner_text(title_el)
            if not article.title:
                return None

            authors_el = card.query_selector('[class*="cardAuthors"]')
            if authors_el:
                text = _safe_inner_text(authors_el)
                article.authors = [a.strip() for a in text.split(",")
                                   if a.strip()]

            meta_el = card.query_selector('[class*="cardMeta"]')
            if meta_el:
                meta_text = _safe_inner_text(meta_el)

                jel = meta_el.query_selector('[class*="journalLink"]')
                if jel:
                    article.journal = _safe_inner_text(jel)

                m = re.search(r'IF\s*([\d.]+)', meta_text)
                if m:
                    try:
                        article.citation_count = float(m.group(1))
                    except ValueError:
                        pass

                m = re.search(r'Pub Date\s*:\s*(\d{4})', meta_text)
                if m:
                    article.year = m.group(1)
                    article.publication_date = m.group(0)

                m = re.search(r'DOI\s*:\s*(10\.\S+)', meta_text)
                if m:
                    article.doi = m.group(1).rstrip(".,;")
                    article.link = f"https://doi.org/{article.doi}"

            content_el = card.query_selector('[class*="cardContent"]')
            if content_el:
                article.abstract = _safe_inner_text(content_el)

            return article
        except Exception:
            return None


# ---- Unified Search ----

def search_all(keyword_groups, year_from, year_to, max_results,
               auth_dir, search_scope="title_abstract",
               authors="", affiliation="", journal="",
               if_from=None, if_to=None,
               html_dir=None,
               progress_callback=None, stop_flag=None,
               headless=False, channel="msedge",
               detail_timeout=10, skip_year=False):
    auth_file = os.path.join(auth_dir, "xmol_auth", "auth.json")
    scraper = XMolScraper(auth_file, headless=headless, channel=channel,
                          html_dir=html_dir,
                          detail_timeout=detail_timeout)
    all_articles = []
    try:
        for article in scraper.search(
            keyword_groups=keyword_groups,
            year_from=year_from,
            year_to=year_to,
            max_results=max_results,
            search_scope=search_scope,
            authors=authors,
            affiliation=affiliation,
            journal=journal,
            if_from=if_from,
            if_to=if_to,
            skip_year=skip_year,
            progress_callback=progress_callback,
            stop_flag=stop_flag,
        ):
            all_articles.append(article)
    except Exception as e:
        if progress_callback:
            progress_callback("X-Mol", len(all_articles),
                              max_results, stage="error",
                              error=str(e))
    finally:
        scraper.dispose()

    if progress_callback:
        progress_callback("X-Mol", 0, 0, stage="dedup")
    unique = deduplicate_articles(all_articles)
    unique.sort(key=lambda a: a.citation_count, reverse=True)
    return unique
