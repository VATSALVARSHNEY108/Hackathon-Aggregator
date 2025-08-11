from typing import Dict, Any, List
import pandas as pd
from datetime import datetime, timedelta


class HackathonFilters:
    """Handle filtering logic for hackathons"""

    @staticmethod
    def apply_date_filter(df: pd.DataFrame, filter_type: str) -> pd.DataFrame:
        """Apply date-based filters"""
        today = datetime.now().date()

        if filter_type == "This Week":
            end_date = today + timedelta(days=7)
            return df[df['start_date'] <= end_date]
        elif filter_type == "This Month":
            end_date = today + timedelta(days=30)
            return df[df['start_date'] <= end_date]
        elif filter_type == "Next 3 Months":
            end_date = today + timedelta(days=90)
            return df[df['start_date'] <= end_date]

        return df

    @staticmethod
    def apply_prize_filter(df: pd.DataFrame, min_prize: int) -> pd.DataFrame:
        """Filter by minimum prize amount"""
        return df[df['prize_amount'] >= min_prize]

    @staticmethod
    def apply_location_filter(df: pd.DataFrame, location: str) -> pd.DataFrame:
        """Filter by location (supports partial matching)"""
        return df[df['location'].str.contains(location, na=False, case=False)]

    @staticmethod
    def apply_category_filter(df: pd.DataFrame, category: str) -> pd.DataFrame:
        """Filter by category"""
        return df[df['category'].str.contains(category, na=False, case=False)]

    @staticmethod
    def apply_status_filter(df: pd.DataFrame, status: str) -> pd.DataFrame:
        """Filter by hackathon status"""
        if status == "registration_open":
            return df[df['registration_open'] == True]
        return df[df['status'] == status]

    @staticmethod
    def apply_type_filter(df: pd.DataFrame, hackathon_type: str) -> pd.DataFrame:
        """Filter by hackathon type (online/offline/hybrid)"""
        return df[df['type'].str.contains(hackathon_type, na=False, case=False)]

    @staticmethod
    def search_hackathons(df: pd.DataFrame, search_term: str) -> pd.DataFrame:
        """Search hackathons by multiple fields"""
        search_term = search_term.lower()

        search_fields = ['name', 'description', 'category', 'location', 'organizer']
        mask = pd.Series([False] * len(df), index=df.index)

        for field in search_fields:
            if field in df.columns:
                field_mask = df[field].str.lower().str.contains(search_term, na=False)
                mask = mask | field_mask

        return df[mask]

    @staticmethod
    def get_available_filters(df: pd.DataFrame) -> Dict[str, List[str]]:
        """Get available filter options from the data"""
        if df.empty:
            return {}

        filters = {
            'locations': sorted(df['location'].dropna().unique().tolist()),
            'categories': sorted(df['category'].dropna().unique().tolist()),
            'types': sorted(df['type'].dropna().unique().tolist()),
            'sources': sorted(df['source'].dropna().unique().tolist()),
            'statuses': sorted(df['status'].dropna().unique().tolist())
        }

        return filters

    @staticmethod
    def get_prize_ranges() -> List[Dict[str, Any]]:
        """Get predefined prize ranges for filtering"""
        return [
            {'label': 'Any Amount', 'min': 0, 'max': float('inf')},
            {'label': '$1,000+', 'min': 1000, 'max': float('inf')},
            {'label': '$5,000+', 'min': 5000, 'max': float('inf')},
            {'label': '$10,000+', 'min': 10000, 'max': float('inf')},
            {'label': '$25,000+', 'min': 25000, 'max': float('inf')},
            {'label': '$50,000+', 'min': 50000, 'max': float('inf')},
            {'label': '$100,000+', 'min': 100000, 'max': float('inf')}
        ]
