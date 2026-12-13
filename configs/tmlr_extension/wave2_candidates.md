# Second validation wave: candidate sources (2026-12-13, written before any download)

Purpose (review of 2026-12-13): reach at least 12 new streams overall (wave 1 built 10) and add sources outside the industrial family where a challenger plausibly helps. Wave 1 stays as it is; wave 2 is reported separately.

Overlap check (patterns over the development manifest, the dataset-discovery files of this repository and the authors' other repositories): no hit for any candidate below. Online News Popularity was considered and dropped: it is used in another of the authors' projects.

| # | family | source | file(s) | size | time order | label (prediction time) | why a challenger may help |
|---|---|---|---|---|---|---|---|
| 1 | hospitality | Hotel booking demand (Antonio, Almeida and Nunes, Data in Brief 2019, CC BY 4.0), TidyTuesday mirror | `hotels.csv`, raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2020/2020-02-11/hotels.csv | 16.9 MB (content-length) | booking date = arrival date - lead time | is_canceled (at booking; reservation_status, its date, assigned room and booking changes excluded as post-booking) | strong interactions (deposit, lead time, segment); 3 years with drift |
| 2 | public safety | City of Chicago, Crimes 2001-present, year 2023 (open data portal, Socrata API) | `ijzp-q8t2.csv?$where=year=2023` | 263,908 rows, est. 60-70 MB | report date | arrest made (at report, from crime type, location type, domestic, district/beat, hour, weekday) | arrest rates depend on type x location interactions |
| 3 | civic services | NYC 311 service requests, March 2024 (NYC Open Data, Socrata API), selected columns only | `erm2-nwe9.csv?$where=created_date in March 2024&$select=<12 columns>` | 266,667 rows, est. 30-40 MB with selected columns | created date | closed within 72 hours (at creation, from agency, complaint type, borough, channel, location type, hour, weekday) | closure time varies by agency x complaint type |
| 4 (optional) | animal welfare | Austin Animal Center outcomes (data.austintexas.gov) | `9t4d-g238.csv` | 173,775 rows, est. 30 MB | outcome date | adoption vs other outcome; needs care: several fields are recorded at outcome | breed x age interactions |

Recommendation: 1-3 (three new families, 3 streams -> 13 streams overall). 4 only if one of 1-3 fails eligibility.
Pairs and split as amendment A1 (pair A LR vs HGB on first 30%; pair B HGB 15% vs 30%, registered shared preprocessing). Declared delay d = 100 (event streams, as A1). Seeds: ext_confirmation offset 50-99 (unused). Same frozen method, arms, thresholds and analysis; report wave 2 alone and a pooled descriptive view.
