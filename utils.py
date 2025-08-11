import re
from datetime import datetime, date
from typing import Optional, Union
import requests
from urllib.parse import urljoin, urlparse


def format_date(date_obj: Union[date, datetime, str, None]) -> str:
    """Format date for display"""
    if not date_obj:
        return "N/A"

    if isinstance(date_obj, str):
        try:
            date_obj = datetime.strptime(date_obj, "%Y-%m-%d").date()
        except:
            return date_obj

    if isinstance(date_obj, datetime):
        date_obj = date_obj.date()

    try:
        return date_obj.strftime("%b %d, %Y")
    except:
        return str(date_obj)


def format_prize(amount: Union[int, float, str, None]) -> str:
    """Format prize amount for display"""
    if not amount:
        return "N/A"

    try:
        amount = float(amount)
        if amount == 0:
            return "N/A"

        if amount >= 1000000:
            return f"${amount / 1000000:.1f}M"
        elif amount >= 1000:
            return f"${amount / 1000:.0f}K"
        else:
            return f"${amount:.0f}"
    except:
        return str(amount)


def extract_prize_amount(prize_text: str) -> float:
    """Extract numeric prize amount from text"""
    if not prize_text:
        return 0

    # Remove common currency symbols and words
    text = re.sub(r'[,$]', '', prize_text.lower())
    text = re.sub(r'\b(usd|dollars?|prize|total|worth|up to)\b', '', text)

    # Look for numbers
    numbers = re.findall(r'(\d+(?:\.\d+)?)\s*([kmb]?)', text)

    if not numbers:
        return 0

    # Take the largest number found
    max_amount = 0
    for num_str, multiplier in numbers:
        try:
            num = float(num_str)

            # Apply multiplier
            if multiplier.lower() == 'k':
                num *= 1000
            elif multiplier.lower() == 'm':
                num *= 1000000
            elif multiplier.lower() == 'b':
                num *= 1000000000

            max_amount = max(max_amount, num)
        except:
            continue

    return max_amount


def clean_text(text: str) -> str:
    """Clean and normalize text"""
    if not text:
        return ""

    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)

    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)

    # Remove special characters but keep basic punctuation
    text = re.sub(r'[^\w\s\-.,!?()]', '', text)

    return text.strip()


def validate_url(url: str) -> bool:
    """Validate if URL is properly formatted"""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except:
        return False


def make_absolute_url(base_url: str, relative_url: str) -> str:
    """Convert relative URL to absolute URL"""
    try:
        return urljoin(base_url, relative_url)
    except:
        return relative_url


def safe_request(url: str, headers: Optional[dict] = None, timeout: int = 5) -> Optional[requests.Response]:
    """Make a safe HTTP request with error handling"""
    default_headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    if headers:
        default_headers.update(headers)

    try:
        response = requests.get(url, headers=default_headers, timeout=timeout)
        response.raise_for_status()
        return response
    except requests.exceptions.RequestException as e:
        print(f"Request failed for {url}: {str(e)}")
        return None


def parse_duration(duration_text: str) -> Optional[int]:
    """Parse duration text and return number of days"""
    if not duration_text:
        return None

    duration_text = duration_text.lower()

    # Look for day patterns
    day_match = re.search(r'(\d+)\s*days?', duration_text)
    if day_match:
        return int(day_match.group(1))

    # Look for hour patterns
    hour_match = re.search(r'(\d+)\s*hours?', duration_text)
    if hour_match:
        return max(1, int(hour_match.group(1)) // 24)  # Convert to days, minimum 1

    # Look for week patterns
    week_match = re.search(r'(\d+)\s*weeks?', duration_text)
    if week_match:
        return int(week_match.group(1)) * 7

    return None


def extract_location(location_text: str) -> str:
    """Extract and clean location information"""
    if not location_text:
        return "Online"

    location_text = clean_text(location_text)

    # Check if it's online
    online_keywords = ['online', 'virtual', 'remote', 'digital']
    if any(keyword in location_text.lower() for keyword in online_keywords):
        return "Online"

    # Extract city, state/country pattern
    location_match = re.search(r'([A-Za-z\s]+),\s*([A-Za-z\s]+)', location_text)
    if location_match:
        city, region = location_match.groups()
        return f"{city.strip()}, {region.strip()}"

    return location_text.strip()


def categorize_hackathon(title: str, description: str = "") -> str:
    """Automatically categorize hackathon based on title and description"""
    text = f"{title} {description}".lower()

    categories = {
        'AI/ML': ['ai', 'artificial intelligence', 'machine learning', 'ml', 'deep learning', 'neural', 'nlp'],
        'Blockchain': ['blockchain', 'crypto', 'cryptocurrency', 'bitcoin', 'ethereum', 'web3', 'defi'],
        'Web Development': ['web', 'frontend', 'backend', 'fullstack', 'javascript', 'react', 'node'],
        'Mobile': ['mobile', 'android', 'ios', 'app', 'flutter', 'react native'],
        'Gaming': ['game', 'gaming', 'unity', 'gamedev', 'esports'],
        'IoT': ['iot', 'internet of things', 'sensors', 'embedded', 'hardware'],
        'Fintech': ['fintech', 'finance', 'banking', 'payment', 'trading'],
        'Healthcare': ['health', 'medical', 'healthcare', 'medicine', 'biotech'],
        'Education': ['education', 'learning', 'edtech', 'student', 'school'],
        'Social Impact': ['social', 'sustainability', 'environment', 'climate', 'nonprofit']
    }

    for category, keywords in categories.items():
        if any(keyword in text for keyword in keywords):
            return category

    return "General"
