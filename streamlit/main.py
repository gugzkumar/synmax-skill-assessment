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


    # Initialize session state
    if "polygon_coords" not in st.session_state:
        st.session_state.polygon_coords = None
    if "polygon_input_text" not in st.session_state:
        st.session_state.polygon_input_text = ""
    if "map_key" not in st.session_state:
        st.session_state.map_key = 0
    if "search_results" not in st.session_state:
        st.session_state.search_results = None

    st.subheader("Define Search Boundary")

    coords_input = st.text_area(
        "Enter polygon coordinates to wells within a geographic boundary:",
        value=st.session_state.polygon_input_text,
        placeholder="[(32.81,-104.19),(32.66,-104.32),(32.54,-104.24),(32.50,-104.03)]",
        height=100,
        help="Format: List of (latitude, longitude) tuples. Minimum 3 points required."
    )
    st.session_state.polygon_input_text = coords_input

    # Single button for search
    col1, col2, _ = st.columns([1.5, 1, 4.5])

    with col1:
        if st.button("Search Wells in Boundary", type="primary"):
            coords, error = parse_polygon_coordinates(st.session_state.polygon_input_text)
            if error:
                st.error(f"❌ {error}")
            else:
                st.session_state.polygon_coords = coords
                client = get_api_client()
                try:
                    with st.spinner("Searching for wells in boundary..."):
                        results = client.search_wells_by_polygon(coords)
                        st.session_state.search_results = results
                        st.session_state.map_key += 1  # Trigger map rebuild
                        st.success(f"✓ Found {len(results)} wells in boundary")
                        st.rerun()
                except requests.RequestException as e:
                    st.error(f"Search failed: {str(e)}")

    with col2:
        if st.button("Clear All"):
            st.session_state.polygon_coords = None
            st.session_state.polygon_input_text = ""
            st.session_state.search_results = None
            st.session_state.map_key += 1
            st.rerun()

    st.divider()

    # Load all wells initially if no search has been performed
    if st.session_state.search_results is None:
        client = get_api_client()
        try:
            with st.spinner("Loading wells..."):
                # Load a reasonable number of wells to display initially
                all_wells = client.list_wells(limit=1000, offset=0)
                st.session_state.search_results = all_wells
        except requests.RequestException as e:
            st.warning(f"Could not load initial wells: {str(e)}")
            st.session_state.search_results = []

    # Build map
    try:
        m = folium.Map(location=[37.0902, -95.7129], zoom_start=4)
        wellsGroup = folium.FeatureGroup(name="Wells")

        # Add well markers
        if st.session_state.search_results:
            for well in st.session_state.search_results:
                if well.latitude and well.longitude:
                    wellsGroup.add_child(
                        folium.Marker(
                            location=[well.latitude, well.longitude],
                            popup=f"API: {well.api}<br>Operator: {well.operator or 'N/A'}",
                            icon=folium.Icon(color="blue", icon="info-sign")
                        )
                    )

        wellsGroup.add_to(m)

        # Add polygon if coordinates exist
        if st.session_state.polygon_coords:
            folium.Polygon(
                locations=st.session_state.polygon_coords,
                color='#FF4500',          # Orange-red border
                weight=3,                 # Line thickness
                dash_array='10,5',        # Dashed pattern
                fill=False,               # No fill
                opacity=1.0,
                popup="Search Boundary"
            ).add_to(m)

        # Fit bounds if we have search results
        if st.session_state.search_results:
            latitudes = [well.latitude for well in st.session_state.search_results if well.latitude]
            longitudes = [well.longitude for well in st.session_state.search_results if well.longitude]
            if latitudes and longitudes:
                sw = [min(latitudes), min(longitudes)]
                ne = [max(latitudes), max(longitudes)]
                m.fit_bounds([sw, ne], padding=(10, 10))

        # Render map once with key for controlled updates
        st_folium(
            m,
            width=700,
            height=500,
            key=f"folium_map_{st.session_state.map_key}",
            returned_objects=[]
        )

        # Status display
        if st.session_state.polygon_coords:
            st.success(f"✓ Polygon active ({len(st.session_state.polygon_coords)} points)")
        else:
            st.info("○ No polygon defined")

        # Display search results table if available
        if st.session_state.search_results is not None:
            st.divider()
            st.subheader(f"🔍 Search Results ({len(st.session_state.search_results)} wells)")

            if st.session_state.search_results:
                # Convert to list of dicts for DataFrame display
                df_data = []
                for well in st.session_state.search_results:
                    df_data.append({
                        "API": well.api,
                        "Operator": well.operator or "N/A",
                        "Status": well.status or "N/A",
                        "Well Type": well.well_type or "N/A",
                        "Latitude": f"{well.latitude:.6f}" if well.latitude else "N/A",
                        "Longitude": f"{well.longitude:.6f}" if well.longitude else "N/A",
                        "Surface Location": well.surface_location or "N/A",
                        "Spud Date": str(well.spud_date) if well.spud_date else "N/A"
                    })

                # Display as interactive table
                st.dataframe(
                    df_data,
                    use_container_width=True,
                    hide_index=True,
                    height=400
                )

                # CSV download button - API numbers only
                import pandas as pd
                api_list = [well.api for well in st.session_state.search_results]
                df_api = pd.DataFrame({"api": api_list})
                csv = df_api.to_csv(index=False)
                st.download_button(
                    label="📥 Download API numbers CSV",
                    data=csv,
                    file_name="well_boundry_search_results.csv",
                    mime="text/csv"
                )

                # Detailed view for selected well from results
                st.divider()
                st.subheader("Well Details")
                selected_api = st.selectbox(
                    "Select a well from search results",
                    options=[well.api for well in st.session_state.search_results],
                    key="selected_result_well"
                )

                if selected_api:
                    selected_well = next(
                        (w for w in st.session_state.search_results if w.api == selected_api),
                        None
                    )
                    if selected_well:
                        display_well_details(selected_well)
            else:
                st.info("No wells found within the defined boundary")

    except requests.RequestException as e:
        st.error(f"Error fetching well locations: {str(e)}")



def parse_polygon_coordinates(input_text: str) -> tuple[list[tuple[float, float]] | None, str | None]:
    """
    Parse polygon coordinates safely from string input.

    Args:
        input_text: String like "[(32.81,-104.19),(32.66,-104.32)]"

    Returns:
        (parsed_coords, error_message) - coords is None if parsing fails
    """
    import ast

    if not input_text or not input_text.strip():
        return None, None

    try:
        parsed = ast.literal_eval(input_text.strip())

        if not isinstance(parsed, list):
            return None, "Input must be a list of coordinate tuples"

        if len(parsed) < 3:
            return None, "Polygon must have at least 3 points"

        coords = []
        for item in parsed:
            if not isinstance(item, tuple) or len(item) != 2:
                return None, "Each coordinate must be a (latitude, longitude) tuple"

            lat, lon = item
            if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
                return None, "Latitude and longitude must be numbers"

            if not -90 <= lat <= 90:
                return None, f"Latitude {lat} out of range [-90, 90]"
            if not -180 <= lon <= 180:
                return None, f"Longitude {lon} out of range [-180, 180]"

            coords.append((float(lat), float(lon)))

        return coords, None

    except (ValueError, SyntaxError) as e:
        return None, f"Invalid format: {str(e)}"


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
        options=["Search Wells on Map", "Get Well by ID", "Browse Wells"],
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
