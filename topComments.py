import asyncio
from playwright.async_api import async_playwright
import csv
from html import escape
import sys
import os
import webbrowser
import re
from datetime import datetime

ARCHIVE_URL = "https://dubnationhq.com/archive"
OUTPUT_CSV = "dubnationhq_top_comments.csv"
OUTPUT_HTML = "dubnationhq_top_comments.html"
DEFAULT_NUM_POSTS = 2
TOP_N_COMMENTS = 20
AUTHOR_FILTER = None

# --- Substack login storage (do not alter archive logic) ---
STATE_PATH = "substack_state.json"
LOGIN_URL = "https://substack.com/sign-in"
# -----------------------------------------------------------


# -------- CLI: number of posts OR a cutoff date (YYYY-MM-DD) --------
cutoff = None
if len(sys.argv) > 1:
    args = sys.argv[1:]
    primary = None
    while args:
        arg = args.pop(0)
        if arg in ("-h", "--help"):
            print(
                "Usage: python topComments.py [--author NAME_SUBSTRING] [N | YYYY-MM-DD]\n\n"
                "Provide an integer to scrape that many latest posts (default: 2),\n"
                "or a cutoff date to scrape posts on/after that date.\n"
                "Use --author to only include comments whose author name contains the substring.\n"
                "Examples:\n"
                "  python topComments.py                        # scrape default number of posts\n"
                "  python topComments.py 5                      # scrape 5 latest posts\n"
                "  python topComments.py 2024-12-01             # scrape posts on/after Dec 1, 2024\n"
                "  python topComments.py --author Curry 5       # scrape 5 posts, only Steph-related authors"
            )
            sys.exit(0)
        elif arg in ("--author", "-a"):
            if not args:
                print("❌ --author requires a value")
                sys.exit(1)
            AUTHOR_FILTER = args.pop(0).strip()
        else:
            if primary is None:
                primary = arg
            else:
                print("❌ Too many positional arguments. Use -h for help.")
                sys.exit(1)

    if primary:
        try:
            NUM_POSTS = int(primary)
        except ValueError:
            try:
                cutoff = datetime.strptime(primary, "%Y-%m-%d")
                NUM_POSTS = None
            except ValueError:
                print("❌ Invalid argument. Use either an integer (number of posts) or a date in YYYY-MM-DD format.")
                sys.exit(1)
    else:
        NUM_POSTS = DEFAULT_NUM_POSTS
else:
    NUM_POSTS = DEFAULT_NUM_POSTS


async def get_latest_post_links(page, count=None, cutoff_date=None):
    print("🔍 Loading archive and collecting post links...")
    await page.goto(ARCHIVE_URL, wait_until="domcontentloaded", timeout=60000)

    links = []
    seen = set()

    for i in range(20):  # max 20 scrolls
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page.wait_for_timeout(1500)

        posts = await page.query_selector_all("a[data-testid='post-preview-title']")
        for p in posts:
            url = await p.get_attribute("href")
            if not url or url in seen:
                continue

            title = await p.inner_text()
            container = await p.evaluate_handle("el => el.closest('div').parentElement")
            time_tag = await container.query_selector("div time[datetime]")

            date_str = "unknown"
            post_date = None
            if time_tag:
                dt_raw = await time_tag.get_attribute("datetime")
                if dt_raw:
                    try:
                        post_date = datetime.fromisoformat(dt_raw.rstrip("Z"))
                        date_str = post_date.strftime("%Y-%m-%d")
                    except:
                        pass

            if cutoff_date and post_date and post_date < cutoff_date:
                return links

            links.append((title, url, date_str))
            seen.add(url)

        print(f"🔄 Scroll {i+1}: {len(links)} posts collected")
        if count and len(links) >= count:
            break

    return links[:count] if count else links


