# Day 1 data profile

Source: `equity_market.db`

## daily_prices

- Shape: 1,011,944 rows x 8 columns
- Memory: 113.4 MB
- Exact duplicate rows: 0
- Duplicate keys on ['ticker', 'date']: 0
- Date range: 2014-01-01 to 2024-12-30
- Distinct dates: 2,710
- Distinct tickers: 456

**dtypes and missing values**

|           | dtype          |   missing |   missing_pct |
|:----------|:---------------|----------:|--------------:|
| date      | datetime64[us] |         0 |             0 |
| open      | float64        |         0 |             0 |
| high      | float64        |         0 |             0 |
| low       | float64        |         0 |             0 |
| close     | float64        |         0 |             0 |
| adj_close | float64        |         0 |             0 |
| volume    | int64          |         0 |             0 |
| ticker    | str            |         0 |             0 |

**describe()**

|           |       count |           mean |            std |   min |         25% |        50% |           75% |              max |
|:----------|------------:|---------------:|---------------:|------:|------------:|-----------:|--------------:|-----------------:|
| open      | 1.01194e+06 | 1256.98        | 4918.62        |  0.35 |    110.5    |    322.45  | 843.85        | 150850           |
| high      | 1.01194e+06 | 1274.37        | 4973.67        |  0.4  |    112.75   |    327.9   | 856.95        | 151445           |
| low       | 1.01194e+06 | 1238.29        | 4857.56        |  0.35 |    108.3    |    316.514 | 830.1         | 150050           |
| close     | 1.01194e+06 | 1255.39        | 4912.26        |  0.4  |    110.31   |    321.975 | 842.6         | 150725           |
| adj_close | 1.01194e+06 | 1203.1         | 4826.75        |  0.4  |     97.8213 |    301.033 | 801.934       | 150269           |
| volume    | 1.01194e+06 |    5.04267e+06 |    2.17398e+07 |  0    | 160526      | 688264     |   2.91336e+06 |      1.80799e+09 |

## india_vix

- Shape: 2,692 rows x 2 columns
- Memory: 0.0 MB
- Exact duplicate rows: 0
- Duplicate keys on ['date']: 0
- Date range: 2014-01-01 to 2024-12-30
- Distinct dates: 2,692

**dtypes and missing values**

|           | dtype          |   missing |   missing_pct |
|:----------|:---------------|----------:|--------------:|
| date      | datetime64[us] |         0 |             0 |
| vix_close | float64        |         0 |             0 |

**describe()**

|           |   count |    mean |    std |   min |   25% |   50% |    75% |   max |
|:----------|--------:|--------:|-------:|------:|------:|------:|-------:|------:|
| vix_close |    2692 | 16.9974 | 6.2412 | 10.14 | 13.53 | 15.61 | 18.595 | 83.61 |

## macro_indicators

- Shape: 149 rows x 2 columns
- Memory: 0.0 MB
- Exact duplicate rows: 0
- Duplicate keys on ['date']: 0
- Date range: 2014-01-31 to 2026-05-31
- Distinct dates: 149

**dtypes and missing values**

|                | dtype          |   missing |   missing_pct |
|:---------------|:---------------|----------:|--------------:|
| date           | datetime64[us] |         0 |             0 |
| fed_funds_rate | float64        |         0 |             0 |

**describe()**

|                |   count |   mean |    std |   min |   25% |   50% |   75% |   max |
|:---------------|--------:|-------:|-------:|------:|------:|------:|------:|------:|
| fed_funds_rate |     149 | 1.9042 | 1.9072 |  0.05 |  0.12 |  1.21 |  3.72 |  5.33 |

## stock_metadata

- Shape: 455 rows x 4 columns
- Memory: 0.1 MB
- Exact duplicate rows: 0
- Duplicate keys on ['ticker']: 0
- Distinct tickers: 455

**dtypes and missing values**

|                 | dtype   |   missing |   missing_pct |
|:----------------|:--------|----------:|--------------:|
| ticker          | str     |         0 |             0 |
| company_name    | str     |         0 |             0 |
| sector          | str     |         0 |             0 |
| market_cap_band | str     |         0 |             0 |

## daily_prices: extra checks (preview of Day 6 validation)

| check                        |   rows |
|:-----------------------------|-------:|
| high < max(open, close)      |      1 |
| low > min(open, close)       |      0 |
| any price <= 0               |      0 |
| volume == 0                  |   2532 |
| volume < 0                   |      0 |
| open == high == low == close |   4005 |
| date on a weekend            |    759 |

