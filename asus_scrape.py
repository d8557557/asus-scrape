"""
ASUS 筆電商品圖抓取 + 長圖分割 主程式

Usage:
    python asus_scrape.py <型號> [--output <目錄>]

Examples:
    python asus_scrape.py X1504VA-0591C120U
    python asus_scrape.py DHABAQ-A900K4SHH --output ./my_pics
"""
import os, sys, re, argparse, time, urllib.parse
from split_infographic import split_infographic


# ── Helpers ──

def download_image(url, save_path):
    """Download single image with retry logic."""
    import requests
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=15, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) "
                              "Chrome/120.0.0.0 Safari/537.36"
            })
            if r.status_code == 200:
                with open(save_path, "wb") as f:
                    f.write(r.content)
                return True
        except Exception:
            if attempt < 2:
                time.sleep(2)
    return False


def sanitize_filename(name):
    return re.sub(r'[<>:"/\\|?*]', "_", name)


def is_valid_image(kb, w, h):
    """Filter out logos, icons, tracking pixels."""
    if kb < 5: return False
    if w < 100 or h < 100: return False
    if w > 1000 and h > 1000 and kb < 20: return False  # tiny but large = blank
    return True


# ── Sinya scraper ──

def scrape_sinya(model, output_dir):
    """Search sinya.com.tw for the model and download images."""
    from playwright.sync_api import sync_playwright
    count = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        try:
            query = urllib.parse.quote(f"site:sinya.com.tw {model}")
            page.goto(f"https://www.google.com/search?q={query}", timeout=15000)
            time.sleep(2)
            links = page.eval_on_selector_all("a[href*='sinya.com.tw']",
                                              "els => els.map(e => e.href)")
            prod_url = None
            for link in links:
                if "/prod/" in link or "/product/" in link:
                    prod_url = link
                    break
            if not prod_url:
                print("  Sinya: no product page found")
                browser.close()
                return 0

            page.goto(prod_url, timeout=15000)
            time.sleep(2)
            # Find large product images
            imgs = page.eval_on_selector_all(
                "img[src*='sinya'], img[src*='cloudfront'], img.main-photo, "
                ".product-detail img, .prod-gallery img",
                "els => els.map(e => ({src: e.src, w: e.naturalWidth, h: e.naturalHeight}))"
            )
            for img_info in imgs:
                src = img_info["src"]
                if not src or src.startswith("data:"):
                    continue
                ext = os.path.splitext(urllib.parse.urlparse(src).path)[1] or ".jpg"
                fname = f"prod_{sanitize_filename(os.path.basename(src))}"
                if not fname.endswith(ext):
                    fname += ext
                save_as = os.path.join(output_dir, fname)
                if download_image(src, save_as):
                    kb = os.path.getsize(save_as) / 1024
                    try:
                        from PIL import Image
                        im = Image.open(save_as)
                        w2, h2 = im.size
                        if is_valid_image(kb, w2, h2):
                            count += 1
                            print(f"    [{count}] {fname} ({w2}x{h2}, {kb:.0f} KB)")
                        else:
                            os.remove(save_as)
                    except Exception:
                        if kb < 5:
                            os.remove(save_as)
                        else:
                            count += 1
            browser.close()
        except Exception as e:
            print(f"  Sinya error: {e}")
            browser.close()
            return 0
    return count


# ── PChome scraper ──

