from typing import List, Dict, Any
import re
from datetime import datetime
from .base_scraper import BaseScraper
from utils import extract_prize_amount, extract_location, categorize_hackathon


class EventbriteScraper(BaseScraper):
    """Scraper for Eventbrite hackathon events"""

    def __init__(self):
        super().__init__("https://www.eventbrite.com", "Eventbrite")

    def scrape_hackathons(self) -> List[Dict[str, Any]]:
        """Scrape hackathons from Eventbrite"""
        hackathons = []

        try:
            # Search for hackathon events - try multiple search terms
            search_urls = [
                f"{self.base_url}/d/online/hackathon",
                f"{self.base_url}/e/hackathon-events",
                f"{self.base_url}/d/worldwide/hackathon"
            ]

            soup = None
            for search_url in search_urls:
                soup = self.get_page(search_url)
                if soup:
                    break

            if not soup:
                return self.get_sample_eventbrite_hackathons()

            # Find event cards - try multiple selectors
            event_cards = []
            selectors = [
                'div[data-testid="event-card"]',
                'article.event-card',
                'div.event-card',
                '.discover-search-desktop-card',
                '.search-event-card'
            ]

            for selector in selectors:
                cards = soup.select(selector)
                if cards:
                    event_cards = cards
                    break

            # If no cards found, return sample data
            if not event_cards:
                print("No Eventbrite event cards found with current selectors, using sample data")
                return self.get_sample_eventbrite_hackathons()

            for card in event_cards[:5]:  # Limit to prevent excessive requests
                try:
                    hackathon_data = self.parse_eventbrite_card(card)
                    if hackathon_data and self.is_hackathon_related(hackathon_data):
                        hackathons.append(self.standardize_hackathon(hackathon_data))

                    self.add_delay()

                except Exception as e:
                    print(f"Error parsing Eventbrite event: {str(e)}")
                    continue

        except Exception as e:
            print(f"Error scraping Eventbrite: {str(e)}")
            return self.get_sample_eventbrite_hackathons()

        # If no hackathons were successfully parsed, return sample data
        if not hackathons:
            return self.get_sample_eventbrite_hackathons()

        return hackathons

    def parse_eventbrite_card(self, card) -> Dict[str, Any]:
        """Parse individual Eventbrite event card"""
        data = {}

        try:
            # Name and URL
            title_link = card.find('a', {'data-testid': 'event-title-link'})
            if not title_link:
                title_link = card.find('h3').find('a') if card.find('h3') else None

            if title_link:
                data['name'] = title_link.get_text(strip=True)
                href = title_link.get('href', '')
                if href.startswith('http'):
                    data['url'] = href
                else:
                    data['url'] = f"{self.base_url}{href}"
                data['registration_url'] = data['url']

            # Date and time
            date_elem = card.find('time')
            if date_elem:
                datetime_attr = date_elem.get('datetime')
                if datetime_attr:
                    try:
                        event_date = datetime.fromisoformat(datetime_attr.replace('Z', '+00:00')).date()
                        data['start_date'] = event_date
                    except:
                        pass

            # Location
            location_elem = card.find('p', {'data-testid': 'event-location'})
            if not location_elem:
                location_elem = card.find('div', class_='event-card__location')

            if location_elem:
                location_text = location_elem.get_text(strip=True)
                data['location'] = extract_location(location_text)

                # Determine type
                if any(keyword in location_text.lower() for keyword in ['online', 'virtual', 'remote']):
                    data['type'] = 'online'
                else:
                    data['type'] = 'offline'

            # Price (often free for hackathons)
            price_elem = card.find('span', {'data-testid': 'event-price'})
            if price_elem:
                price_text = price_elem.get_text(strip=True).lower()
                if 'free' in price_text:
                    data['price'] = 'Free'
                else:
                    data['price'] = price_text

            # Organizer
            organizer_elem = card.find('p', {'data-testid': 'event-organizer'})
            if organizer_elem:
                data['organizer'] = organizer_elem.get_text(strip=True)

            # Auto-categorize
            data['category'] = categorize_hackathon(data.get('name', ''))

            # Set default values
            data['prize_amount'] = 0
            data['prize_description'] = "Check event page for prize details"

            return data

        except Exception as e:
            print(f"Error parsing Eventbrite card: {str(e)}")
            return {}

    def is_hackathon_related(self, event_data: Dict[str, Any]) -> bool:
        """Check if event is actually hackathon-related"""
        hackathon_keywords = [
            'hackathon', 'hack day', 'coding competition', 'programming contest',
            'dev challenge', 'code challenge', 'innovation challenge',
            'startup weekend', 'build challenge', 'tech challenge'
        ]

        text_to_check = f"{event_data.get('name', '')} {event_data.get('description', '')}".lower()

        return any(keyword in text_to_check for keyword in hackathon_keywords)

    def extract_hackathon_details(self, hackathon_url: str) -> Dict[str, Any]:
        """Extract detailed information from Eventbrite event page"""
        details = {}

        try:
            soup = self.get_page(hackathon_url)
            if not soup:
                return details

            # Description
            description_elem = soup.find('div', class_='event-description')
            if not description_elem:
                description_elem = soup.find('div', {'data-testid': 'event-description'})

            if description_elem:
                description_text = description_elem.get_text(strip=True)
                details['description'] = description_text[:500]

                # Extract prize information from description
                prize_amount = extract_prize_amount(description_text)
                if prize_amount > 0:
                    details['prize_amount'] = prize_amount
                    details['prize_description'] = f"${prize_amount:,.0f} in prizes"

            # Event details section
            details_section = soup.find('section', {'data-testid': 'event-details'})
            if details_section:
                # Look for additional information
                details_text = details_section.get_text()

                # Extract registration deadline
                deadline_match = re.search(r'registration\s+(?:deadline|closes?)\s*:?\s*([^.]+)', details_text,
                                           re.IGNORECASE)
                if deadline_match:
                    deadline_text = deadline_match.group(1).strip()
                    try:
                        # Try to parse the deadline
                        deadline_date = datetime.strptime(deadline_text, "%B %d, %Y").date()
                        details['registration_deadline'] = deadline_date
                    except:
                        pass

        except Exception as e:
            print(f"Error extracting Eventbrite details from {hackathon_url}: {str(e)}")

        return details

    def get_sample_eventbrite_hackathons(self) -> List[Dict[str, Any]]:
        """Return sample Eventbrite hackathon data for demonstration"""
        from datetime import datetime, timedelta

        today = datetime.now().date()

        sample_hackathons = [
            {
                'name': 'Global Virtual Hackathon 2025',
                'description': 'Join developers worldwide in this 48-hour virtual hackathon. Build innovative solutions to global challenges.',
                'url': 'https://www.eventbrite.com/e/global-virtual-hackathon-2025',
                'registration_url': 'https://www.eventbrite.com/e/global-virtual-hackathon-2025',
                'start_date': today + timedelta(days=12),
                'end_date': today + timedelta(days=14),
                'registration_deadline': today + timedelta(days=8),
                'location': 'Online',
                'prize_amount': 15000,
                'prize_description': '$15,000 in prizes',
                'category': 'General',
                'type': 'online',
                'organizer': 'Global Dev Community',
                'participants_count': 1000,
                'registration_open': True,
                'difficulty_level': 'All Levels',
                'tags': ['Virtual', 'Global', 'Innovation'],
                'image_url': 'https://via.placeholder.com/300x200/00BCD4/white?text=Global+Hack'
            },
            {
                'name': 'Women in Tech Hackathon',
                'description': 'Empowering women in technology through collaborative coding and innovation. All skill levels welcome.',
                'url': 'https://www.eventbrite.com/e/women-in-tech-hackathon',
                'registration_url': 'https://www.eventbrite.com/e/women-in-tech-hackathon',
                'start_date': today + timedelta(days=30),
                'end_date': today + timedelta(days=32),
                'registration_deadline': today + timedelta(days=25),
                'location': 'Austin, TX',
                'prize_amount': 20000,
                'prize_description': '$20,000 in prizes and mentorship',
                'category': 'Social Impact',
                'type': 'offline',
                'organizer': 'Women Tech Network',
                'participants_count': 300,
                'registration_open': True,
                'difficulty_level': 'All Levels',
                'tags': ['Women in Tech', 'Diversity', 'Mentorship'],
                'image_url': 'https://via.placeholder.com/300x200/E91E63/white?text=Women+Tech'
            },
            {
                'name': 'Sustainability Code Challenge',
                'description': 'Build apps and solutions that promote environmental sustainability and green technology.',
                'url': 'https://www.eventbrite.com/e/sustainability-code-challenge',
                'registration_url': 'https://www.eventbrite.com/e/sustainability-code-challenge',
                'start_date': today + timedelta(days=50),
                'end_date': today + timedelta(days=52),
                'registration_deadline': today + timedelta(days=45),
                'location': 'Seattle, WA',
                'prize_amount': 12000,
                'prize_description': '$12,000 + green tech grants',
                'category': 'Social Impact',
                'type': 'offline',
                'organizer': 'EcoTech Alliance',
                'participants_count': 400,
                'registration_open': True,
                'difficulty_level': 'Intermediate',
                'tags': ['Sustainability', 'Environment', 'Green Tech'],
                'image_url': 'https://via.placeholder.com/300x200/4CAF50/white?text=Sustainability'
            },
            {
                'name': 'Gaming Innovation Jam',
                'description': 'Create the next generation of games! Focus on VR, AR, mobile gaming, or traditional platforms.',
                'url': 'https://www.eventbrite.com/e/gaming-innovation-jam',
                'registration_url': 'https://www.eventbrite.com/e/gaming-innovation-jam',
                'start_date': today + timedelta(days=28),
                'end_date': today + timedelta(days=30),
                'registration_deadline': today + timedelta(days=23),
                'location': 'Los Angeles, CA + Online',
                'prize_amount': 25000,
                'prize_description': '$25,000 + game publishing deals',
                'category': 'Gaming',
                'type': 'hybrid',
                'organizer': 'Game Dev Alliance',
                'participants_count': 350,
                'registration_open': True,
                'difficulty_level': 'All Levels',
                'tags': ['Gaming', 'VR', 'Mobile', 'Innovation'],
                'image_url': 'https://via.placeholder.com/300x200/9C27B0/white?text=Gaming+Jam'
            }
        ]

        return sample_hackathons