async def load_all_comments(page):
    print("   🔁 Clicking 'Load More' to reveal all comments...")
    max_clicks = 50
    for i in range(max_clicks):
        try:
            button = await page.query_selector('button:has-text("Load More")')
            if button:
                await button.click()
                print(f"   🔘 Clicked Load More ({i+1})")
                await page.wait_for_timeout(1500)
            else:
                print("   ✅ No more 'Load More' button — all comments loaded")
                break
        except Exception as e:
            print(f"   ⚠️ Error clicking Load More ({i+1}): {e}")
            break


_ID_FROM_LINK = re.compile(r"/comment/(\d+)")
_ID_FROM_ANCHOR = re.compile(r"^comment-(\d+)$")

def _clean_body(txt: str) -> str:
    lines = [l for l in (txt or "").splitlines() if l.strip() and "Expand full comment" not in l]
    return "\n".join(lines).strip()

async def _comment_id_from_container(comment_el):
    anchors = await comment_el.query_selector_all('div.comment-anchor')
    for a in anchors:
        aid = await a.get_attribute("id")
        if aid:
            m = _ID_FROM_ANCHOR.match(aid)
            if m:
                return m.group(1)
    perma = await comment_el.query_selector('a[href*="/comment/"]')
    if perma:
        href = await perma.get_attribute("href") or ""
        m = _ID_FROM_LINK.search(href)
        if m:
            return m.group(1)
    return None

async def _parent_id_via_dom_ancestor(comment_el):
    return await comment_el.evaluate("""
    (el) => {
      const RE = /^comment-(\\d+)$/;
      function containerId(node){
        const anchors = node.querySelectorAll('div.comment-anchor');
        for (const a of anchors) {
          const m = RE.exec(a.id || "");
          if (m) return m[1];
        }
        const link = node.querySelector('a[href*="/comment/"]');
        if (link) {
          const m2 = /\\/comment\\/(\\d+)/.exec(link.getAttribute('href') || "");
          if (m2) return m2[1];
        }
        return null;
      }
      let p = el.parentElement;
      while (p) {
        if (p.classList && p.classList.contains('comment')) {
          const pid = containerId(p);
          if (pid) return pid;
        }
        p = p.parentElement;
      }
      return null;
    }
    """)

async def _extract_author(node):
    el = await node.query_selector('a.link-LIBpto[href*="substack.com/profile"]')
    if el:
        name = (await el.inner_text()).strip()
        if name:
            return name
    art = await node.query_selector('[role="article"][aria-label]')
    if art:
        aria = (await art.get_attribute('aria-label')) or ""
        if "Comment by " in aria:
            return aria.split("Comment by ", 1)[1].strip()
    return ""


def _render_comment_li(c, children_map):
    author = escape(c.get("author") or "")
    link = c.get("link") or "#"
    likes = c.get("likes", 0)
    like_link = f'<a href="{link}">{likes} ♡</a>'
    paragraphs = [f"<p>{escape(p.strip())}</p>" for p in (c.get("body") or "").split("\n") if p.strip()]
    body_html = "\n".join(paragraphs)

    html = f'\n  <li><strong>{author}</strong> ({like_link}):\n{body_html}'
    kids = children_map.get(c.get("id")) or []
    if kids:
        html += "\n    <ul>"
        for child in kids:
            html += _render_comment_li(child, children_map)
        html += "\n    </ul>"
    html += "</li>"
    return html


