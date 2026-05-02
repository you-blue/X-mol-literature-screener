X-Mol Literature Screener
==========================

A browser-automated academic literature search tool for X-Mol (x-mol.com).
Automatically searches and extracts paper details (title, authors, journal, IF,
DOI, abstract, Chinese abstract) and saves them as Markdown files.

This is a desktop GUI tool powered by Playwright browser automation. It supports
advanced multi-criteria search (multiple keyword groups, authors, affiliation,
journal, IF range, year range), opens each paper's detail page to extract full
metadata, and saves everything as organized Markdown files. Chinese keywords are
automatically translated to English before searching. Features include
deduplication, auto-split output (50 articles per file), and a bilingual
interface — designed for batch literature screening before systematic review.


Table of Contents
-----------------
1. Requirements
2. Installation
3. Usage
4. GUI Features
5. File Structure
6. FAQ


1. Requirements
---------------

System Requirements:
  - Windows 10/11 (Windows only)
  - Python 3.8+ (recommended 3.10+)
  - Microsoft Edge or Google Chrome

Python Packages:
  - playwright         Browser automation core library
  - translators        Optional — Chinese keyword translation (YouDao backend)

Built-in (Python standard library, no installation needed):
  - tkinter            GUI framework
  - threading         Background search thread
  - os, sys, shutil   File path and directory operations
  - json              Settings and cache I/O
  - re                Regular expressions
  - datetime          Timestamps
  - collections       OrderedDict for deduplication


2. Installation
---------------

Step 1: Install Python packages

    pip install playwright translators

Step 2: Install Playwright browser driver

    python -m playwright install chromium

    Note: Chromium driver is required even if using MS Edge.
    Select your preferred browser in the GUI or via settings.json.

Verify installation:

    python -c "from playwright.sync_api import sync_playwright; print('OK')"

If no error is shown, the installation is complete.


3. Usage
--------

Run directly:

    python main.py

Or:

    pythonw main.py           (no terminal window)

First-time workflow:
  1. Launch the program, then click [Login to X-Mol]
  2. Log in manually in the browser window (phone/email/WeChat)
  3. Return to the app window and click [Confirm]
  4. Fill in search criteria (keywords, authors, affiliation, journal, IF, year, etc.)
  5. Click [Search]
  6. The program automatically searches and extracts details for each paper
  7. Markdown files are generated and the save directory opens automatically


4. GUI Features
---------------

[Login Panel]
  Login to X-Mol       — Opens browser for manual login
  Clear Login State    — Clears saved login cookies

[Search Parameters]
  Search Scope         — "Title & Abstract" or "Title Only"
  Keywords             — Multiple keyword groups supported (click + to add); each group searched as a phrase
  Authors              — Enter author name(s), comma separated
  Affiliation          — Enter institution name in English
  Journal              — Enter journal name in English
  IF Range             — Impact factor range (e.g., 10 to 20; 0 means no limit)
  Detail Timeout       — Max wait time per detail page in seconds (default 10)
  Hide Browser         — Run browser in headless mode (no visible window)
  Browser Channel      — Choose Microsoft Edge or Google Chrome
  Publication Year     — Start year - End year
  Skip Year Input      — Skip filling year fields in search form
  Max Results          — 0 = unlimited
  Save Path            — Output directory for Markdown files

[Control Buttons]
  Search               — Start searching
  Stop                 — Stop searching (finishes current paper extraction)
  Export Selected      — Export selected tree items as standalone Markdown

[Status Display]
  Real-time stage updates: current page, card progress, detail extraction status, elapsed timer

[Results Preview]
  Table view of found articles (title, authors, year, journal, IF, DOI)
  Double-click to view full abstract


5. File Structure
-----------------

  X-mol literature find/
    main.py           Main GUI entry point
    scraper.py        Browser automation — search & detail extraction
    config.py         Configuration management & i18n (Chinese/English)
    translator.py     Chinese-to-English keyword translation (YouDao)
    writer.py         Markdown file output
    .gitignore        Git ignore rules
    README.txt        Documentation (Chinese)
    README_EN.txt     Documentation (English)

  User data (no personal paths — safe for open source):
    C:\Users\Public\.xmol-screener\
      settings.json           Persistent user settings
      translation_cache.json  Translation cache
      auth/                   Browser login state (cookies, local storage)

  Runtime temporary files:
    detail_pages_html/        Per-article HTML/TXT cache (auto-deleted after search)

  Output files:

    keyword1_keyword2_keyword3_20250101_120000.md
    Format: Markdown with search metadata, table of contents, per-article details
            (title, authors, journal, IF, DOI, abstract, Chinese abstract)
    Max 50 articles per file; auto-split into parts (_part01, _part02...) if needed


6. FAQ
------

Q: The browser flashes and closes during search.
A: Check that you are logged into X-Mol. Search is interrupted if not logged in.

Q: Search returns 0 results.
A: Possible causes: (1) not logged in; (2) keywords are too restrictive;
   (3) X-Mol's website structure has changed.
   Try searching manually in the browser first.

Q: Cannot extract detail page information.
A: Try increasing the "Detail Timeout" (default 10s). If your connection is slow,
   set it to 15-20 seconds.

Q: Playwright is not installed?
A: Run: pip install playwright && python -m playwright install chromium

Q: Cannot find Edge or open the browser?
A: Make sure Microsoft Edge is installed. To use Chrome, switch the browser
   channel in the GUI combobox, then run: python -m playwright install chromium

Q: Where is the login state saved?
A: All user data is stored under C:\Users\Public\.xmol-screener\,
   which contains no personal file paths — safe for open source publishing.

Q: Keyboard shortcuts?
A: No custom shortcuts. Use Tab to navigate controls, Space to toggle checkboxes.
