# searates_client.py
import requests, logging, os
from datetime import datetime

log = logging.getLogger("searates")

SEARATES_BASE = "https://api.searates.com"  # confirm from your API key dashboard

class SeaRatesClient:
    def __init__(self):
        self.api_key = os.environ.get("SEARATES_API_KEY")
        if not self.api_key:
            raise EnvironmentError("Set SEARATES_API_KEY in your .env file")
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def track_by_bl(self, bl_number):
        """Track shipment by Bill of Lading number."""
        try:
            resp = requests.get(
                f"{SEARATES_BASE}/tracking",
                params={"bl_number": bl_number, "type": "bl"},
                headers=self.headers,
                timeout=10
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            log.warning(f"SeaRates BL lookup failed for {bl_number}: {e}")
            return None

    def track_by_container(self, container_no):
        """Track by container number (e.g. ESDU4254941)."""
        try:
            resp = requests.get(
                f"{SEARATES_BASE}/tracking",
                params={"container": container_no, "type": "container"},
                headers=self.headers,
                timeout=10
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            log.warning(f"SeaRates container lookup failed for {container_no}: {e}")
            return None

    def get_vessel_position(self, imo_number):
        """Get live vessel GPS from Vessel Tracking API."""
        try:
            resp = requests.get(
                f"{SEARATES_BASE}/vessel-tracking",
                params={"imo": imo_number},
                headers=self.headers,
                timeout=10
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            log.warning(f"SeaRates vessel lookup failed for IMO {imo_number}: {e}")
            return None

    def enrich_shipment(self, shipment):
        """
        Takes a shipment dict from parse_bl() and enriches it
        with live SeaRates data. Falls back to original values if API fails.
        """
        live = None

        # Try BL number first
        if shipment.get("blNumber"):
            live = self.track_by_bl(shipment["blNumber"])

        # Fallback to first container number
        if not live and shipment.get("containers"):
            live = self.track_by_container(shipment["containers"][0])

        if not live:
            log.info(f"No live data for {shipment['blNumber']} — using PDF data")
            return shipment  # return unchanged

        try:
            # ── Extract live fields from SeaRates response ──────────────
            tracking    = live.get("data", {})
            events      = tracking.get("events", [])
            last_event  = events[-1] if events else {}
            vessel_info = tracking.get("vessel", {})
            schedule    = tracking.get("schedule", {})

            # Live vessel coordinates
            lat = vessel_info.get("latitude")
            lon = vessel_info.get("longitude")
            if lat and lon:
                shipment["vesselCoords"] = [float(lat), float(lon)]

            # Real ETA from carrier
            eta_str = schedule.get("eta") or tracking.get("eta")
            if eta_str:
                eta_dt = datetime.fromisoformat(eta_str[:10])
                today  = datetime.now()
                shipped_dt = datetime.strptime(shipment["shippedDate"], "%Y-%m-%d") \
                             if shipment.get("shippedDate") else None
                if shipped_dt:
                    total_days  = (eta_dt - shipped_dt).days
                    elapsed     = (today - shipped_dt).days
                    shipment["etaDays"]  = total_days
                    shipment["progress"] = min(100, max(0, round((elapsed / total_days) * 100)))
                shipment["eta"] = eta_str[:10]

            # Real status from latest event
            event_code = last_event.get("code", "").upper()
            desc       = last_event.get("description", "").lower()
            if any(x in desc for x in ["discharged", "delivered", "arrived", "gate out"]):
                shipment["status"] = "arrived"
                shipment["arrivedDate"] = last_event.get("date", "")[:10]
            elif any(x in desc for x in ["departure", "departed", "on board", "loaded"]):
                shipment["status"] = "onwater"
            elif any(x in desc for x in ["delay", "hold", "customs"]):
                shipment["status"] = "delayed"
            elif shipment.get("progress", 0) >= 80:
                shipment["status"] = "nearing"

            # Latest port event
            shipment["lastEvent"]     = last_event.get("description", "")
            shipment["lastEventDate"] = last_event.get("date", "")[:10]
            shipment["lastEventPort"] = last_event.get("location", "")

            # Vessel name from carrier (more reliable than PDF parse)
            if vessel_info.get("name"):
                shipment["vessel"] = vessel_info["name"]

            shipment["liveTracked"] = True
            log.info(f"✅ Enriched {shipment['blNumber']} with live SeaRates data")

        except Exception as e:
            log.error(f"Failed to parse SeaRates response for {shipment['blNumber']}: {e}")

        return shipment
