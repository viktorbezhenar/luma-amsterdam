#!/usr/bin/env python3
"""Build an .ics file with every Luma event in Amsterdam.

Luma's own Amsterdam iCal feed only holds the curated city list (19 events on
16 Dec 2026). The location search behind Luma's discover pages holds all nearby
events (159 in Amsterdam on the same day). This script pages through that
search, keeps events in the chosen cities, and writes one .ics file that
Google Calendar can subscribe to.

Note: this endpoint is not an official Luma API. It can change without notice.
Luma refuses Python's default User-Agent (HTTP 403). Set LUMA_USER_AGENT to
choose what this script sends.

Usage: python3 luma_ams_ics.py [output.ics]
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

API = "https://api.lu.ma/discover/get-paginated-events"
LAT, LON = 52.3676, 4.9041                       # Amsterdam centre
CITIES = {c.strip() for c in os.environ.get("LUMA_CITIES", "Amsterdam").split(",")}
USER_AGENT = os.environ.get("LUMA_USER_AGENT", "luma-ams-ics/1.0")


def fetch_all():
    events, cursor = {}, None
    for _ in range(100):                          # hard stop: 10,000 events
        params = {"latitude": LAT, "longitude": LON, "pagination_limit": 100}
        if cursor:
            params["pagination_cursor"] = cursor
        req = urllib.request.Request(f"{API}?{urllib.parse.urlencode(params)}",
                                     headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
        for entry in data["entries"]:
            ev = entry["event"]
            events[ev["api_id"]] = (ev, entry)
        if not data.get("has_more"):
            break
        cursor = data["next_cursor"]
        time.sleep(1)                              # be gentle
    return events


def esc(text):
    return (text or "").replace("\\", "\\\\").replace(";", "\\;") \
        .replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    """Fold lines at 75 octets as RFC 5545 requires."""
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    parts, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > (75 if not parts else 74):
            parts.append(cur.decode("utf-8"))
            cur = b""
        cur += b
    parts.append(cur.decode("utf-8"))
    return "\r\n ".join(parts)


def ics_time(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")) \
        .astimezone(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def build_ics(events):
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//luma-ams-ics//EN",
           "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
           "X-WR-CALNAME:Luma Amsterdam (all)", "X-WR-TIMEZONE:Europe/Amsterdam",
           "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]
    for ev, entry in sorted(events.values(), key=lambda x: x[0]["start_at"]):
        geo = ev.get("geo_address_info") or {}
        url = f"https://luma.com/{ev['url']}"
        hosts = ", ".join(h.get("name", "") for h in entry.get("hosts", []) if h.get("name"))
        desc = url + (f"\nHosts: {hosts}" if hosts else "")
        out += ["BEGIN:VEVENT",
                f"UID:{ev['api_id']}@luma.com",
                f"DTSTAMP:{now}",
                f"DTSTART:{ics_time(ev['start_at'])}",
                f"DTEND:{ics_time(ev.get('end_at') or ev['start_at'])}",
                f"SUMMARY:{esc(ev['name'])}",
                f"LOCATION:{esc(geo.get('full_address') or geo.get('address') or '')}",
                f"DESCRIPTION:{esc(desc)}",
                f"URL:{url}",
                "END:VEVENT"]
    out.append("END:VCALENDAR")
    return "\r\n".join(fold(l) for l in out) + "\r\n"


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "luma-amsterdam.ics"
    allev = fetch_all()
    keep = {k: v for k, v in allev.items()
            if (v[0].get("geo_address_info") or {}).get("city") in CITIES}
    with open(target, "w", encoding="utf-8", newline="") as f:
        f.write(build_ics(keep))
    print(f"{len(keep)} events in {sorted(CITIES)} (of {len(allev)} nearby) -> {target}")


if __name__ == "__main__":
    main()
