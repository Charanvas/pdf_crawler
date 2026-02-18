"""Configuration settings for NRSC scraper"""

# Base configuration
BASE_URL = "https://www.nrsc.gov.in"
ALLOWED_DOMAIN = "https://www.nrsc.gov.in"
START_URL = "https://www.nrsc.gov.in/nrscnew/index.php"

# Directory settings
DOWNLOAD_DIR = "downloads"
METADATA_DIR = "metadata"
METADATA_FILE = "pdf_metadata.json"

# Scraping settings
MAX_CONCURRENT_DOWNLOADS = 5
PAGE_TIMEOUT = 60000  # 60 seconds
NAVIGATION_TIMEOUT = 30000  # 30 seconds
MAX_RETRIES = 3
RETRY_DELAY = 2  # seconds

# Crawler settings
MAX_DEPTH = 10  # Maximum depth to crawl
DELAY_BETWEEN_REQUESTS = 1  # seconds
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

# Logging
LOG_LEVEL = "INFO"
LOG_FILE = "scraper.log"