def scrape_pchome(model, output_dir):
    """Search PChome 24h for the model and download images."""
    from playwright.sync_api import sync_playwright
    count = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.set_viewport_size({"width": 1280, "height": 720})
        try:
            query = urllib.parse.quote(model)
            page.goto(f"https://ecshweb.pchome.com.tw/search/v3.3/?q={query}",
                      timeout=15000)
            time.sleep(3)

            # Try to find a product link and click it
            prod_link = page.query_selector("a[href*='prod']")
            if not prod_link:
                prod_link = page.query_selector("a[href*='.pchome.com.tw/prod/']")
            if prod_link:
                prod_href = prod_link.get_attribute("href")
                if not prod_href.startswith("http"):
                    prod_href = "https:" + prod_href if prod_href.startswith("//") else \
                                "https://24h.pchome.com.tw" + prod_href
                page.goto(prod_href, timeout=15000)
                time.sleep(3)

            # Scroll to trigger lazy images
            for _ in range(5):
                page.evaluate("window.scrollBy(0, 600)")
                time.sleep(1)

            # Collect images from PChome CDN
            imgs = page.eval_on_selector_all(
                "img[src*='pchome.com.tw'], img[src*='img.pchome'], "
                ".swiper-slide img, .product-img img, [class*='pic'] img",
                "els => els.map(e => ({src: e.src || e.getAttribute('data-src'), "
                "w: e.naturalWidth, h: e.naturalHeight}))"
            )

            seen = set()
            for img_info in imgs:
                src = img_info["src"]
                if not src or src.startswith("data:") or src in seen:
                    continue
                seen.add(src)
                if "pchome.com.tw/prod" not in src and "pchome.com.tw" not in src:
                    continue
                ext = os.path.splitext(urllib.parse.urlparse(src).path)[1] or ".jpg"
                if ext not in (".jpg", ".jpeg", ".png", ".webp"):
                    continue
                fname = f"pchome_{sanitize_filename(os.path.basename(src))}"
                if not fname.endswith(ext):
                    fname += ext
                save_as = os.path.join(output_dir, fname)
                if download_image(src, save_as):
                    kb = os.path.getsize(save_as) / 1024
                    try:
                        from PIL import Image
                        im = Image.open(save_as)
                        w2, h2 = im.size
                        if is_valid_image(kb, w2, h2):
                            count += 1
                            print(f"    [{count}] {fname} ({w2}x{h2}, {kb:.0f} KB)")
                        else:
                            os.remove(save_as)
                    except Exception:
                        if kb < 5:
                            os.remove(save_as)
                        else:
                            count += 1
                time.sleep(1.5)  # Avoid 429

            browser.close()
        except Exception as e:
            print(f"  PChome error: {e}")
            browser.close()
            return 0
    return count


# ── Image split detection ──

def find_and_split_long_images(output_dir):
    """Scan directory for long infographics and split them."""
    from PIL import Image
    for f in os.listdir(output_dir):
        if not f.lower().endswith((".png", ".jpg", ".jpeg")):
            continue
        fpath = os.path.join(output_dir, f)
        size_kb = os.path.getsize(fpath) / 1024
        if size_kb < 500:
            continue
        try:
            im = Image.open(fpath)
            w, h = im.size
            aspect = h / w
            if w < 1200 and aspect > 2.0:
                print(f"\n  Found long image: {f} ({w}x{h}, {size_kb/1024:.1f} MB)")
                split_infographic(fpath, output_dir)
                # Optionally archive original
                archived = fpath + ".original"
                os.rename(fpath, archived)
                print(f"  Original archived as: {archived}")
        except Exception:
            continue


# ── Main ──

def main():
    parser = argparse.ArgumentParser(description="ASUS 筆電商品圖抓取 + 長圖分割")
    parser.add_argument("model", help="型號（如 X1504VA-0591C120U）")
    parser.add_argument("--output", "-o", help="輸出目錄（預設為 ./<型號>/）")
    args = parser.parse_args()

    model = args.model
    output_dir = args.output or os.path.join(os.getcwd(), model)
    os.makedirs(output_dir, exist_ok=True)

    print(f"ASUS Scrape: {model}")
    print(f"Output: {output_dir}")
    print()

    total = 0

    # Source 1: Sinya
    print("[1/3] Searching Sinya...")
    n = scrape_sinya(model, output_dir)
    total += n
    print(f"  → {n} images from Sinya\n")

    # Source 2: PChome
    print("[2/3] Searching PChome 24h...")
    n = scrape_pchome(model, output_dir)
    total += n
    print(f"  → {n} images from PChome\n")

    print(f"Total: {total} images downloaded to {output_dir}")

    # Split long images
    print("\n[3/3] Checking for long infographics...")
    find_and_split_long_images(output_dir)

    print(f"\nDone. Files in: {output_dir}")


if __name__ == "__main__":
    main()
