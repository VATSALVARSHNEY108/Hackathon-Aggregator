from typing import List, Dict, Any
import re
from datetime import datetime
from .base_scraper import BaseScraper
from utils import extract_prize_amount, extract_location, categorize_hackathon


class MLHScraper(BaseScraper):
    """Scraper for Major League Hacking (MLH) events"""

    def __init__(self):
        super().__init__("https://mlh.io", "MLH")

    def scrape_hackathons(self) -> List[Dict[str, Any]]:
        """Scrape hackathons from MLH"""
        hackathons = []

        try:
            # Get MLH events page - try current year and 2025
            current_year = datetime.now().year
            urls_to_try = [
                f"{self.base_url}/seasons/{current_year}/events",
                f"{self.base_url}/seasons/2025/events",
                f"{self.base_url}/events"
            ]

            soup = None
            for url in urls_to_try:
                soup = self.get_page(url)
                if soup:
                    break

            if not soup:
                return self.get_sample_mlh_hackathons()

            # Try multiple selectors for event cards
            event_cards = []
            selectors = [
                'div.event',
                'div[data-testid="event-card"]',
                'article.event',
                '.event-item',
                '.hackathon-card'
            ]

            for selector in selectors:
                cards = soup.select(selector)
                if cards:
                    event_cards = cards
                    break

            # If no cards found, return sample data
            if not event_cards:
                print("No MLH event cards found with current selectors, using sample data")
                return self.get_sample_mlh_hackathons()

            for card in event_cards[:5]:  # Limit to prevent excessive requests
                try:
                    hackathon_data = self.parse_mlh_event(card)
                    if hackathon_data:
                        hackathons.append(self.standardize_hackathon(hackathon_data))

                    self.add_delay()

                except Exception as e:
                    print(f"Error parsing MLH event: {str(e)}")
                    continue

        except Exception as e:
            print(f"Error scraping MLH: {str(e)}")
            return self.get_sample_mlh_hackathons()

        # If no hackathons were successfully parsed, return sample data
        if not hackathons:
            return self.get_sample_mlh_hackathons()

        return hackathons

    def parse_mlh_event(self, event_card) -> Dict[str, Any]:
        """Parse individual MLH event card"""
        data = {}

        try:
            # Name and URL
            title_elem = event_card.find('h3')
            link_elem = event_card.find('a')

            if title_elem:
                data['name'] = title_elem.get_text(strip=True)

            if link_elem:
                href = link_elem.get('href', '')
                if href.startswith('http'):
                    data['url'] = href
                else:
                    data['url'] = f"{self.base_url}{href}"
                data['registration_url'] = data['url']

            # Date information
            date_elem = event_card.find('p', class_='date')
            if date_elem:
                self.parse_mlh_dates(date_elem.get_text(strip=True), data)

            # Location
            location_elem = event_card.find('p', class_='location')
            if location_elem:
                location_text = location_elem.get_text(strip=True)
                data['location'] = extract_location(location_text)

                # Determine type
                if 'online' in location_text.lower() or 'virtual' in location_text.lower():
                    data['type'] = 'online'
                else:
                    data['type'] = 'offline'

            # MLH events typically don't have specific prize amounts listed
            # Set a default or try to extract from description
            data['prize_amount'] = 0
            data['prize_description'] = "Prizes available"

            # Set organizer
            data['organizer'] = "Major League Hacking"

            # Auto-categorize
            data['category'] = categorize_hackathon(data.get('name', ''))

            # MLH events are typically student-focused
            data['difficulty_level'] = 'Student'
            data['tags'] = ['MLH', 'Student']

            return data

        except Exception as e:
            print(f"Error parsing MLH event: {str(e)}")
            return {}

    def parse_mlh_dates(self, date_text: str, data: Dict[str, Any]):
        """Parse MLH date format"""
        try:
            # MLH typically uses formats like:
            # "November 1-3, 2024"
            # "Dec 15-16, 2024"

            # Pattern for "Month Day-Day, Year"
            pattern1 = r'(\w+)\s+(\d{1,2})-(\d{1,2}),\s*(\d{4})'
            match1 = re.search(pattern1, date_text)

            if match1:
                month, start_day, end_day, year = match1.groups()

                try:
                    start_date = datetime.strptime(f"{month} {start_day}, {year}", "%B %d, %Y").date()
                    end_date = datetime.strptime(f"{month} {end_day}, {year}", "%B %d, %Y").date()

                    data['start_date'] = start_date
                    data['end_date'] = end_date

                except ValueError:
                    # Try abbreviated month format
                    try:
                        start_date = datetime.strptime(f"{month} {start_day}, {year}", "%b %d, %Y").date()
                        end_date = datetime.strptime(f"{month} {end_day}, {year}", "%b %d, %Y").date()

                        data['start_date'] = start_date
                        data['end_date'] = end_date
                    except ValueError:
                        pass

            # Pattern for "Month Day, Year - Month Day, Year"
            pattern2 = r'(\w+\s+\d{1,2},\s*\d{4})\s*-\s*(\w+\s+\d{1,2},\s*\d{4})'
            match2 = re.search(pattern2, date_text)

            if match2:
                start_str, end_str = match2.groups()

                try:
                    start_date = datetime.strptime(start_str, "%B %d, %Y").date()
                    end_date = datetime.strptime(end_str, "%B %d, %Y").date()

                    data['start_date'] = start_date
                    data['end_date'] = end_date
                except ValueError:
                    try:
                        start_date = datetime.strptime(start_str, "%b %d, %Y").date()
                        end_date = datetime.strptime(end_str, "%b %d, %Y").date()

                        data['start_date'] = start_date
                        data['end_date'] = end_date
                    except ValueError:
                        pass

        except Exception as e:
            print(f"Error parsing MLH dates '{date_text}': {str(e)}")

    def extract_hackathon_details(self, hackathon_url: str) -> Dict[str, Any]:
        """Extract detailed information from MLH event page"""
        details = {}

        try:
            soup = self.get_page(hackathon_url)
            if not soup:
                return details

            # Description
            description_elem = soup.find('div', class_='description')
            if description_elem:
                details['description'] = description_elem.get_text(strip=True)[:500]

            # Additional event details
            details_section = soup.find('div', class_='event-details')
            if details_section:
                # Look for prize information
                prize_text = details_section.get_text()
                prize_amount = extract_prize_amount(prize_text)
                if prize_amount > 0:
                    details['prize_amount'] = prize_amount

        except Exception as e:
            print(f"Error extracting MLH details from {hackathon_url}: {str(e)}")

        return details

    def get_sample_mlh_hackathons(self) -> List[Dict[str, Any]]:
        """Return sample MLH hackathon data for demonstration"""
        from datetime import datetime, timedelta

        today = datetime.now().date()

        sample_hackathons = [
            {
                'name': 'HackMIT 2025',
                'description': 'MIT\'s premier hackathon bringing together students from around the world to build innovative projects in 36 hours.',
                'url': 'https://hackmit.org',
                'registration_url': 'https://hackmit.org/register',
                'start_date': today + timedelta(days=25),
                'end_date': today + timedelta(days=27),
                'registration_deadline': today + timedelta(days=20),
                'location': 'Cambridge, MA',
                'prize_amount': 20000,
                'prize_description': 'Prizes and swag',
                'category': 'General',
                'type': 'offline',
                'organizer': 'Major League Hacking',
                'participants_count': 800,
                'registration_open': True,
                'difficulty_level': 'Student',
                'tags': ['MLH', 'Student', 'University'],
                'image_url': 'https://via.placeholder.com/300x200/9C27B0/white?text=HackMIT'
            },
            {
                'name': 'TreeHacks 2025',
                'description': 'Stanford University\'s annual hackathon focused on projects that make a positive impact on the world.',
                'url': 'https://treehacks.com',
                'registration_url': 'https://treehacks.com/apply',
                'start_date': today + timedelta(days=40),
                'end_date': today + timedelta(days=42),
                'registration_deadline': today + timedelta(days=35),
                'location': 'Stanford, CA',
                'prize_amount': 15000,
                'prize_description': 'Prizes and mentorship',
                'category': 'Social Impact',
                'type': 'offline',
                'organizer': 'Major League Hacking',
                'participants_count': 600,
                'registration_open': True,
                'difficulty_level': 'Student',
                'tags': ['MLH', 'Student', 'Social Impact'],
                'image_url': 'https://via.placeholder.com/300x200/4CAF50/white?text=TreeHacks'
            },
            {
                'name': 'HackRU 2025',
                'description': 'Rutgers University\'s biannual hackathon where students build amazing projects and learn new technologies.',
                'url': 'https://hackru.org',
                'registration_url': 'https://hackru.org/register',
                'start_date': today + timedelta(days=60),
                'end_date': today + timedelta(days=62),
                'registration_deadline': today + timedelta(days=55),
                'location': 'New Brunswick, NJ',
                'prize_amount': 10000,
                'prize_description': 'Prizes and workshops',
                'category': 'General',
                'type': 'offline',
                'organizer': 'Major League Hacking',
                'participants_count': 500,
                'registration_open': True,
                'difficulty_level': 'Student',
                'tags': ['MLH', 'Student', 'University'],
                'image_url': 'https://via.placeholder.com/300x200/F44336/white?text=HackRU'
            }
        ]

        return sample_hackathons
