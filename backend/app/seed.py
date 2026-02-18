"""Seed the database with fictional dashboard data.

Usage (inside the backend container):
    python -m app.seed

Or from docker compose:
    docker compose exec backend python -m app.seed
"""

import os
import logging

from sqlalchemy import text

from .config import ICONS_DIR
from .database import engine, Base
from .models import Icon, Category, Item

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Simple 1x1 colored SVG placeholder keyed by hue
def _svg_icon(color: str) -> bytes:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
        f'<rect width="48" height="48" rx="8" fill="{color}"/>'
        f'<circle cx="24" cy="24" r="12" fill="white" opacity="0.3"/>'
        f'</svg>'
    ).encode()


ICONS = [
    ("Proxmox", "proxmox.svg", "#E57000"),
    ("Home Assistant", "home-assistant.svg", "#41BDF5"),
    ("Pi-hole", "pi-hole.svg", "#96060C"),
    ("Grafana", "grafana.svg", "#F46800"),
    ("Portainer", "portainer.svg", "#13BEF9"),
    ("Nextcloud", "nextcloud.svg", "#0082C9"),
    ("Jellyfin", "jellyfin.svg", "#00A4DC"),
    ("Nginx Proxy Manager", "nginx-proxy-manager.svg", "#009639"),
    ("Unifi Controller", "unifi-controller.svg", "#0559C9"),
    ("Synology", "synology.svg", "#4B848E"),
    ("TrueNAS", "truenas.svg", "#0095D5"),
    ("Plex", "plex.svg", "#E5A00D"),
    ("Sonarr", "sonarr.svg", "#35C5F4"),
    ("Radarr", "radarr.svg", "#FFC230"),
    ("Transmission", "transmission.svg", "#DA2B28"),
    ("Vaultwarden", "vaultwarden.svg", "#175DDC"),
    ("Uptime Kuma", "uptime-kuma.svg", "#5CDD8B"),
    ("Gitea", "gitea.svg", "#609926"),
    ("Traefik", "traefik.svg", "#24A1C1"),
    ("WireGuard", "wireguard.svg", "#88171A"),
    ("AdGuard Home", "adguard-home.svg", "#68BC71"),
    ("Cockpit", "cockpit.svg", "#0066CC"),
    ("ESPHome", "esphome.svg", "#489FB5"),
    ("MQTT Explorer", "mqtt-explorer.svg", "#6E2C91"),
]

CATEGORIES = [
    ("Infrastructure", 1),
    ("Media", 2),
    ("Monitoring", 3),
    ("Domotique", 4),
    ("Stockage", 5),
    ("Securite", 6),
]

# (name, icon_filename, url, ip, category_name, display_order)
ITEMS = [
    ("Proxmox VE", "proxmox.svg", "https://192.168.1.10:8006", "192.168.1.10", "Infrastructure", 1),
    ("Portainer", "portainer.svg", "https://192.168.1.11:9443", "192.168.1.11", "Infrastructure", 2),
    ("Nginx Proxy Manager", "nginx-proxy-manager.svg", "http://192.168.1.11:81", "192.168.1.11", "Infrastructure", 3),
    ("Traefik", "traefik.svg", "http://192.168.1.11:8080", "192.168.1.11", "Infrastructure", 4),
    ("Cockpit", "cockpit.svg", "https://192.168.1.10:9090", "192.168.1.10", "Infrastructure", 5),
    ("Unifi Controller", "unifi-controller.svg", "https://192.168.1.1:8443", "192.168.1.1", "Infrastructure", 6),

    ("Jellyfin", "jellyfin.svg", "http://192.168.1.20:8096", "192.168.1.20", "Media", 1),
    ("Plex", "plex.svg", "http://192.168.1.20:32400", "192.168.1.20", "Media", 2),
    ("Sonarr", "sonarr.svg", "http://192.168.1.20:8989", "192.168.1.20", "Media", 3),
    ("Radarr", "radarr.svg", "http://192.168.1.20:7878", "192.168.1.20", "Media", 4),
    ("Transmission", "transmission.svg", "http://192.168.1.20:9091", "192.168.1.20", "Media", 5),

    ("Grafana", "grafana.svg", "http://192.168.1.30:3000", "192.168.1.30", "Monitoring", 1),
    ("Uptime Kuma", "uptime-kuma.svg", "http://192.168.1.30:3001", "192.168.1.30", "Monitoring", 2),
    ("Pi-hole", "pi-hole.svg", "http://192.168.1.2:80", "192.168.1.2", "Monitoring", 3),
    ("AdGuard Home", "adguard-home.svg", "http://192.168.1.3:3000", "192.168.1.3", "Monitoring", 4),

    ("Home Assistant", "home-assistant.svg", "http://192.168.1.40:8123", "192.168.1.40", "Domotique", 1),
    ("ESPHome", "esphome.svg", "http://192.168.1.40:6052", "192.168.1.40", "Domotique", 2),
    ("MQTT Explorer", "mqtt-explorer.svg", "http://192.168.1.40:1883", "192.168.1.40", "Domotique", 3),

    ("Nextcloud", "nextcloud.svg", "https://192.168.1.50:443", "192.168.1.50", "Stockage", 1),
    ("Synology DSM", "synology.svg", "https://192.168.1.51:5001", "192.168.1.51", "Stockage", 2),
    ("TrueNAS", "truenas.svg", "https://192.168.1.52:443", "192.168.1.52", "Stockage", 3),

    ("Vaultwarden", "vaultwarden.svg", "https://192.168.1.60:443", "192.168.1.60", "Securite", 1),
    ("WireGuard", "wireguard.svg", "http://192.168.1.1:51821", "192.168.1.1", "Securite", 2),
    ("Gitea", "gitea.svg", "http://192.168.1.11:3000", "192.168.1.11", "Securite", 3),
]


def seed():
    # Ensure tables exist
    Base.metadata.create_all(bind=engine)

    from sqlalchemy.orm import Session

    with Session(engine) as db:
        # Check if data already exists
        existing = db.query(Item).count()
        if existing > 0:
            logger.info(f"Database already has {existing} item(s) — skipping seed.")
            return

        # 1. Create icon files + DB rows
        os.makedirs(ICONS_DIR, exist_ok=True)
        icon_map: dict[str, int] = {}

        for name, filename, color in ICONS:
            filepath = os.path.join(ICONS_DIR, filename)
            if not os.path.exists(filepath):
                with open(filepath, "wb") as f:
                    f.write(_svg_icon(color))

            icon = Icon(name=name, filename=filename)
            db.add(icon)
            db.flush()
            icon_map[filename] = icon.id
            logger.info(f"  Icon: {name} ({filename})")

        # 2. Create categories
        cat_map: dict[str, int] = {}
        for name, order in CATEGORIES:
            cat = Category(name=name, display_order=order)
            db.add(cat)
            db.flush()
            cat_map[name] = cat.id
            logger.info(f"  Category: {name}")

        # 3. Create items
        for name, icon_filename, url, ip, cat_name, order in ITEMS:
            item = Item(
                name=name,
                icon_id=icon_map[icon_filename],
                url=url,
                ip_address=ip,
                category_id=cat_map[cat_name],
                display_order=order,
            )
            db.add(item)
            logger.info(f"  Item: {name} -> {ip}")

        db.commit()
        logger.info(f"Seed complete: {len(ICONS)} icons, {len(CATEGORIES)} categories, {len(ITEMS)} items.")


if __name__ == "__main__":
    seed()
