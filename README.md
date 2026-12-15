# Clean MTA datasets

These files are derived exclusively from the two supplied MTA CSVs. The source
files contain an incomplete final record followed by a JSON API error response;
the preparation script retains only rows that match the documented schema.

* `clean/mta_hourly_ridership_clean.csv` — 1,597,363 valid raw-grain payment/fare records, with calendar fields and a documented fare-label normalization.
* `processed/mta_route_hour_demand.csv` — actual ridership and transfer totals at route-hour grain. `next_hour_ridership` is populated only when the next observed record for the route is exactly one hour later.
* `clean/mta_stop_level_ridership_clean.csv` — 3,212,244 valid APC-observed stop-level records, with calendar and per-trip metrics.
* `processed/mta_stop_demand_profile.csv` — observed demand measures aggregated by stop for clustering/dashboard work.

The Hourly and Stop-Level datasets must not be joined row by row or have their
totals compared directly. The MTA documentation states that stop-level results
are APC-observed and not complete systemwide ridership. No bus capacity,
occupancy, delay, weather, trip ID, or vehicle ID is created in these files.
