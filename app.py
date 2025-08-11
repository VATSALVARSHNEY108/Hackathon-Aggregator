import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import asyncio
from data_manager import DataManager
from filters import HackathonFilters
from utils import format_date, format_prize
import time

# Page configuration
st.set_page_config(
    page_title="Hackathon Aggregator",
    page_icon="🏆",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'data_manager' not in st.session_state:
    st.session_state.data_manager = DataManager()
    st.session_state.last_refresh = None
    st.session_state.hackathons_df = pd.DataFrame()


def main():
    st.title("🏆 Hackathon Aggregator")
    st.markdown("Discover hackathons from multiple platforms in one place!")

    # Sidebar for filters and controls
    with st.sidebar:
        st.header("🔧 Controls")

        # Refresh button
        if st.button("🔄 Refresh Data", type="primary"):
            with st.spinner("Scraping hackathon data..."):
                refresh_data()

        # Show last refresh time
        if st.session_state.last_refresh:
            st.caption(f"Last updated: {st.session_state.last_refresh.strftime('%Y-%m-%d %H:%M')}")

        st.divider()

        # Filters
        st.header("🔍 Filters")
        filters = create_filters()

    # Main content area
    if st.session_state.hackathons_df.empty:
        st.info("No hackathon data available. Click 'Refresh Data' to load hackathons.")
        return

    # Apply filters
    filtered_df = apply_filters(st.session_state.hackathons_df, filters)

    # Display statistics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Hackathons", len(filtered_df))
    with col2:
        ongoing = len(filtered_df[filtered_df['status'] == 'ongoing'])
        st.metric("Ongoing", ongoing)
    with col3:
        upcoming = len(filtered_df[filtered_df['status'] == 'upcoming'])
        st.metric("Upcoming", upcoming)
    with col4:
        avg_prize = filtered_df['prize_amount'].mean() if not filtered_df.empty else 0
        st.metric("Avg Prize", f"${avg_prize:,.0f}" if avg_prize > 0 else "N/A")

    st.divider()

    # Search functionality
    search_term = st.text_input("🔎 Search hackathons", placeholder="Enter keywords...")

    if search_term:
        filtered_df = search_hackathons(filtered_df, search_term)

    # Display hackathons
    if filtered_df.empty:
        st.warning("No hackathons match your criteria. Try adjusting the filters.")
    else:
        display_hackathons(filtered_df)


def refresh_data():
    """Refresh hackathon data from all sources"""
    try:
        hackathons = st.session_state.data_manager.scrape_all_sources()
        st.session_state.hackathons_df = pd.DataFrame(hackathons)
        st.session_state.last_refresh = datetime.now()
        st.success(f"Loaded {len(hackathons)} hackathons!")
    except Exception as e:
        st.error(f"Error refreshing data: {str(e)}")


def create_filters():
    """Create filter controls in sidebar"""
    filters = {}

    # Date filter
    st.subheader("📅 Date Range")
    date_filter = st.selectbox(
        "Time Period",
        ["All", "This Week", "This Month", "Next 3 Months", "Custom Range"]
    )

    if date_filter == "Custom Range":
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Start Date")
        with col2:
            end_date = st.date_input("End Date")
        filters['date_range'] = (start_date, end_date)
    else:
        filters['date_filter'] = date_filter

    # Location filter
    st.subheader("📍 Location")
    if not st.session_state.hackathons_df.empty:
        locations = ["All"] + sorted(st.session_state.hackathons_df['location'].dropna().unique().tolist())
        selected_location = st.selectbox("Location", locations)
        if selected_location != "All":
            filters['location'] = selected_location

    # Prize filter
    st.subheader("💰 Prize Amount")
    prize_filter = st.selectbox(
        "Minimum Prize",
        ["Any", "$1,000+", "$5,000+", "$10,000+", "$25,000+", "$50,000+"]
    )
    if prize_filter != "Any":
        filters['min_prize'] = int(prize_filter.replace("$", "").replace(",", "").replace("+", ""))

    # Category filter
    st.subheader("🏷️ Category")
    if not st.session_state.hackathons_df.empty:
        categories = ["All"] + sorted(st.session_state.hackathons_df['category'].dropna().unique().tolist())
        selected_category = st.selectbox("Category", categories)
        if selected_category != "All":
            filters['category'] = selected_category

    # Status filter
    st.subheader("⏰ Status")
    status_options = ["All", "Upcoming", "Ongoing", "Registration Open"]
    selected_status = st.selectbox("Status", status_options)
    if selected_status != "All":
        filters['status'] = selected_status.lower().replace(" ", "_")

    # Type filter (Online/Offline)
    st.subheader("💻 Event Type")
    type_options = ["All", "Online", "Offline", "Hybrid"]
    selected_type = st.selectbox("Event Type", type_options)
    if selected_type != "All":
        filters['type'] = selected_type.lower()

    return filters


def apply_filters(df, filters):
    """Apply filters to the dataframe"""
    filtered_df = df.copy()

    # Date filters
    if 'date_filter' in filters:
        today = datetime.now().date()
        if filters['date_filter'] == "This Week":
            end_date = today + timedelta(days=7)
            filtered_df = filtered_df[filtered_df['start_date'] <= end_date]
        elif filters['date_filter'] == "This Month":
            end_date = today + timedelta(days=30)
            filtered_df = filtered_df[filtered_df['start_date'] <= end_date]
        elif filters['date_filter'] == "Next 3 Months":
            end_date = today + timedelta(days=90)
            filtered_df = filtered_df[filtered_df['start_date'] <= end_date]

    if 'date_range' in filters:
        start_date, end_date = filters['date_range']
        filtered_df = filtered_df[
            (filtered_df['start_date'] >= start_date) &
            (filtered_df['start_date'] <= end_date)
            ]

    # Other filters
    if 'location' in filters:
        filtered_df = filtered_df[filtered_df['location'].str.contains(filters['location'], na=False, case=False)]

    if 'min_prize' in filters:
        filtered_df = filtered_df[filtered_df['prize_amount'] >= filters['min_prize']]

    if 'category' in filters:
        filtered_df = filtered_df[filtered_df['category'].str.contains(filters['category'], na=False, case=False)]

    if 'status' in filters:
        if filters['status'] == 'registration_open':
            filtered_df = filtered_df[filtered_df['registration_open'] == True]
        else:
            filtered_df = filtered_df[filtered_df['status'] == filters['status']]

    if 'type' in filters:
        filtered_df = filtered_df[filtered_df['type'].str.lower() == filters['type']]

    return filtered_df


def search_hackathons(df, search_term):
    """Search hackathons by name, description, or category"""
    search_term = search_term.lower()
    mask = (
            df['name'].str.lower().str.contains(search_term, na=False) |
            df['description'].str.lower().str.contains(search_term, na=False) |
            df['category'].str.lower().str.contains(search_term, na=False)
    )
    return df[mask]


def display_hackathons(df):
    """Display hackathons in cards"""
    st.subheader(f"📋 Hackathons ({len(df)} found)")

    # Sort by start date
    df_sorted = df.sort_values('start_date')

    for idx, hackathon in df_sorted.iterrows():
        with st.container():
            col1, col2, col3 = st.columns([3, 1, 1])

            with col1:
                # Status badge
                status_color = {
                    'upcoming': '🟡',
                    'ongoing': '🟢',
                    'ended': '🔴'
                }
                status_emoji = status_color.get(hackathon['status'], '⚪')

                st.markdown(f"### {status_emoji} {hackathon['name']}")

                if hackathon['description']:
                    st.markdown(
                        hackathon['description'][:200] + "..." if len(hackathon['description']) > 200 else hackathon[
                            'description'])

                # Tags
                tags = []
                if hackathon['category']:
                    tags.append(f"🏷️ {hackathon['category']}")
                if hackathon['location']:
                    tags.append(f"📍 {hackathon['location']}")
                if hackathon['type']:
                    tags.append(f"💻 {hackathon['type']}")

                if tags:
                    st.markdown(" • ".join(tags))

            with col2:
                st.markdown("**📅 Dates**")
                st.write(f"Start: {format_date(hackathon['start_date'])}")
                if hackathon['end_date']:
                    st.write(f"End: {format_date(hackathon['end_date'])}")

                if hackathon['registration_deadline']:
                    st.markdown("**⏰ Registration**")
                    st.write(f"Until: {format_date(hackathon['registration_deadline'])}")

            with col3:
                if hackathon['prize_amount'] and hackathon['prize_amount'] > 0:
                    st.markdown("**💰 Prize**")
                    st.write(format_prize(hackathon['prize_amount']))

                if hackathon['registration_url']:
                    st.link_button("Register", hackathon['registration_url'], type="primary")

                if hackathon['url']:
                    st.link_button("Learn More", hackathon['url'])

            st.divider()


if __name__ == "__main__":
    main()
