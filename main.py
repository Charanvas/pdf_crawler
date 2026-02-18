"""Main entry point for the scraper"""

import asyncio
from scraper import NRSCScraper

def main():
    """Main function"""
    print("=" * 60)
    print("NRSC Website PDF Scraper")
    print("=" * 60)
    print(f"Starting URL: {NRSCScraper().urls_to_visit[0][0]}")
    print(f"Allowed Domain: https://www.nrsc.gov.in")
    print("=" * 60)
    
    scraper = NRSCScraper()
    asyncio.run(scraper.start())
    
    print("\n" + "=" * 60)
    print("Scraping Complete!")
    print(f"Check 'downloads/' for PDF files")
    print(f"Check 'metadata/pdf_metadata.json' for metadata")
    print("=" * 60)

if __name__ == "__main__":
    main()