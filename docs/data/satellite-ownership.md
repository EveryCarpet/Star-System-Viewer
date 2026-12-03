# Artificial-satellite ownership and flag labels

## Authority

The artificial-satellite layer uses CelesTrak for both orbital inputs and ownership metadata:

- GP/TLE orbital data: <https://celestrak.org/NORAD/elements/gp.php>
- SATCAT record format: <https://celestrak.org/satcat/satcat-format.php>
- SATCAT owner/source codes: <https://celestrak.org/satcat/sources.php>
- SATCAT records API: <https://celestrak.org/satcat/records.php>

The `OWNER` field is a CelesTrak SATCAT ownership/source attribution. It is not a citizenship field and should not be interpreted as the nationality of every manufacturer, crew member, launch provider, or operator associated with an object.

## Backend join

The satellite service downloads the same requested CelesTrak groups from both APIs. It joins each GP/TLE entry to a SATCAT record by `NORAD_CAT_ID`, then validates and returns:

- `owner_code`
- `owner_name`
- `owner_kind`
- `owner_flag_emoji`
- `owner_source_url`

GP/TLE downloads remain cached for 15 minutes. SATCAT ownership records are cached for 24 hours because ownership changes much less often than orbital elements. If the SATCAT request fails, orbital positions still load and ownership fields remain empty.

## Flag policy

- A single-country SATCAT code receives one Unicode regional-indicator flag sequence.
- A joint-country code can receive multiple adjacent flag sequences.
- International organizations, commercial organizations, historical regions, unknown records, and unmapped codes do not receive a fabricated country flag.
- The map toggle changes only the text drawn after satellite names. Ownership remains visible in the selected satellite's detail pane.

Operating-system emoji fonts control the final glyph. Some Windows font configurations may display regional-indicator letters instead of a colored flag even though the underlying Unicode sequence is correct.
