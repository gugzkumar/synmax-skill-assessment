import os
from typing import Optional
import requests
import json
from common.models import WellData


class WellAPIClient:
    """Client for communicating with the Well Data API."""

    def __init__(self, base_url: Optional[str] = None):
        """
        Initialize the API client.

        Args:
            base_url: Base URL for the API. If None, reads from API_BASE_URL env var.
        """
        self.base_url = base_url or os.getenv("API_BASE_URL", "http://localhost:8000")
        self.session = requests.Session()
        self.timeout = 10  # seconds

    def check_health(self) -> dict:
        """
        Check API health status.

        Returns:
            dict: Health status information

        Raises:
            requests.RequestException: If connection fails
        """
        try:
            response = self.session.get(f"{self.base_url}/", timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            raise requests.RequestException(f"Failed to connect to API: {str(e)}")

    def get_well_by_id(self, api_id: str) -> Optional[WellData]:
        """
        Fetch a single well by API ID.

        Args:
            api_id: The well's API identifier

        Returns:
            WellData: Well data if found, None if not found

        Raises:
            requests.RequestException: If connection or server error occurs
        """
        try:
            response = self.session.get(
                f"{self.base_url}/api/wells/{api_id}",
                timeout=self.timeout
            )

            if response.status_code == 404:
                return None

            response.raise_for_status()
            data = response.json()
            return WellData(**data)

        except requests.Timeout:
            raise requests.RequestException("Request timed out. The API might be slow or unavailable.")
        except requests.ConnectionError:
            raise requests.RequestException("Cannot connect to API. Please ensure the API service is running.")
        except requests.HTTPError as e:
            if e.response.status_code == 500:
                raise requests.RequestException(f"Server error: {e.response.json().get('detail', str(e))}")
            raise requests.RequestException(f"HTTP error: {str(e)}")
        except Exception as e:
            raise requests.RequestException(f"Unexpected error: {str(e)}")

    def list_wells(self, limit: int = 25, offset: int = 0) -> list[WellData]:
        """
        List wells with pagination.

        Args:
            limit: Maximum number of wells to return (default: 25)
            offset: Number of wells to skip (default: 0)

        Returns:
            list[WellData]: List of well data

        Raises:
            requests.RequestException: If connection or server error occurs
        """
        try:
            response = self.session.get(
                f"{self.base_url}/api/wells",
                params={"limit": limit, "offset": offset},
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            return [WellData(**item) for item in data]

        except requests.Timeout:
            raise requests.RequestException("Request timed out. The API might be slow or unavailable.")
        except requests.ConnectionError:
            raise requests.RequestException("Cannot connect to API. Please ensure the API service is running.")
        except requests.HTTPError as e:
            if e.response.status_code == 500:
                raise requests.RequestException(f"Server error: {e.response.json().get('detail', str(e))}")
            raise requests.RequestException(f"HTTP error: {str(e)}")
        except Exception as e:
            raise requests.RequestException(f"Unexpected error: {str(e)}")

    def get_total_wells_count(self) -> int:
        """
        Get total count of wells in the database.

        Returns:
            int: Total number of wells
        """
        try:
            # Fetch a small batch to determine total count
            wells = self.list_wells(limit=1000, offset=0)
            return len(wells)
        except Exception:
            return 0

    def search_wells_by_polygon(
        self,
        polygon_coords: list[tuple[float, float]]
    ) -> list[WellData]:
        """
        Search for wells within a polygon boundary.

        Args:
            polygon_coords: List of (latitude, longitude) tuples defining polygon
                            Example: [(32.81, -104.19), (32.66, -104.32), ...]

        Returns:
            list[WellData]: Wells found within the polygon

        Raises:
            requests.RequestException: If connection or server error occurs
        """
        try:
            # Convert to JSON format expected by API
            boundary_json = json.dumps(polygon_coords)

            response = self.session.get(
                f"{self.base_url}/api/wells/search",
                params={"boundary": boundary_json},
                timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            return [WellData(**item) for item in data]

        except requests.Timeout:
            raise requests.RequestException(
                "Polygon search timed out. Try a smaller search area."
            )
        except requests.ConnectionError:
            raise requests.RequestException(
                "Cannot connect to API. Please ensure the API service is running."
            )
        except requests.HTTPError as e:
            if e.response.status_code == 400:
                error_detail = e.response.json().get('detail', 'Invalid polygon')
                raise requests.RequestException(f"Invalid polygon: {error_detail}")
            elif e.response.status_code == 500:
                error_detail = e.response.json().get('detail', str(e))
                raise requests.RequestException(f"Server error: {error_detail}")
            raise requests.RequestException(f"HTTP error: {str(e)}")
        except Exception as e:
            raise requests.RequestException(f"Unexpected error: {str(e)}")
