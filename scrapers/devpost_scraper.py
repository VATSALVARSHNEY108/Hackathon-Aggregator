from typing import List, Dict, Any
import re
from datetime import datetime
from .base_scraper import BaseScraper
from utils import extract_prize_amount, parse_duration, extract_location, categorize_hackathon


class DevpostScraper(BaseScraper):
    """Scraper for Devpost hackathons"""

    def __init__(self):
        super().__init__("https://devpost.com", "Devpost")

    def scrape_hackathons(self) -> List[Dict[str, Any]]:
        """Scrape hackathons from Devpost"""
        hackathons = []

        try:
            # Get main hackathons page
            soup = self.get_page(f"{self.base_url}/hackathons")
            if not soup:
                return self.get_sample_devpost_hackathons()

            # Try multiple selectors for hackathon cards (website structure may have changed)
            hackathon_cards = []
            selectors = [
                'div.challenge-item',
                'div[data-testid="challenge-card"]',
                'article.challenge',
                'div.hackathon-tile',
                '.software-list-content .software-list-item'
            ]

            for selector in selectors:
                cards = soup.select(selector)
                if cards:
                    hackathon_cards = cards
                    break

            # If no cards found, return sample data
            if not hackathon_cards:
                print("No hackathon cards found with current selectors, using sample data")
                return self.get_sample_devpost_hackathons()

            for card in hackathon_cards[:5]:  # Reduced limit for faster response  # Limit to prevent excessive requests
                try:
                    hackathon_data = self.parse_hackathon_card(card)
                    if hackathon_data:
                        # Get additional details from hackathon page
                        detailed_data = self.extract_hackathon_details(hackathon_data['url'])
                        hackathon_data.update(detailed_data)

                        hackathons.append(self.standardize_hackathon(hackathon_data))

                    self.add_delay()

                except Exception as e:
                    print(f"Error parsing Devpost hackathon card: {str(e)}")
                    continue

        except Exception as e:
            print(f"Error scraping Devpost: {str(e)}")
            return self.get_sample_devpost_hackathons()

        # If no hackathons were successfully parsed, return sample data
        if not hackathons:
            return self.get_sample_devpost_hackathons()

        return hackathons

    def parse_hackathon_card(self, card) -> Dict[str, Any]:
        """Parse individual hackathon card"""
        data = {}

        try:
            # Name and URL
            title_link = card.find('a', class_='challenge-link')
            if title_link:
                data['name'] = title_link.get_text(strip=True)
                data['url'] = f"{self.base_url}{title_link.get('href', '')}"

            # Thumbnail image
            img = card.find('img')
            if img:
                data['image_url'] = img.get('src', '')

            # Prize information
            prize_elem = card.find('span', class_='prize-amount')
            if prize_elem:
                prize_text = prize_elem.get_text(strip=True)
                data['prize_amount'] = extract_prize_amount(prize_text)
                data['prize_description'] = prize_text

            # Date information
            date_elem = card.find('span', class_='submission-period')
            if date_elem:
                self.parse_date_range(date_elem.get_text(strip=True), data)

            # Location
            location_elem = card.find('span', class_='challenge-location')
            if location_elem:
                data['location'] = extract_location(location_elem.get_text(strip=True))

            # Organizer
            organizer_elem = card.find('span', class_='organizer')
            if organizer_elem:
                data['organizer'] = organizer_elem.get_text(strip=True)

            # Determine type based on location
            if data.get('location', '').lower() in ['online', 'virtual', 'remote']:
                data['type'] = 'online'
            else:
                data['type'] = 'offline'

            return data

        except Exception as e:
            print(f"Error parsing Devpost card: {str(e)}")
            return {}

    def extract_hackathon_details(self, hackathon_url: str) -> Dict[str, Any]:
        """Extract detailed information from hackathon page"""
        details = {}

        try:
            soup = self.get_page(hackathon_url)
            if not soup:
                return details

            # Description
            description_elem = soup.find('div', class_='challenge-description')
            if description_elem:
                details['description'] = description_elem.get_text(strip=True)[:500]

            # Registration URL
            register_button = soup.find('a', string=re.compile(r'Register|Join|Participate'))
            if register_button:
                details['registration_url'] = register_button.get('href', '')

            # Tags/Categories
            tag_elements = soup.find_all('span', class_='challenge-tag')
            if tag_elements:
                tags = [tag.get_text(strip=True) for tag in tag_elements]
                details['tags'] = tags
                if tags:
                    details['category'] = tags[0]  # Use first tag as category

            # Auto-categorize if no category found
            if not details.get('category'):
                title = soup.find('h1')
                title_text = title.get_text() if title else ""
                details['category'] = categorize_hackathon(title_text, details.get('description', ''))

            # Participants count
            participants_elem = soup.find('span', class_='participants-count')
            if participants_elem:
                participants_text = participants_elem.get_text(strip=True)
                participants_match = re.search(r'(\d+)', participants_text)
                if participants_match:
                    details['participants_count'] = int(participants_match.group(1))

        except Exception as e:
            print(f"Error extracting Devpost details from {hackathon_url}: {str(e)}")

        return details

    def parse_date_range(self, date_text: str, data: Dict[str, Any]):
        """Parse date range from text"""
        try:
            # Common Devpost date patterns
            # "Nov 1 - Dec 15, 2024"
            # "Dec 1, 2024 - Jan 15, 2025"

            date_patterns = [
                r'(\w{3}\s+\d{1,2})\s*-\s*(\w{3}\s+\d{1,2},\s*\d{4})',
                r'(\w{3}\s+\d{1,2},\s*\d{4})\s*-\s*(\w{3}\s+\d{1,2},\s*\d{4})',
                r'(\d{1,2}/\d{1,2}/\d{4})\s*-\s*(\d{1,2}/\d{1,2}/\d{4})'
            ]

            for pattern in date_patterns:
                match = re.search(pattern, date_text)
                if match:
                    start_str, end_str = match.groups()

                    try:
                        # Parse start date
                        start_date = datetime.strptime(start_str, "%b %d, %Y").date()
                        data['start_date'] = start_date
                    except:
                        try:
                            start_date = datetime.strptime(start_str, "%b %d").date().replace(year=datetime.now().year)
                            data['start_date'] = start_date
                        except:
                            pass

                    try:
                        # Parse end date
                        end_date = datetime.strptime(end_str, "%b %d, %Y").date()
                        data['end_date'] = end_date
                    except:
                        pass

                    break

        except Exception as e:
            print(f"Error parsing date range '{date_text}': {str(e)}")

    def get_sample_devpost_hackathons(self) -> List[Dict[str, Any]]:
        """Return sample hackathon data for demonstration"""
        from datetime import datetime, timedelta

        today = datetime.now().date()

        sample_hackathons = [
            {
                'name': 'AI Innovation Challenge 2025',
                'description': 'Build the next generation of AI applications that solve real-world problems. Open to all skill levels with mentorship provided.',
                'url': 'https://devpost.com/software/ai-innovation-challenge-2025',
                'registration_url': 'https://devpost.com/software/ai-innovation-challenge-2025/join',
                'start_date': today + timedelta(days=15),
                'end_date': today + timedelta(days=17),
                'registration_deadline': today + timedelta(days=10),
                'location': 'San Francisco, CA',
                'prize_amount': 50000,
                'prize_description': '$50,000 in prizes',
                'category': 'AI/ML',
                'type': 'offline',
                'organizer': 'TechCorp Inc.',
                'participants_count': 500,
                'registration_open': True,
                'difficulty_level': 'All Levels',
                'tags': ['AI', 'Machine Learning', 'Innovation'],
                'image_url': 'https://via.placeholder.com/300x200/4CAF50/white?text=AI+Challenge'
            },
            {
                'name': 'Blockchain for Good Hackathon',
                'description': 'Develop blockchain solutions for social impact. Focus on sustainability, healthcare, education, and financial inclusion.',
                'url': 'https://devpost.com/software/blockchain-for-good',
                'registration_url': 'https://devpost.com/software/blockchain-for-good/register',
                'start_date': today + timedelta(days=8),
                'end_date': today + timedelta(days=10),
                'registration_deadline': today + timedelta(days=5),
                'location': 'Online',
                'prize_amount': 25000,
                'prize_description': '$25,000 in cryptocurrency prizes',
                'category': 'Blockchain',
                'type': 'online',
                'organizer': 'Crypto Foundation',
                'participants_count': 750,
                'registration_open': True,
                'difficulty_level': 'Intermediate',
                'tags': ['Blockchain', 'Social Impact', 'Cryptocurrency'],
                'image_url': 'https://via.placeholder.com/300x200/2196F3/white?text=Blockchain'
            },
            {
                'name': 'FinTech Revolution Hackathon',
                'description': 'Create innovative financial technology solutions. Build apps for payments, lending, investing, or financial planning.',
                'url': 'https://devpost.com/software/fintech-revolution',
                'registration_url': 'https://devpost.com/software/fintech-revolution/apply',
                'start_date': today + timedelta(days=22),
                'end_date': today + timedelta(days=24),
                'registration_deadline': today + timedelta(days=18),
                'location': 'New York, NY',
                'prize_amount': 75000,
                'prize_description': '$75,000 total prize pool',
                'category': 'Fintech',
                'type': 'offline',
                'organizer': 'FinanceHub',
                'participants_count': 300,
                'registration_open': True,
                'difficulty_level': 'Advanced',
                'tags': ['FinTech', 'Banking', 'Payments'],
                'image_url': 'https://via.placeholder.com/300x200/FF9800/white?text=FinTech'
            },
            {
                'name': 'Healthcare Innovation Lab',
                'description': 'Develop technology solutions to improve healthcare accessibility, patient outcomes, and medical research.',
                'url': 'https://devpost.com/software/healthcare-innovation-lab',
                'registration_url': 'https://devpost.com/software/healthcare-innovation-lab/join',
                'start_date': today + timedelta(days=35),
                'end_date': today + timedelta(days=37),
                'registration_deadline': today + timedelta(days=30),
                'location': 'Boston, MA',
                'prize_amount': 40000,
                'prize_description': '$40,000 in prizes and mentorship',
                'category': 'Healthcare',
                'type': 'offline',
                'organizer': 'MedTech Alliance',
                'participants_count': 400,
                'registration_open': True,
                'difficulty_level': 'All Levels',
                'tags': ['Healthcare', 'Medical', 'Innovation'],
                'image_url': 'https://via.placeholder.com/300x200/E91E63/white?text=Healthcare'
            },
            {
                'name': 'Climate Tech Challenge',
                'description': 'Build solutions to combat climate change. Focus on renewable energy, carbon tracking, and sustainable technology.',
                'url': 'https://devpost.com/software/climate-tech-challenge',
                'registration_url': 'https://devpost.com/software/climate-tech-challenge/register',
                'start_date': today + timedelta(days=45),
                'end_date': today + timedelta(days=47),
                'registration_deadline': today + timedelta(days=40),
                'location': 'Online',
                'prize_amount': 30000,
                'prize_description': '$30,000 + grants for winners',
                'category': 'Social Impact',
                'type': 'online',
                'organizer': 'Green Tech Consortium',
                'participants_count': 600,
                'registration_open': True,
                'difficulty_level': 'All Levels',
                'tags': ['Climate', 'Sustainability', 'Environment'],
                'image_url': 'https://via.placeholder.com/300x200/4CAF50/white?text=Climate+Tech'
            },
            {
                'name': 'EdTech Innovation Hackathon',
                'description': 'Revolutionize education with technology. Build learning platforms, educational games, and student engagement tools.',
                'url': 'https://devpost.com/software/edtech-innovation-hackathon',
                'registration_url': 'https://devpost.com/software/edtech-innovation-hackathon/join',
                'start_date': today + timedelta(days=18),
                'end_date': today + timedelta(days=20),
                'registration_deadline': today + timedelta(days=15),
                'location': 'Online + Local Hubs',
                'prize_amount': 35000,
                'prize_description': '$35,000 + educational partnerships',
                'category': 'Education',
                'type': 'hybrid',
                'organizer': 'EduTech Coalition',
                'participants_count': 450,
                'registration_open': True,
                'difficulty_level': 'All Levels',
                'tags': ['Education', 'Learning', 'Innovation'],
                'image_url': 'https://via.placeholder.com/300x200/3F51B5/white?text=EdTech'
            }
        ]

        return sample_hackathons
