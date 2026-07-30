# ASUS Laptop Image Scraper & Infographic Splitter

An [OpenCode](https://opencode.ai) skill for downloading ASUS laptop product images from e‑commerce sites and splitting tall infographics into square‑ish pieces.

## Features

- **Multi‑source scraping**: Sinya、PChome 24h
- **Smart filtering**: removes logos, icons, tracking pixels
- **Infographic splitter**: two‑tier blank‑row detection algorithm that cuts a long product infographic (e.g. 998×27487) into segments with aspect ratio 0.4–1.3
- **Standalone splitter**: the `split_infographic.py` module can be used independently

## Files

| File | Purpose |
|------|---------|
| `SKILL.md` | OpenCode skill definition and workflow documentation |
| `asus_scrape.py` | Main orchestrator — search, download, and split |
| `split_infographic.py` | Reusable infographic splitting engine |

## Requirements

```powershell
pip install pillow numpy playwright
playwright install chromium
```

## Usage

### As an OpenCode skill (recommended)

Say **「抓華碩圖 <型號>」** or **「asus-scrape <型號>」** and the AI handles everything.

### Standalone

```powershell
# Split an existing long infographic
python split_infographic.py "path\to\infographic.png"

# Full pipeline (requires Playwright)
python asus_scrape.py X1504VA-0591C120U --output ./my_pics
```

## Split Algorithm

The splitter uses a two‑tier approach:

1. **Strict threshold (230)**: detect clean gaps ≥25px for initial passes
2. **Loose threshold (200)**: detect subtle separators ≥15px within dense content blocks
3. Merge pieces <350px with neighbors
4. Target segment height: 500–1200px (aspect 0.5–1.2 for 998px‑wide images)

## License

MIT
