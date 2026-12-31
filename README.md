# Slotwise — SWYNEX Task 1

Slotwise is a responsive, keyboard-accessible service-booking simulation. It uses only local HTML, CSS, JavaScript and Python's standard library. The visible **Synthetic demo** label is intentional: no real reservation is made, no payment or account exists, and no personal data is requested or stored.

## Local workflow

Run these commands from the project folder in Windows PowerShell:

```powershell
python .\build_data.py
python -m http.server 8000 --bind 127.0.0.1
```

Open `http://127.0.0.1:8000/` in a browser. Stop the local server with **Ctrl+C**. Serve the project over localhost rather than opening the HTML directly; browsers restrict `fetch()` for local JSON files.

The workflow is:

1. `working\practice-data.csv` is the editable working copy of the supplied `original\practice-data.csv`; `original\` is not modified.
2. `build_data.py` checks the CSV header, row shape, required values, text IDs, unique IDs, whole positive duration, nonnegative numeric price, and 24-hour `HH:MM` slot. It fails with a line-specific message instead of filling blanks or dropping malformed rows.
3. Before writing, the builder compares every row and field to `original\mock-input.json`. Any missing/extra row or field mismatch stops the build. Repeated names remain separate rows.
4. On success, the builder atomically writes `data\services.json`, retaining `service_id` as a JSON string and converting `duration_min` and `price` to JSON numbers. The JSON file is generated and may be rebuilt; the source CSV remains unchanged.
5. The static pages fetch that JSON together with `data\service-display-data.json`. The separate catalogue maps each service ID to its synthetic display name, category, short description and original inline SVG path. It is presentation-only; the supplied CSV and generated source-data JSON remain unchanged.
6. `index.html` browses and filters, `service.html?service_id=...` shows one offer and its supplied time, and `confirmation.html` displays a validated demo summary. The synthetic display name is consistent across these views; the original CSV name and service ID remain visible as source details.

## Data fields and decisions

| Field | Meaning and display |
|---|---|
| `service_id` | Synthetic identifier, preserved as text (for example `SERVICE-0001`). |
| `name` | Supplied fictional practice name. Repeated names are distinct offers. |
| `duration_min` | Positive whole number of minutes; detail and summary show minutes. |
| `price` | Nonnegative numeric practice value. Shown as a number labelled **Price**; no currency was provided, so none is invented. |
| `available_slot` | The single supplied local `HH:MM` time; no date or time zone is implied. |

The ivory background, deep-navy text, teal actions, original inline SVGs and spacious service cards create a calm, direct interface. Search matches the display name, supplied source name or service ID; category and time filters offer only values from the local data and presentation catalogue. The booking selector begins blank and has only that service's supplied time. Empty selection is announced as an accessible error and cannot continue. A valid selection is represented only by a URL for the demo summary; no booking is recorded.

The presentation catalogue assigns the requested 24 synthetic service names by service ID and groups them into six convenient categories. Each card includes an original inline icon, a brief synthetic description, source name, ID, duration, price and available time, plus a clear **Book now** action. Search matches the display name, source name or ID; category, time and clear filters work together.

## Build and tests

```powershell
python .\build_data.py
python -m unittest discover -s tests -v
```

The standard-library tests compare all 24 output rows to the mock JSON, verify that each source ID has the correct unique synthetic display name and complete presentation metadata, and exercise missing/empty input, malformed rows, blank fields, repeated IDs, invalid times, zero and fractional duration, invalid prices, and a mismatched reference. The separate `tests\fixtures\duration-zero.csv` is the requested synthetic `duration_min=0` fixture.

For a saved test log:

```powershell
New-Item -ItemType Directory -Force .\evidence | Out-Null
python -m unittest discover -s tests -v 2>&1 | Tee-Object .\evidence\unit-tests.log
```

`validation-results.csv` records the required T01–T03 checks in its existing columns. The `expected` and `observed` fields are separate; an unrun browser check remains pending rather than being marked as passed. See `evidence\` for actual local test output and any browser-check record.

## Submission checklist review

- The home, service-detail/booking and summary pages are present and load from local files.
- The working CSV, generated JSON, builder, test fixture and logs are identifiable; `original\` is left untouched.
- The README documents tools, build/serve/test commands, input-to-output workflow, units, assumptions and limitations.
- The accessible service flow is data-driven, and T01–T03 each record expected and observed outcomes with evidence.
- The checked data and fixtures are synthetic; no passwords, keys, personal records or external service are included. Evidence contains actual test logs, and the UI labels the data as synthetic.
- The supplied task brief, learning guide and submission checklist were reviewed in the local PDF viewer.

## Demo walkthrough

1. On the home page, confirm the **Synthetic demo** label and the 24-service result count.
2. Search for `Haircut & Styling`, filter by a category and time, clear filters, and try a query with no results.
3. Open that first service and compare its display name with source name `Sample A`, ID `SERVICE-0001`, 84 minutes, Price 306 and supplied 11:00 slot.
4. Continue with the slot blank to see the accessible error. Select 11:00 to see the same display name, source details and demo summary. The summary explicitly says nothing was booked.

## Assumptions and limitations

- The supplied CSV is authoritative and is expected to match the supplied mock JSON row-for-row. The build intentionally fails if the comparison file is absent or disagrees.
- The supplied values are synthetic. The UI does not claim that a service provider, price currency, date, time zone or booking system exists.
- There is no backend, persistence, real reservation, authentication, payment, personal information, external framework, remote asset or network dependency.
- The original PDFs remain unchanged; their task and checklist requirements are represented by the implementation and validation notes above.
- Browser behavior was checked locally at 360, 768 and 1440 CSS pixels and with keyboard navigation; results are in `evidence\browser-test-results.txt`. On another setup without browser automation, repeat those checks manually by resizing the browser, verifying no horizontal scrollbar, using Tab/Shift+Tab/Enter/Space through the filters and booking flow, and checking the announced validation error.
