# Luma Amsterdam, all events

Luma's own Amsterdam iCal feed only holds the curated city list (about 19 events).
This repo builds a feed with every Luma event located in Amsterdam (about 160),
refreshed daily by a GitHub Action.

## Subscribe in Google Calendar

Google Calendar > Other calendars > + > From URL, then paste:

    https://raw.githubusercontent.com/viktorbezhenar/luma-amsterdam/main/luma-amsterdam.ics

Google refreshes subscribed calendars every 12 to 24 hours.

## Settings

- `LUMA_CITIES`: comma-separated cities to keep (default `Amsterdam`).
- Run by hand: Actions > Update Luma Amsterdam feed > Run workflow.

The source is Luma's discover search, which is not an official API and can change.
