# Stage 4 confirmation stream candidates (2026-12-12, revision 2)

**Nothing has been downloaded.** Each file below needs the user's approval before download.
Overlap check: `scripts/paper3/riskbudget/check_candidate_overlap.py` → `candidate_overlap.json`, which matches each candidate against the 119 development streams and the sibling ShiftLab repositories.
Licence, file and size are as stated on each source page, read 2026-12-12. "Unverified" means the page could not be read without a login or a rendered view.

## Excluded by the overlap check (6)
| candidate | reason |
|---|---|
| Gas Sensor Array Drift (UCI 224) | used by shiftlab-harm-monitoring (catalogue) and RBDP |
| Room Occupancy Estimation (UCI 864) | same domain and source type as development stream `uci_occupancy` (atlas_v2) |
| arXiv metadata | listed in RBDP real-data work |
| INSECTS | in this repo's b3_plus discovery registry and RBDP attempts |
| Intel Berkeley Lab sensors | evaluated in RBDP phase 10 |
| Binance minute bars | used by RBDP and harm-monitoring |

## Excluded on eligibility (1)
| PEMS-SF (UCI 204) | 440 instances (one per day), no date field: not a stream of >= 2 x 2000 events |

## Verified candidates (7): approval requested
| # | family | dataset | file to download | size (page) | licence (page) | time field | rows | proposed label |
|---|---|---|---|---|---|---|---|---|
| 1 | industrial / energy | Steel Industry Energy Consumption | UCI 851 zip `steel+industry+energy+consumption.zip` | 470.7 KB (CSV 2.6 MB) | CC BY 4.0 | `date` (15 min) | 35,040 | Load_Type = Light vs other |
| 2 | industrial / maintenance | MetroPT-3 air compressor | UCI 791 zip `metropt+3+dataset.zip` | 208.3 MB | CC BY 4.0 | `timestamp` | 1,516,948 | failure window (from the dataset's documented failure intervals), else a sensor threshold |
| 3 | network security | UNSW-NB15 | `UNSW-NB15_1.csv`..`_4.csv` (+ features CSV), SharePoint link on the project page | not stated (~0.5-1 GB expected) | free for academic research | record start time (stime) | 2,540,044 | attack vs normal |
| 4 | network security | CIC-IDS2017 | `MachineLearningCSV.zip` from cicresearch.ca | not stated for the CSV zip (pcaps 8-13 GB/day; not needed) | "publicly available for researchers" | flow timestamp | not stated | attack vs benign |
| 5 | network security | CTU-13 | `CTU-13-Dataset.tar.bz2` (mcfp.felk.cvut.cz), or 2-3 scenario folders only | 1.9 GB (full) | not stated on page | NetFlow start time | not stated | botnet vs other |
| 6 | text / reviews | Amazon Reviews 2023, small categories (e.g. All_Beauty, Gift_Cards, Magazine_Subscriptions) | per-category `*.jsonl.gz` from mcauleylab.ucsd.edu | not stated (small categories are tens of MB) | not stated on page (research release) | `timestamp` | per category | rating >= 4 from review text (TF-IDF) |
| 7 | transport | NYC TLC yellow taxi trips, 3 months | `yellow_tripdata_YYYY-MM.parquet` (cloudfront) | not stated (~50 MB/month typical) | NYC TLC terms of use (wording not shown) | pickup datetime | ~3M/month | tip > 20% of fare (card payments) |

## Unverified (page needs login or a rendered view): the user can check these
News Category (Kaggle), Chicago Taxi Trips (city portal), weatherAUS (Kaggle), Lending Club (Kaggle mirror), IEEE-CIS Fraud (Kaggle competition; rules likely forbid reuse outside the competition), NYC 311 (city portal).

## Assessment
- Verified and eligible: 7 sources in 4 families (industrial, security, text, transport). With 2 model pairs and Amazon/TLC split into several sub-streams, this reaches the protocol's minimum of 12 streams. It needs at least one unverified source, or the user's suggestions, to reach 15-25 and a 5th or 6th family.
- The three security sources share a domain. They are separate source groups for resampling but one family for leave-one-family-out.