async def extract_comments_from_post(page, title, post_url, date, post_idx, total_posts):
    print(f"\n📄 [{post_idx}/{total_posts}] Visiting post: {title[:60]}...")

    comments_url = post_url.rstrip("/") + "/comments"
    await page.goto(comments_url, wait_until="domcontentloaded", timeout=60000)
    await load_all_comments(page)

    comment_nodes = await page.query_selector_all('div.comment')
    print(f"   🔎 Found {len(comment_nodes)} .comment containers")

    comments = []
    for node in comment_nodes:
        body_el = await node.query_selector('div.comment-body')
        if not body_el:
            continue

        body = _clean_body(await body_el.inner_text())
        like_el = await node.query_selector('div.like-count')
        likes_text = (await like_el.inner_text()) if like_el else ""
        digits = "".join(ch for ch in likes_text if ch.isdigit())
        if not digits and not AUTHOR_FILTER:
            continue
        likes = int(digits) if digits else 0

        author = await _extract_author(node)

        permalink_el = await node.query_selector('a[title][href*="/comment/"]')
        permalink = await permalink_el.get_attribute("href") if permalink_el else ""

        cid = await _comment_id_from_container(node)
        pid = await _parent_id_via_dom_ancestor(node)

        comments.append({
            "author": author,
            "body": body,
            "likes": likes,
            "link": permalink or "",
            "id": str(cid) if cid else None,
            "parent_id": str(pid) if pid else None,
        })

    if AUTHOR_FILTER:
        needle = AUTHOR_FILTER.lower()
        filtered = [c for c in comments if needle in (c.get("author") or "").lower()]
        top_comments = sorted(filtered, key=lambda c: c["likes"], reverse=True)
        print(f"   ✅ Matched {len(top_comments)} comments for author filter '{AUTHOR_FILTER}'")
    else:
        top_comments = sorted(comments, key=lambda c: c["likes"], reverse=True)[:TOP_N_COMMENTS]
        print(f"   ✅ Selected top {len(top_comments)} comments")

    by_id = {c["id"]: c for c in top_comments if c.get("id")}
    children = {cid: [] for cid in by_id.keys()}
    for c in top_comments:
        pid = c.get("parent_id")
        if pid and pid in by_id:
            children[pid].append(c)
    for lst in children.values():
        lst.sort(key=lambda x: x["likes"], reverse=True)

    roots = []
    for c in top_comments:
        pid = c.get("parent_id")
        if not pid or pid not in by_id:
            roots.append(c)
    roots.sort(key=lambda x: x["likes"], reverse=True)

    return {
        "title": title,
        "url": post_url,
        "date": date,
        "roots": roots,
        "children": children,
        "top_comments": top_comments
    }


async def scrape():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        # Use saved Substack login state if available; otherwise prompt once and save it
        if os.path.exists(STATE_PATH):
            context = await browser.new_context(storage_state=STATE_PATH)
        else:
            context = await browser.new_context()
            _login = await context.new_page()
            await _login.goto(LOGIN_URL)
            print('🔑 No saved login. Please complete Substack sign-in in the opened window...')
            # Give time for manual login; adjust if needed
            await _login.wait_for_timeout(45000)
            await context.storage_state(path=STATE_PATH)
            await _login.close()
        page = await context.new_page()

        posts = await get_latest_post_links(page, count=NUM_POSTS, cutoff_date=cutoff)
        print(f"\n🧾 Collecting comments from {len(posts)} posts...\n")

        all_comments = []
        html_blocks = []

        for i, (title, url, date) in enumerate(posts, start=1):
            result = await extract_comments_from_post(page, title, url, date, i, len(posts))
            roots = result["roots"]
            if not roots and not result["top_comments"]:
                continue

            html_block = f'<h2><a href="{url}">{escape(title)}</a> ({escape(date)})</h2>\n<ul>'
            for root in roots:
                html_block += _render_comment_li(root, result["children"])
            html_block += "\n</ul>"
            html_blocks.append(html_block)

            for c in result["top_comments"]:
                all_comments.append([
                    url,
                    title,
                    result["date"],
                    c["author"],
                    c["likes"],
                    c["body"],
                    c["link"]
                ])

        print(f"\n💾 Writing {len(all_comments)} comments to {OUTPUT_CSV}...")
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Post URL", "Title", "Date", "Author", "Likes", "Comment", "Permalink"])
            writer.writerows(all_comments)

        print(f"📝 Writing HTML report to {OUTPUT_HTML}...")
        with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
            f.write("<!DOCTYPE html>\n<html>\n<head><meta charset='UTF-8'></head>\n<body>\n")
            f.write("\n\n".join(html_blocks))
            f.write("\n</body></html>")

        file_path = os.path.abspath(OUTPUT_HTML)
        webbrowser.open(f"file://{file_path}", new=2)
        await context.close()
        await browser.close()
        print("🎉 Done!")


if __name__ == "__main__":
    asyncio.run(scrape())