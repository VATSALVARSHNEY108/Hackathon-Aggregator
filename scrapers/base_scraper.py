from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import requests
from bs4 import BeautifulSoup
import time
import random
from utils import safe_request, clean_text, validate_url


class BaseScraper(ABC):
    """Base class for all hackathon scrapers"""

    def __init__(self, base_url: str, name: str):
        self.base_url = base_url
        self.name = name
        self.session = requests.Session()
        self.delay_range = (0.1, 0.5)  # Reduced delay between requests # Random delay between requests

        # Common headers
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }

    def get_page(self, url: str) -> Optional[BeautifulSoup]:
        """Get and parse a web page"""
        try:
            response = safe_request(url, headers=self.headers)
            if response and response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                return soup
            return None
        except Exception as e:
            print(f"Error fetching {url}: {str(e)}")
            return None

    def add_delay(self):
        """Add random delay between requests"""
        delay = random.uniform(*self.delay_range)
        time.sleep(delay)

    @abstractmethod
    def scrape_hackathons(self) -> List[Dict[str, Any]]:
        """Scrape hackathons from the platform"""
        pass

    def extract_hackathon_details(self, hackathon_url: str) -> Dict[str, Any]:
        """Extract detailed information from hackathon page"""
        # Default implementation - can be overridden by subclasses
        return {}

    def standardize_hackathon(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Standardize hackathon data format"""
        standardized = {
            'name': clean_text(raw_data.get('name', '')),
            'description': clean_text(raw_data.get('description', '')),
            'url': raw_data.get('url', ''),
            'registration_url': raw_data.get('registration_url', ''),
            'start_date': raw_data.get('start_date'),
            'end_date': raw_data.get('end_date'),
            'registration_deadline': raw_data.get('registration_deadline'),
            'location': clean_text(raw_data.get('location', '')),
            'prize_amount': raw_data.get('prize_amount', 0),
            'prize_description': clean_text(raw_data.get('prize_description', '')),
            'category': raw_data.get('category', ''),
            'type': raw_data.get('type', ''),  # online, offline, hybrid
            'organizer': clean_text(raw_data.get('organizer', '')),
            'participants_count': raw_data.get('participants_count'),
            'status': raw_data.get('status', ''),
            'registration_open': raw_data.get('registration_open', True),
            'difficulty_level': raw_data.get('difficulty_level', ''),
            'tags': raw_data.get('tags', []),
            'image_url': raw_data.get('image_url', ''),
        }

        # Validate URL
        if not validate_url(standardized['url']):
            standardized['url'] = ''

        return standardized
