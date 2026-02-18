# NRSC PDF Scraper

Automated web scraper for downloading PDF documents from NRSC (National Remote Sensing Centre) website with metadata extraction.

## Features

- **Async crawling** with Playwright for efficient page navigation
- **Smart PDF detection** and automatic download
- **Metadata extraction** including source page, link text, and context
- **Resume capability** - continues from where it stopped
- **Multi-browser support** - WebKit, Firefox, Chromium
- **Duplicate prevention** - tracks downloaded files
- **Error handling** with retry logic and backup saves
- **Progress logging** to file and console

## Requirements

- Python 3.7+
- See `requirements.txt` for dependencies

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install
```

## Configuration

Edit `config.py` to customize:

```python
START_URL = "https://www.nrsc.gov.in/nrscnew/index.php"
MAX_DEPTH = 10              # Crawl depth
DELAY_BETWEEN_REQUESTS = 1  # Seconds between requests
DOWNLOAD_DIR = "downloads"  # PDF storage location
```

## Usage

### Basic Usage
```bash
python main.py
```

### For Internal Websites

If running on internal/intranet sites:

1. Update `ALLOWED_DOMAIN` in `config.py`:
```python
ALLOWED_DOMAIN = "https://internal.company.com"
START_URL = "https://internal.company.com/documents"
```

2. For authenticated sites, modify `scraper.py` in the `crawl_page` method:
```python
# Basic authentication
await page.goto(url, auth={'username': 'user', 'password': 'pass'})

# Or form-based login
await page.goto('https://internal.site.com/login')
await page.fill('#username', 'your_username')
await page.fill('#password', 'your_password')
await page.click('#login-button')
```

3. For self-signed certificates, add to browser launch:
```python
browser = await p.chromium.launch(
    args=['--ignore-certificate-errors']
)
```

## Output

### Downloaded Files
- Location: `downloads/`
- Naming: Original filename or hash-based for unnamed files
- Duplicates automatically handled with `_1`, `_2` suffixes

### Metadata
- Location: `metadata/pdf_metadata.json`
- Contains:
  - `pdf_url` - Original PDF URL
  - `source_page` - Page where PDF was found
  - `link_text` - Anchor text
  - `context` - Surrounding text (300 chars)
  - `title` - Link title attribute
  - `local_path` - Downloaded file path
  - `download_status` - Success/failure status
  - `file_size` - File size in MB

### Logs
- Location: `scraper.log`
- Real-time progress tracking
- Error details for debugging

## Project Structure

```
pdf/
├── main.py              # Entry point
├── scraper.py           # Core scraper logic
├── config.py            # Configuration settings
├── utils.py             # Helper functions
├── requirements.txt     # Dependencies
├── downloads/           # Downloaded PDFs
├── metadata/            # JSON metadata
└── scraper.log          # Execution logs
```

## How It Works

1. **Initialize** - Loads existing metadata to avoid re-downloads
2. **Crawl** - Visits pages breadth-first up to MAX_DEPTH
3. **Extract** - Finds all PDF links with metadata
4. **Download** - Uses aiohttp for reliable downloads
5. **Save** - Stores metadata after each download
6. **Resume** - Can restart without re-downloading

## Error Handling

- **Network errors**: Automatic retry with exponential backoff
- **Browser crashes**: Tries WebKit → Firefox → Chromium
- **Save failures**: Creates timestamped backup files
- **Interrupted runs**: Progress saved, resume on restart

## Performance Tips

- Adjust `DELAY_BETWEEN_REQUESTS` to respect server limits
- Reduce `MAX_DEPTH` for faster targeted scraping
- Use `MAX_CONCURRENT_DOWNLOADS` for parallel downloads (if implemented)

## Troubleshooting

**Browser not found:**
```bash
playwright install
```

**Permission denied:**
```bash
chmod +x main.py
```

**SSL certificate errors (internal sites):**
Add `--ignore-certificate-errors` to browser args

**Memory issues with large sites:**
Reduce `MAX_DEPTH` or process in batches