- Trading dates in the whole table: 2,710
- Tickers with full history (first date = table start): 309
- Tickers that start later (listed / added after 2014): 147
- Tickers that end before the last date: 0

**Rows per ticker**

|       |   rows |
|:------|-------:|
| count |  456   |
| mean  | 2219.2 |
| std   |  808.8 |
| min   |  118   |
| 25%   | 1796.2 |
| 50%   | 2710   |
| 75%   | 2710   |
| max   | 2710   |

**10 tickers with the fewest rows**

| ticker     |   rows | first               | last                |
|:-----------|-------:|:--------------------|:--------------------|
| EMCURE     |    118 | 2024-07-10 00:00:00 | 2024-12-30 00:00:00 |
| ABDL       |    124 | 2024-07-02 00:00:00 | 2024-12-30 00:00:00 |
| GODIGIT    |    151 | 2024-05-23 00:00:00 | 2024-12-30 00:00:00 |
| AADHARHFC  |    156 | 2024-05-15 00:00:00 | 2024-12-30 00:00:00 |
| TBOTEK     |    156 | 2024-05-15 00:00:00 | 2024-12-30 00:00:00 |
| INDGN      |    158 | 2024-05-13 00:00:00 | 2024-12-30 00:00:00 |
| AIIL       |    171 | 2024-04-23 00:00:00 | 2024-12-30 00:00:00 |
| BHARTIHEXA |    177 | 2024-04-12 00:00:00 | 2024-12-30 00:00:00 |
| JYOTICNC   |    234 | 2024-01-16 00:00:00 | 2024-12-30 00:00:00 |
| DOMS       |    252 | 2023-12-20 00:00:00 | 2024-12-30 00:00:00 |

**Coverage by year**

|   date |   rows |   tickers |   dates |
|-------:|-------:|----------:|--------:|
|   2014 |  75772 |       312 |     244 |
|   2015 |  77397 |       320 |     246 |
|   2016 |  79837 |       332 |     246 |
|   2017 |  84029 |       350 |     248 |
|   2018 |  88150 |       366 |     246 |
|   2019 |  90149 |       376 |     243 |
|   2020 |  95559 |       386 |     251 |
|   2021 |  98752 |       416 |     248 |
|   2022 | 104651 |       430 |     248 |
|   2023 | 106714 |       447 |     245 |
|   2024 | 110934 |       456 |     245 |

## Cross-table checks

- Tickers in prices but not metadata: 1 ['NIFTY_50']
- Tickers in metadata but not prices: 0 []
- valid_tickers.csv entries: 504
- In valid_tickers.csv but no price data: 49 ['ABLBL', 'ACMESOLAR', 'AEGISVOPAK', 'AFCONS', 'ANTHEM', 'ATHERENERG', 'BAJAJHFL', 'BELRISE', 'CANHLIFE', 'CPPLUS', 'EMMVEE', 'ENRIN', 'FIRSTCRY', 'GROWW', 'HDBFS', 'HEXT', 'HYUNDAI', 'ICICIAMC', 'IGIL', 'IKS', 'ITCHOTELS', 'JAINREC', 'JSWCEMENT', 'LENSKART', 'LGEINDIA', 'MEESHO', 'NIVABUPA', 'NTPCGREEN', 'OLAELEC', 'ONESOURCE']
- In price data but not in valid_tickers.csv: 1 ['NIFTY_50']
- Price dates with no VIX value: 18
- VIX dates with no price data: 0

**Sector counts (stock_metadata)**

| sector                            |   count |
|:----------------------------------|--------:|
| Financial Services                |      92 |
| Capital Goods                     |      57 |
| Healthcare                        |      46 |
| Automobile and Auto Components    |      33 |
| Fast Moving Consumer Goods        |      28 |
| Chemicals                         |      26 |
| Information Technology            |      24 |
| Consumer Services                 |      18 |
| Metals & Mining                   |      17 |
| Oil Gas & Consumable Fuels        |      16 |
| Power                             |      15 |
| Consumer Durables                 |      15 |
| Services                          |      13 |
| Construction                      |      12 |
| Realty                            |      11 |
| Construction Materials            |      10 |
| Telecommunication                 |      10 |
| Textiles                          |       5 |
| Media Entertainment & Publication |       4 |
| Diversified                       |       3 |

**Market-cap band counts**

| market_cap_band   |   count |
|:------------------|--------:|
| Mid               |     182 |
| Small             |     181 |
| Large             |      92 |
