#!/usr/bin/env python3

import json
import os
import sys

import requests
from bs4 import BeautifulSoup


LOCATION_NUMBERS = {
    "Yahentamitsi": 19,
    "251 North": 51,
    "South Campus Dining Hall": 16,
}

BREAKFAST_PANE_SELECTOR = "#pane-1 a.menu-item-name"
LUNCH_PANE_SELECTOR = "#pane-2 a.menu-item-name"
DINNER_PANE_SELECTOR = "#pane-3 a.menu-item-name"
DEFAULT_TIMEOUT_SECONDS = 30


def fetch_menu_items() -> dict[str, dict[str, list[str]]]:
    items_by_location: dict[str, dict[str, list[str]]] = {}

    for location, location_number in LOCATION_NUMBERS.items():
        url = f"https://nutrition.umd.edu/?locationNum={location_number}"
        response = requests.get(url, timeout=DEFAULT_TIMEOUT_SECONDS)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        breakfast_items = [
            item.get_text(strip=True)
            for item in soup.select(BREAKFAST_PANE_SELECTOR)
            if item.get_text(strip=True)
        ]
        lunch_items = [
            item.get_text(strip=True)
            for item in soup.select(LUNCH_PANE_SELECTOR)
            if item.get_text(strip=True)
        ]
        dinner_items = [
            item.get_text(strip=True)
            for item in soup.select(DINNER_PANE_SELECTOR)
            if item.get_text(strip=True)
        ]
        items_by_location[location] = {
            "breakfast": breakfast_items,
            "lunch": lunch_items,
            "dinner": dinner_items,
        }

    return items_by_location


def find_matches(items_by_location: dict[str, dict[str, list[str]]]) -> dict[str, dict[str, list[str]]]:
    raw_favs = os.getenv("UMD_DINING_FAVORITES", "")
    favs = [fav.strip().lower() for fav in raw_favs.split(",") if fav.strip()]
    matches: dict[str, dict[str, list[str]]] = {location: {"breakfast": [], "lunch": [], "dinner": []} for location in items_by_location.keys()}
    matched = False
    for location, meals in items_by_location.items():
        for meal, items in meals.items():
            for item in items:
                if item.lower() in favs:
                    matches[location][meal].append(item)
                    matched = True
    
    return matches if matched else {}


def build_payload(matches: dict[str, dict[str, list[str]]], items_by_location: dict[str, dict[str, list[str]]]) -> dict[str, object]:
    if not matches:
        return {
            "matched": False,
            "subject": "No UMD dining matches today",
            "body": (
                "Better luck next time."
            ),
            "matches": [],
            "locations_checked": list(items_by_location.keys()),
        }

    body_lines = [
        "UMD dining menu matches found."
    ]
    for location, meals in matches.items():
        body_lines += [
            "",
            location,
        ]
        for meal, items in meals.items():
            body_lines += [f"- {item} ({meal})" for item in items]

    flat_matches: list[dict[str, str]] = []
    for location, meals in matches.items():
        for meal, items in meals.items():
            flat_matches += [{"location": location, "item": item} for item in items]

    return {
        "matched": True,
        "subject": "UMD dining favorites found",
        "body": "\n".join(body_lines),
        "matches": flat_matches,
        "locations_checked": list(items_by_location.keys()),
    }


def main() -> int:
    try:
        items_by_location = fetch_menu_items()
        matches = find_matches(items_by_location)
        payload = build_payload(matches, items_by_location)
    except requests.RequestException as exc:
        print(f"Network error while fetching dining menus: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Unexpected error while checking dining menus: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
