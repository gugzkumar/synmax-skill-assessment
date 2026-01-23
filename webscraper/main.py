from bs4 import BeautifulSoup
import requests
import pandas as pd
import sqlite3
import time
from typing import Optional, Dict, Any
from models import WellData


BASE_URL = 'https://wwwapps.emnrd.nm.gov/OCD/OCDPermitting/Data/WellDetails.aspx'


def fetch_well_data(well_api_id: str) -> str:
    """Fetch HTML data for a given well API ID."""
    params = {'api': well_api_id}
    response = requests.get(BASE_URL, params=params)
    response.raise_for_status()
    return response.text


def normalize(s: str) -> str:
    """Normalize whitespace in a string."""
    return " ".join(s.split()).strip()


def is_rate_limited(html_content: str) -> bool:
    """Check if the HTML response indicates rate limiting."""
    soup = BeautifulSoup(html_content, "html.parser")
    h1_tag = soup.find("h1")

    if h1_tag:
        h1_text = normalize(h1_tag.get_text())
        if "Site Busy - Rate Limit Reached" in h1_text or "Rate Limit" in h1_text:
            return True

    return False


def get_span_value_by_label_text(soup: BeautifulSoup, label_text: str) -> Optional[str]:
    """Extract value from HTML by finding label and associated input/span."""
    target = normalize(label_text)

    label = None
    for lab in soup.select("label"):
        if normalize(lab.get_text()) == target:
            label = lab
            break

    if not label:
        return None

    for_id = label.get("for")
    if not for_id:
        return None

    value_node = soup.find(id=for_id)
    if not value_node:
        return None

    value = normalize(value_node.get_text())
    return value if value else None


def parse_lat_long(latlong_raw: Optional[str]) -> Dict[str, Optional[str]]:
    """Parse latitude and longitude from raw string format."""
    if not latlong_raw:
        return {"Latitude": None, "Longitude": None}

    first_part = latlong_raw.split()[0]
    if "," not in first_part:
        return {"Latitude": None, "Longitude": None}

    lat, lon = first_part.split(",", 1)
    return {"Latitude": lat.strip() or None, "Longitude": lon.strip() or None}


def scrape_well_details(html_content: str, api_id: str) -> WellData:
    """Parse well details from HTML content and return as WellData model."""
    soup = BeautifulSoup(html_content, "html.parser")

    label_map = {
        "Operator": "Operator:",
        "Status": "Status:",
        "Well Type": "Well Type:",
        "Work Type": "Work Type:",
        "Directional Status": "Direction:",
        "Multi-Lateral": "Multi-Lateral:",
        "Mineral Owner": "Mineral Owner:",
        "Surface Owner": "Surface Owner:",
        "Surface Location": "Surface Location:",
        "GL Elevation": "GL Elevation:",
        "KB Elevation": "KB Elevation:",
        "DF Elevation": "DF Elevation:",
        "Single/Multiple Completion": "Sing/Mult Compl:",
        "Potash Waiver": "Potash Waiver:",
        "Spud Date": "Spud:",
        "Last Inspection": "Last Inspection:",
        "True Vertical Depth": "True Vertical Depth:",
        "Lat/Long": "Lat/Long:",
    }

    data: Dict[str, Any] = {}
    for field, lab_text in label_map.items():
        data[field] = get_span_value_by_label_text(soup, lab_text)

    # Parse lat/long and add to data
    data.update(parse_lat_long(data.get("Lat/Long")))
    data.pop("Lat/Long", None)

    # Use the API ID from the fetch request as the primary identifier
    data["API"] = api_id

    # Create and return WellData model instance
    return WellData(**data)


def init_database(db_path: str = './database/wells.db') -> sqlite3.Connection:
    """Initialize SQLite database and create wells table if it doesn't exist."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS wells (
            api TEXT PRIMARY KEY,
            operator TEXT,
            status TEXT,
            well_type TEXT,
            work_type TEXT,
            directional_status TEXT,
            multi_lateral TEXT,
            mineral_owner TEXT,
            surface_owner TEXT,
            surface_location TEXT,
            gl_elevation TEXT,
            kb_elevation TEXT,
            df_elevation TEXT,
            single_multiple_completion TEXT,
            potash_waiver TEXT,
            spud_date TEXT,
            last_inspection TEXT,
            true_vertical_depth TEXT,
            latitude TEXT,
            longitude TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    return conn


def bulk_insert_well_data(conn: sqlite3.Connection, data_list: list[WellData]):
    """Bulk insert well data into the database."""
    if not data_list:
        print("No data to insert")
        return

    cursor = conn.cursor()

    # Prepare data tuples for bulk insert using the model's to_db_tuple method
    values = [data.to_db_tuple() for data in data_list]

    cursor.executemany('''
        INSERT OR REPLACE INTO wells (
            api, operator, status, well_type, work_type, directional_status,
            multi_lateral, mineral_owner, surface_owner, surface_location,
            gl_elevation, kb_elevation, df_elevation, single_multiple_completion,
            potash_waiver, spud_date, last_inspection, true_vertical_depth,
            latitude, longitude
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', values)

    conn.commit()
    print(f"✓ Bulk inserted {len(data_list)} well records into database")


def main():
    """Main function to fetch and store well data for first 5 API IDs."""
    # Read API IDs from CSV
    csv_file_path = './apis_pythondev_test.csv'
    df = pd.read_csv(csv_file_path)
    api_ids = df['api'].tolist()

    print(f"Processing {len(api_ids)} wells sequentially...")
    print(f"API IDs: {api_ids}\n")

    # Collect all well data
    all_well_data = []

    # Configuration for rate limiting backoff
    max_retries = 5
    initial_backoff = 5  # seconds

    # Process each API ID sequentially
    for i, api_id in enumerate(api_ids, 1):
        print(f"[{i}/{len(api_ids)}] Fetching data for API: {api_id}")

        retry_count = 0
        success = False

        while retry_count <= max_retries and not success:
            try:
                # Fetch HTML content
                html_content = fetch_well_data(api_id)

                # Check if we hit rate limiting
                if is_rate_limited(html_content):
                    backoff_time = initial_backoff * (2 ** retry_count)
                    print(f"⚠ Rate limit detected for API {api_id}")
                    print(f"  Backing off for {backoff_time} seconds (attempt {retry_count + 1}/{max_retries + 1})...")
                    time.sleep(backoff_time)
                    retry_count += 1
                    continue

                # Parse well details
                well_data = scrape_well_details(html_content, api_id)
                all_well_data.append(well_data)
                print(f"✓ Successfully fetched data for API: {api_id}")

                success = True

            except Exception as e:
                print(f"✗ Error processing API {api_id}: {e}")
                break

        if not success and retry_count > max_retries:
            print(f"✗ Failed to fetch API {api_id} after {max_retries + 1} attempts due to rate limiting")

    # Initialize database and bulk insert all data
    print(f"\nInserting {len(all_well_data)} records into database...")
    conn = init_database()
    bulk_insert_well_data(conn, all_well_data)

    # Close database connection
    conn.close()
    print("✓ All data successfully processed and stored in database!")
    print(f"Database location: ./database/wells.db")


if __name__ == "__main__":
    main()
