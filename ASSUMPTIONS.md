# Initial assumptions before implementation

- This is a local simulation with 24 fictional records. No accounts, payments, personal details, persistent reservations or network services.
- The working CSV is a byte-for-byte copy of the original. The supplied JSON matches all 24 rows after numeric conversion of price and duration. CSV remains authoritative.
- service_id is unique text. Repeated names are distinct offers. duration_min is a positive whole number of minutes. price is nonnegative. No currency is supplied, so display the number with the label Price.
- available_slot is a single 24-hour HH:MM start time without date or time zone. Only the supplied slot can be confirmed.
- Missing fields and invalid values must produce clear messages. Never substitute invented data.
- The synthetic service display names, categories, short descriptions and original inline SVG icon paths are a separate local catalogue in data/service-display-data.json, keyed by service_id. They are presentation metadata only; they do not replace, alter or merge the supplied CSV or original/mock-input.json values.
- Each supplied service ID maps to the correspondingly ordered user-provided display-name list. The original source name remains visible alongside the synthetic display name on the catalogue, booking detail and confirmation summary.
- Categories are synthetic navigation groupings (Personal Care, Home & Property, Auto & Travel, Tech & Devices, Creative & Events and Outdoor Care), not supplied source fields.
- The short service descriptions are editorial synthetic summaries of the display-name labels, not verified provider offerings.
- Each icon is an original inline SVG path stored in the separate display metadata. No external icon package or remote asset is used.
