"""Validate researched office-marker additions without replacing frozen locations."""
import math


def apply_additions(courts: dict, document: dict):
    seen = set()
    for row in document["institutions"]:
        name, status = row["court_name"], row["status"]
        if name in seen or name not in courts or status not in {"located", "unresolved"}:
            raise ValueError("Unknown or duplicated coordinate research identity")
        seen.add(name)
        lat, lon = row["latitude"], row["longitude"]
        if not row.get("evidence") or not row.get("basis") or not row.get("source_url", "").startswith(("https://", "http://")):
            raise ValueError("Coordinate research requires source and evidence")
        if status == "unresolved":
            if lat is not None or lon is not None:
                raise ValueError("Unresolved candidates must not become map coordinates")
            continue
        if lat is None or lon is None or not all(math.isfinite(x) for x in (lat, lon)) or not (-12 <= lat <= 7 and 94 <= lon <= 142):
            raise ValueError("Office marker outside Indonesia or missing coordinates")
        target = courts[name]
        if target["latitude"] is not None or target["longitude"] is not None:
            raise ValueError("Coordinate overlay would replace an existing frozen point")
        target.update(latitude=lat, longitude=lon, coordinates_source_url=row["source_url"],
                      coordinates_basis=row["basis"], coordinate_evidence=row["evidence"])
