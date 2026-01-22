from bs4 import BeautifulSoup
import requests
import pandas as pd

print('HELLO WORLD')

BASE_URL = 'https://wwwapps.emnrd.nm.gov/OCD/OCDPermitting/Data/WellDetails.aspx'


def fetch_well_data(well_api_id):
    params = {'api': well_api_id}
    response = requests.get(BASE_URL, params=params)
    response.raise_for_status()
    return response.text

csv_file_path = './apis_pythondev_test.csv'
well_api_ids = pd.read_csv(csv_file_path).api.to_list()
print(well_api_ids)

print(fetch_well_data(well_api_id=well_api_ids[0]))

# Output html and save to file for inspection
html_content = fetch_well_data(well_api_id=well_api_ids[0])
with open('well_data.html', 'w', encoding='utf-8') as file:
    file.write(html_content)

def text_or_none(el):
    return el.get_text(strip=True) if el else None

soup = BeautifulSoup(html_content, "html.parser")

data = {}

from typing import Optional, Dict, Any


def normalize(s: str) -> str:
    return " ".join(s.split()).strip()


def get_span_value_by_label_text(soup: BeautifulSoup, label_text: str) -> Optional[str]:
    target = normalize(label_text)

    # Find the label whose rendered text matches exactly (ignoring whitespace).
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
    """
    Example raw: "32.637764,-103.8775024 NAD83"
    """
    if not latlong_raw:
        return {"Latitude": None, "Longitude": None}

    # Split off trailing datum if present
    first_part = latlong_raw.split()[0]  # "32.637764,-103.8775024"
    if "," not in first_part:
        return {"Latitude": None, "Longitude": None}

    lat, lon = first_part.split(",", 1)
    return {"Latitude": lat.strip() or None, "Longitude": lon.strip() or None}


def scrape_well_details() -> Dict[str, Any]:
    soup = BeautifulSoup(html_content, "html.parser")

    # One selector per field: each uses its own label text.
    label_map = {
        "Operator": "Operator:",
        "Status": "Status:",
        "Well Type": "Well Type:",
        "Work Type": "Work Type:",
        "Directional Status": "Directional Status:",
        "Multi-Lateral": "Multi-Lateral:",
        "Mineral Owner": "Mineral Owner:",
        "Surface Owner": "Surface Owner:",
        "Surface Location": "Surface Location:",
        "GL Elevation": "GL Elevation:",
        "KB Elevation": "KB Elevation:",
        "DF Elevation": "DF Elevation:",
        "Single/Multiple Completion": "Sing/Mult Compl:",
        "Potash Waiver": "Potash Waiver:",
        "Spud Date": "Spud Date:",
        "Last Inspection": "Last Inspection:",
        "True Vertical Depth": "True Vertical Depth:",
        "API": "API:",
        # Lat/Long is stored together, we’ll split it afterward.
        "Lat/Long": "Lat/Long:",
    }

    out: Dict[str, Any] = {}
    for field, lab_text in label_map.items():
        out[field] = get_span_value_by_label_text(soup, lab_text)

    # Split Lat/Long into Latitude/Longitude (and drop the combined key if you want)
    out.update(parse_lat_long(out.get("Lat/Long")))
    out.pop("Lat/Long", None)

    return out


if __name__ == "__main__":
    data = scrape_well_details()
    for k, v in data.items():
        print(f"{k}: {v}")