import shutil
from pathlib import Path
import markdown

ROOT_DIR = Path(__file__).parent
CONTENT_DIR = ROOT_DIR / "content"
STATIC_DIR = ROOT_DIR / "static"
DIST_DIR = ROOT_DIR / "dist"
TEMPLATE_PATH = ROOT_DIR / "template.html"

SECTIONS = ["blog", "projects"]


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Parse simple key: value frontmatter between --- lines."""
    meta = {}
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) == 3:
            raw_meta, body = parts[1], parts[2]
            for line in raw_meta.strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip('"').strip("'")
            return meta, body.strip()
    return meta, text


def render_page(template: str, title: str, content_html: str, root_rel: str, toc_html: str = "") -> str:
    return (
        template.replace("{{title}}", title)
        .replace("{{toc}}", toc_html)
        .replace("{{content}}", content_html)
        .replace("{{root}}", root_rel)
    )


def build():
    # Clean dist/
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True)

    # Copy static assets
    if STATIC_DIR.exists():
        shutil.copytree(STATIC_DIR, DIST_DIR / "static")

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    md = markdown.Markdown(extensions=["fenced_code", "tables", "toc"])

    section_entries = {s: [] for s in SECTIONS}

    for md_file in CONTENT_DIR.rglob("*.md"):
        rel_path = md_file.relative_to(CONTENT_DIR)
        out_path = (DIST_DIR / rel_path).with_suffix(".html")
        out_path.parent.mkdir(parents=True, exist_ok=True)

        raw = md_file.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw)

        md.reset()
        body_html = md.convert(body)
        # Build TOC only if the page has at least 2 headings
        if md.toc_tokens and len(md.toc_tokens) >= 2:
            toc_html = f'<nav class="toc"><strong>Contents</strong>{md.toc}</nav>'
        else:
            toc_html = ""

        title = meta.get("title", rel_path.stem.replace("-", " ").title())
        date = meta.get("date", "")
        summary = meta.get("summary", "")

        # Compute relative root path (e.g. "." or "..") so links work locally & hosted
        depth = len(rel_path.parts) - 1
        root_rel = "." if depth == 0 else "/".join([".."] * depth)

        # Prepend header for blog/project posts
# Prepend header for blog/project posts
        header_html = ""
        if rel_path.parts[0] in SECTIONS:
            words = len(body.split())
            read_min = max(1, round(words / 200))
            meta_parts = [p for p in [date, f"{read_min} min read"] if p]
            date_tag = f'<p class="date">{" · ".join(meta_parts)}</p>'
            header_html = f"<h1>{title}</h1>\n{date_tag}\n"
            section_entries[rel_path.parts[0]].append({
                "title": title,
                "date": date,
                "summary": summary,
                "href": out_path.name,
            })
            
        full_html = render_page(template, title, header_html + body_html, root_rel, toc_html)
        out_path.write_text(full_html, encoding="utf-8")
        
    # Copy non-Markdown assets (images, PDFs, GIFs) preserving folder structure
    for asset in CONTENT_DIR.rglob("*"):
        if asset.is_file() and asset.suffix.lower() != ".md":
            rel_path = asset.relative_to(CONTENT_DIR)
            dest = DIST_DIR / rel_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(asset, dest)

    # Generate index pages for each section
    for section, items in section_entries.items():
        items.sort(key=lambda x: x["date"], reverse=True)
        list_html = [f"<h1>{section.title()}</h1>", '<ul class="post-list">']
        for item in items:
            date_span = f'<span class="date">{item["date"]}</span> — ' if item["date"] else ""
            summary_p = f'<p class="summary">{item["summary"]}</p>' if item["summary"] else ""
            list_html.append(
                f'<li>{date_span}<a href="{item["href"]}">{item["title"]}</a>{summary_p}</li>'
            )
        list_html.append("</ul>")

        sec_dir = DIST_DIR / section
        sec_dir.mkdir(parents=True, exist_ok=True)
        index_html = render_page(template, section.title(), "\n".join(list_html), "..")
        (sec_dir / "index.html").write_text(index_html, encoding="utf-8")

    print(f"Build complete! Output written to: {DIST_DIR}")


if __name__ == "__main__":
    build()
