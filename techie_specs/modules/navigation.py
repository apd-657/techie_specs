# modules/navigation.py
import json, os, math, time
import pyroutelib3
from core.config import CONFIG

class OfflineNavigator:
    def __init__(self, voice_assistant):
        self.va = voice_assistant
        self.current_lat = None
        self.current_lon = None
        self.route = []
        self.step_index = 0
        self.destination = None
        self.active = False
        self.router = None
        self._init_router()

    def _init_router(self):
        try:
            osm_file = os.path.join(CONFIG["MAPS_DIR"], "local_map.osm")
            if os.path.exists(osm_file):
                self.router = pyroutelib3.Router("foot", osm_file)
                print("[Nav] Offline map loaded.")
            else:
                print("[Nav] No offline map found. Download via: python -m tools.download_map")
        except Exception as e:
            print(f"[Nav] Router init failed: {e}")

    def update_gps(self, lat, lon):
        self.current_lat = lat
        self.current_lon = lon
        if self.active and self.route:
            self._check_progress()

    def start_navigation(self, dest_lat, dest_lon):

    if not self.router:
        self.va.speak("Offline map not available.")
        return False

    if self.current_lat is None or self.current_lon is None:
        self.va.speak("Current location not available.")
        return False

    self.destination = (dest_lat, dest_lon)

    start_coords = (self.current_lat, self.current_lon)
    end_coords   = (dest_lat, dest_lon)

    # 🔁 Try cache first
    cached_route = self._load_route(start_coords, end_coords)

    if cached_route:
        self.route = cached_route
        self.va.speak("Loaded saved route.")
    else:
        print("[Nav] Calculating new route...")

        start = self.router.findNode(self.current_lat, self.current_lon)
        end   = self.router.findNode(dest_lat, dest_lon)

        status, route = self.router.doRoute(start, end)

        if status != "success":
            self.va.speak("Unable to calculate route.")
            return False

        self.route = [self.router.nodeLatLon(n) for n in route]

        # 💾 Save route
        self._save_route(start_coords, end_coords, self.route)
        self.va.speak("New route calculated.")

    self.step_index = 0
    self.active = True

    self.va.speak(f"Navigation started. {len(self.route)} steps.")
    self._announce_next_step()

    return True

    def _check_progress(self):
        if self.step_index >= len(self.route):
            self.va.speak("You have arrived at your destination.")
            self.active = False
            return

        next_wp = self.route[self.step_index]
        dist = self._haversine(self.current_lat, self.current_lon, next_wp[0], next_wp[1])

        if dist < 10:  # Within 10 meters of waypoint
            self.step_index += 1
            self._announce_next_step()

    def _announce_next_step(self):
        if self.step_index >= len(self.route):
            return
        remaining = len(self.route) - self.step_index
        wp = self.route[self.step_index]
        bearing = self._get_bearing(
            self.current_lat, self.current_lon, wp[0], wp[1]
        )
        direction = self._bearing_to_direction(bearing)
        dist = self._haversine(self.current_lat, self.current_lon, wp[0], wp[1])
        self.va.speak(f"In {int(dist)} meters, {direction}.")

    def _haversine(self, lat1, lon1, lat2, lon2):
        R = 6371000
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    def _get_bearing(self, lat1, lon1, lat2, lon2):
        dlon = math.radians(lon2 - lon1)
        lat1, lat2 = math.radians(lat1), math.radians(lat2)
        x = math.sin(dlon) * math.cos(lat2)
        y = math.cos(lat1)*math.sin(lat2) - math.sin(lat1)*math.cos(lat2)*math.cos(dlon)
        return (math.degrees(math.atan2(x, y)) + 360) % 360

    def _bearing_to_direction(self, bearing):
        dirs = ["go straight", "turn slightly right", "turn right", "turn sharp right",
                "turn back", "turn sharp left", "turn left", "turn slightly left"]
        return dirs[int((bearing + 22.5) / 45) % 8]