"""
Literature Screener - Markdown Writer
文献初筛工具 - Markdown 文件输出模块

Saves articles to markdown files, max 50 articles per file.
"""

import os
import re
from datetime import datetime


def sanitize_filename(name):
    """Remove characters invalid in filenames."""
    return re.sub(r'[<>:"/\\|?*]', '_', name)


def escape_md(text):
    """Escape special markdown characters in text."""
    if not text:
        return ""
    return text.replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def write_articles_to_markdown(articles, save_dir, keywords, year_from, year_to,
                                sources, lang="zh", articles_per_file=50):
    """
    Write articles to one or more markdown files.

    Args:
        articles: List of Article objects
        save_dir: Directory to save files
        keywords: List of keyword strings
        year_from, year_to: Year range
        sources: Dict of source_name -> bool
        lang: Language code for headings
        articles_per_file: Max articles per file (default 50)

    Returns:
        List of file paths created
    """
    os.makedirs(save_dir, exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    date_stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    keyword_str = ", ".join(keywords)
    active_sources = [k for k, v in sources.items() if v]
    sources_str = ", ".join(active_sources)

    if lang == "zh":
        headings = {
            "title": "文献初筛结果",
            "meta": "检索信息",
            "keywords": "检索关键词",
            "year_range": "年份范围",
            "search_date": "检索日期",
            "data_sources": "数据源",
            "total": "文献总数",
            "file_info": "文件信息",
            "article_num": "文献",
            "toc": "目录",
            "header_authors": "作者",
            "header_year": "年份",
            "header_journal": "期刊",
            "header_citations": "IF",
            "header_doi": "DOI",
            "header_keywords_section": "关键词",
            "abstract": "摘要",
        }
    else:
        headings = {
            "title": "Literature Screening Results",
            "meta": "Search Information",
            "keywords": "Keywords",
            "year_range": "Year Range",
            "search_date": "Search Date",
            "data_sources": "Data Sources",
            "total": "Total Articles",
            "file_info": "File",
            "article_num": "Article",
            "toc": "Table of Contents",
            "header_authors": "Authors",
            "header_year": "Year",
            "header_journal": "Journal",
            "header_citations": "IF",
            "header_doi": "DOI",
            "header_keywords_section": "Keywords",
            "abstract": "Abstract",
        }

    created_files = []
    total = len(articles)
    file_count = (total + articles_per_file - 1) // articles_per_file
    prefix = sanitize_filename(
        "_".join(keywords[:3])[:80] + f"_{date_stamp}")

    for file_idx in range(file_count):
        start = file_idx * articles_per_file
        end = min(start + articles_per_file, total)
        chunk = articles[start:end]

        if file_count > 1:
            filename = f"{prefix}_part{file_idx + 1:02d}.md"
        else:
            filename = f"{prefix}.md"
        filepath = os.path.join(save_dir, filename)

        lines = []
        lines.append(f"# {headings['title']}")
        lines.append("")
        lines.append(f"## {headings['meta']}")
        lines.append("")
        lines.append(f"| | |")
        lines.append(f"|---|---|")
        lines.append(f"| **{headings['keywords']}** | {escape_md(keyword_str)} |")
        lines.append(f"| **{headings['year_range']}** | {year_from} - {year_to} |")
        lines.append(f"| **{headings['search_date']}** | {now} |")
        lines.append(f"| **{headings['data_sources']}** | {sources_str} |")
        lines.append(f"| **{headings['total']}** | {total} |")
        if file_count > 1:
            lines.append(f"| **{headings['file_info']}** | {file_idx + 1}/{file_count} ({start + 1}-{end}) |")
        lines.append("")
        lines.append("---")
        lines.append("")

        # Table of Contents
        lines.append(f"## {headings['toc']}")
        lines.append("")
        for i, article in enumerate(chunk, start=start + 1):
            title_short = escape_md(article.title[:80])
            if len(article.title) > 80:
                title_short += "..."
            lines.append(f"{i}. [{title_short}](#article-{i})")
        lines.append("")
        lines.append("---")
        lines.append("")

        # Articles
        for i, article in enumerate(chunk, start=start + 1):
            lines.append(f"## {headings['article_num']} {i} {{#article-{i}}}")
            lines.append("")
            lines.append(f"### {escape_md(article.title)}")
            lines.append("")

            # Info table
            lines.append("| | |")
            lines.append("|---|---|")
            authors_str = escape_md(", ".join(article.authors[:10]))
            if len(article.authors) > 10:
                authors_str += f" et al. (+{len(article.authors) - 10})"
            lines.append(f"| **{headings['header_authors']}** | {authors_str} |")
            lines.append(f"| **{headings['header_year']}** | {article.year} |")
            lines.append(f"| **{headings['header_journal']}** | {escape_md(article.journal)} |")
            lines.append(f"| **{headings['header_citations']}** | {article.citation_count} |")
            if article.doi:
                lines.append(f"| **{headings['header_doi']}** | [{article.doi}](https://doi.org/{article.doi}) |")
            if article.keywords:
                lines.append(f"| **{headings['header_keywords_section']}** | {escape_md(', '.join(article.keywords))} |")
            if article.link:
                lines.append(f"| **URL** | [{article.link}]({article.link}) |")
            if article.source:
                lines.append(f"| **Source** | {article.source} |")
            lines.append("")

            # Abstract
            if article.abstract:
                lines.append(f"### {headings['abstract']}")
                lines.append("")
                lines.append(article.abstract)
                lines.append("")

            lines.append("---")
            lines.append("")

        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        created_files.append(filepath)

    return created_files
