import pandas as pd
from datetime import datetime, timedelta
import logging
from typing import List, Dict, Any
from scrapers.devpost_scraper import DevpostScraper
from scrapers.mlh_scraper import MLHScraper
from scrapers.eventbrite_scraper import EventbriteScraper

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataManager:
    """Manages hackathon data collection and processing"""

    def __init__(self):
        self.scrapers = {
            'devpost': DevpostScraper(),
            'mlh': MLHScraper(),
            'eventbrite': EventbriteScraper()
        }
        self.cache_duration = timedelta(hours=1)  # Cache for 1 hour
        self.last_cache_time = None
        self.cached_data = []

    def scrape_all_sources(self) -> List[Dict[str, Any]]:
        """Scrape hackathons from all configured sources"""
        all_hackathons = []

        for source_name, scraper in self.scrapers.items():
            try:
                logger.info(f"Scraping {source_name}...")
                hackathons = scraper.scrape_hackathons()

                # Add source information
                for hackathon in hackathons:
                    hackathon['source'] = source_name
                    hackathon['scraped_at'] = datetime.now()

                all_hackathons.extend(hackathons)
                logger.info(f"Found {len(hackathons)} hackathons from {source_name}")

            except Exception as e:
                logger.error(f"Error scraping {source_name}: {str(e)}")
                continue

        # Process and clean data
        processed_hackathons = self.process_hackathons(all_hackathons)

        # Update cache
        self.cached_data = processed_hackathons
        self.last_cache_time = datetime.now()

        return processed_hackathons

    def get_cached_data(self) -> List[Dict[str, Any]]:
        """Get cached data if still valid"""
        if (self.last_cache_time and
                datetime.now() - self.last_cache_time < self.cache_duration):
            return self.cached_data
        return []

    def process_hackathons(self, hackathons: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process and standardize hackathon data"""
        processed = []
        seen_urls = set()  # Remove duplicates based on URL

        for hackathon in hackathons:
            try:
                # Skip duplicates
                url = hackathon.get('url', '')
                if url in seen_urls:
                    continue
                seen_urls.add(url)

                # Standardize date formats
                hackathon = self.standardize_dates(hackathon)

                # Determine status
                hackathon['status'] = self.determine_status(hackathon)

                # Clean and validate required fields
                if self.validate_hackathon(hackathon):
                    processed.append(hackathon)

            except Exception as e:
                logger.error(f"Error processing hackathon: {str(e)}")
                continue

        return processed

    def standardize_dates(self, hackathon: Dict[str, Any]) -> Dict[str, Any]:
        """Standardize date formats"""
        date_fields = ['start_date', 'end_date', 'registration_deadline']

        for field in date_fields:
            if field in hackathon and hackathon[field]:
                try:
                    if isinstance(hackathon[field], str):
                        # Try to parse various date formats
                        hackathon[field] = pd.to_datetime(hackathon[field]).date()
                    elif isinstance(hackathon[field], datetime):
                        hackathon[field] = hackathon[field].date()
                except:
                    hackathon[field] = None

        return hackathon

    def determine_status(self, hackathon: Dict[str, Any]) -> str:
        """Determine hackathon status based on dates"""
        today = datetime.now().date()
        start_date = hackathon.get('start_date')
        end_date = hackathon.get('end_date')
        reg_deadline = hackathon.get('registration_deadline')

        if not start_date:
            return 'unknown'

        if end_date and today > end_date:
            return 'ended'
        elif start_date <= today <= (end_date or start_date):
            return 'ongoing'
        elif today < start_date:
            # Check if registration is still open
            if reg_deadline and today > reg_deadline:
                hackathon['registration_open'] = False
            else:
                hackathon['registration_open'] = True
            return 'upcoming'
        else:
            return 'ended'

    def validate_hackathon(self, hackathon: Dict[str, Any]) -> bool:
        """Validate that hackathon has required fields"""
        required_fields = ['name', 'url']

        for field in required_fields:
            if not hackathon.get(field):
                return False

        # Ensure numeric fields are properly formatted
        if 'prize_amount' in hackathon:
            try:
                hackathon['prize_amount'] = float(hackathon['prize_amount'] or 0)
            except:
                hackathon['prize_amount'] = 0

        return True

    def get_statistics(self, hackathons: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get statistics about the hackathon data"""
        if not hackathons:
            return {}

        df = pd.DataFrame(hackathons)

        stats = {
            'total_count': len(hackathons),
            'by_source': df['source'].value_counts().to_dict(),
            'by_status': df['status'].value_counts().to_dict(),
            'avg_prize': df['prize_amount'].mean(),
            'total_prize_pool': df['prize_amount'].sum(),
            'upcoming_count': len(df[df['status'] == 'upcoming']),
            'ongoing_count': len(df[df['status'] == 'ongoing'])
        }

        return stats
