import streamlit as st
from utils.api_client import WellAPIClient
from common.models import WellData
import requests
import pandas as pd
import numpy as np
import folium
from streamlit_folium import st_folium


# Page configuration
st.set_page_config(
    page_title="Well Data Explorer",
    page_icon="🛢️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize API client
@st.cache_resource
def get_api_client():
    """Get or create API client."""
    return WellAPIClient()


def check_api_health():
    """Check API health and display status in sidebar."""
    client = get_api_client()
    try:
        health = client.check_health()
        st.sidebar.success("✓ API Connected")
        return True
    except Exception as e:
        st.sidebar.error("✗ API Disconnected")
        st.sidebar.caption(f"Error: {str(e)}")
        return False


def display_well_details(well: WellData):
    """Display well details in organized sections."""
    st.subheader("Well Information")

    # Basic Information
    with st.expander("📋 Basic Information", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**API ID:** {well.api}")
            st.write(f"**Operator:** {well.operator or 'N/A'}")
            st.write(f"**Status:** {well.status or 'N/A'}")
            st.write(f"**Well Type:** {well.well_type or 'N/A'}")
        with col2:
            st.write(f"**Work Type:** {well.work_type or 'N/A'}")
            st.write(f"**Directional Status:** {well.directional_status or 'N/A'}")
            st.write(f"**Multi-Lateral:** {well.multi_lateral or 'N/A'}")
            st.write(f"**Completion:** {well.single_multiple_completion or 'N/A'}")

    # Location Information
    with st.expander("📍 Location Information", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**Surface Location:** {well.surface_location or 'N/A'}")
            st.write(f"**Latitude:** {well.latitude or 'N/A'}")
            st.write(f"**Longitude:** {well.longitude or 'N/A'}")
        with col2:
            st.write(f"**CRS:** {well.coordinate_reference_system or 'N/A'}")
            st.write(f"**Mineral Owner:** {well.mineral_owner or 'N/A'}")
            st.write(f"**Surface Owner:** {well.surface_owner or 'N/A'}")

    # Technical Details
    with st.expander("🔧 Technical Details", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**GL Elevation:** {well.gl_elevation or 'N/A'}")
            st.write(f"**KB Elevation:** {well.kb_elevation or 'N/A'}")
            st.write(f"**DF Elevation:** {well.df_elevation or 'N/A'}")
        with col2:
            st.write(f"**True Vertical Depth:** {well.true_vertical_depth or 'N/A'}")
            st.write(f"**Potash Waiver:** {well.potash_waiver or 'N/A'}")

    # Dates
    with st.expander("📅 Important Dates", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**Spud Date:** {well.spud_date or 'N/A'}")
        with col2:
            st.write(f"**Last Inspection:** {well.last_inspection or 'N/A'}")


def page_get_well_by_id():
    """Page for getting a single well by API ID."""
    st.title("🔍 Get Well by API ID")
    st.write("Search for detailed information about a specific well using its API identifier.")

    # Input form
    with st.form("search_form"):
        api_id = st.text_input(
            "Enter API ID",
            placeholder="e.g., 30-015-25325",
            help="Enter the well's API identifier"
        )
        submit_button = st.form_submit_button("Search", use_container_width=True)

    if submit_button:
        if not api_id.strip():
            st.error("Please enter a valid API ID")
        else:
            client = get_api_client()
            with st.spinner("Fetching well data..."):
                try:
                    well = client.get_well_by_id(api_id.strip())
                    if well:
                        st.success(f"Found well: {api_id}")
                        display_well_details(well)
                    else:
                        st.warning(f"Well with API ID '{api_id}' not found. Please check the ID and try again.")
                except requests.RequestException as e:
                    st.error(f"Error: {str(e)}")


def page_browse_wells():
    """Page for browsing all wells with pagination."""
    st.title("📚 Browse Wells")
    st.write("Browse all wells in the database with pagination controls.")

    # Initialize session state
    if "current_page" not in st.session_state:
        st.session_state.current_page = 0
    if "page_size" not in st.session_state:
        st.session_state.page_size = 25

    # Page size selector
    col1, col2, col3 = st.columns([2, 2, 6])
    with col1:
        page_size = st.selectbox(
            "Wells per page",
            options=[10, 25, 50, 100],
            index=[10, 25, 50, 100].index(st.session_state.page_size),
            key="page_size_selector"
        )
        if page_size != st.session_state.page_size:
            st.session_state.page_size = page_size
            st.session_state.current_page = 0
            st.rerun()

    # Fetch data
    client = get_api_client()
    offset = st.session_state.current_page * st.session_state.page_size

    try:
        with st.spinner("Loading wells..."):
            wells = client.list_wells(limit=st.session_state.page_size, offset=offset)

        if wells:
            # Display info
            st.info(f"Showing {offset + 1}-{offset + len(wells)} wells (Page {st.session_state.current_page + 1})")

            # Convert to list of dicts for display
            df_data = []
            for well in wells:
                df_data.append({
                    "API": well.api,
                    "Operator": well.operator or np.nan,
                    "Status": well.status or np.nan,
                    "Well Type": well.well_type or np.nan,
                    "Work Type": well.work_type or np.nan,
                    "Surface Location": well.surface_location or np.nan,
                    "Latitude": well.latitude or np.nan,
                    "Longitude": well.longitude or np.nan,
                    "Spud Date": well.spud_date or pd.NaT
                })

            st.dataframe(df_data, use_container_width=True, hide_index=True)

            # Pagination controls
            col1, col2, col3, col4, col5 = st.columns([2, 2, 2, 2, 2])

            with col1:
                if st.button("⏮️ First", disabled=st.session_state.current_page == 0):
                    st.session_state.current_page = 0
                    st.rerun()

            with col2:
                if st.button("◀️ Previous", disabled=st.session_state.current_page == 0):
                    st.session_state.current_page -= 1
                    st.rerun()

            with col3:
                st.write(f"Page {st.session_state.current_page + 1}")

            with col4:
                if st.button("Next ▶️", disabled=len(wells) < st.session_state.page_size):
                    st.session_state.current_page += 1
                    st.rerun()

            with col5:
                if st.button("Reset"):
                    st.session_state.current_page = 0
                    st.rerun()

            # Show detailed view for selected well
            st.divider()
            st.subheader("View Well Details")
            selected_api = st.selectbox(
                "Select a well to view details",
                options=[well.api for well in wells],
                key="selected_well"
            )

            if selected_api:
                selected_well = next((w for w in wells if w.api == selected_api), None)
                if selected_well:
                    display_well_details(selected_well)

        else:
            st.warning("No wells found.")

    except requests.RequestException as e:
        st.error(f"Error fetching wells: {str(e)}")

def page_search_wells_on_map():
    """Page for searching wells on an interactive map."""
    st.title("🗺️ Search Wells on Map")
    st.write("Explore well locations interactively on a map.")

    # Initialize map
    m = folium.Map(location=[37.0902, -95.7129], zoom_start=4)  # Centered on USA
    wellsGroup = folium.FeatureGroup(name="Wells")
    boundryGroup = folium.FeatureGroup(name="Boundary Points")


    # Fetch all wells (consider pagination for large datasets)
    client = get_api_client()
    try:
        with st.spinner("Loading well locations..."):
            wells = client.list_wells(limit=1000, offset=0)  # Adjust limit as needed

        for well in wells:
            if well.latitude and well.longitude:
                wellsGroup.add_child(
                    folium.Marker(
                        location=[well.latitude, well.longitude],
                        popup=f"API: {well.api}<br>Operator: {well.operator or 'N/A'}",
                        icon=folium.Icon(color="blue", icon="info-sign")
                    )
                )

        # Display map and zoom to fit all markers
        if wells:
            latitudes = [well.latitude for well in wells if well.latitude]
            longitudes = [well.longitude for well in wells if well.longitude]
            if latitudes and longitudes:
                sw = [min(latitudes), min(longitudes)]
                ne = [max(latitudes), max(longitudes)]
                m.fit_bounds([sw, ne], padding=(100, 100))
                st_map = st_folium(m, width=700, height=500, feature_group_to_add=[wellsGroup, boundryGroup])
        else:
            st.error("No well locations available to display on the map. Check if the database has data.")

        # Create free text input for list of longitudes and latitudes that takes a list of tuples
        st.subheader("Enter Boundry Coordinates")
        coords_input = st.text_area(
            "Enter a list of (latitude, longitude) tuples separated by commas:",
            placeholder="e.g., [(34.05, -118.25), (40.71, -74.00)]",
            height=100
        )
        if coords_input:
            try:
                coords = eval(coords_input)
                if isinstance(coords, list) and all(isinstance(t, tuple) and len(t) == 2 for t in coords):
                    for lat, lon in coords:
                        boundryGroup.add_child(
                            folium.Marker(
                                location=[lat, lon],
                                popup=f"Custom Point: ({lat}, {lon})",
                                icon=folium.Icon(color="red", icon="star")
                            )
                        )
                else:
                    st.error("Invalid input format. Please enter a list of (latitude, longitude) tuples.")
            except Exception as e:
                st.error(f"Error parsing input: {str(e)}")
        
        st_map = st_folium(m, width=700, height=500, feature_group_to_add=[wellsGroup, boundryGroup])
        



    except requests.RequestException as e:
        st.error(f"Error fetching well locations: {str(e)}")



def main():
    """Main application entry point."""
    # Sidebar
    st.sidebar.title("🛢️ Well Data Explorer")
    st.sidebar.divider()

    # Check API health
    check_api_health()
    st.sidebar.divider()

    # Navigation
    st.sidebar.subheader("Navigation")
    page = st.sidebar.radio(
        "Select a page",
        options=["Get Well by ID", "Browse Wells", "Search Wells on Map"],
        label_visibility="collapsed"
    )

    st.sidebar.divider()
    st.sidebar.caption("Well Data API Interface")
    st.sidebar.caption("Built with Streamlit")

    # Render selected page
    if page == "Get Well by ID":
        page_get_well_by_id()
    elif page == "Browse Wells":
        page_browse_wells()
    elif page == "Search Wells on Map":
        page_search_wells_on_map()

if __name__ == "__main__":
    main()
