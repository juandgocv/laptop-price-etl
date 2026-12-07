// Power Query (M) for option B: read the mart CSVs straight from GitHub, no database needed.
// In Power BI Desktop: Home > Get data > Blank query > Advanced Editor.
// Create the function query first (name it fnLoadMart), then one query per table below.
// Each block is a separate query: paste one block per blank query and rename the query as shown.

// ---------------------------------------------------------------- Query: fnLoadMart
(tableName as text, columnTypes as list) as table =>
let
    BaseUrl = "https://raw.githubusercontent.com/juandgocv/laptop-price-etl/main/data/marts/",
    Source = Csv.Document(
        Web.Contents(BaseUrl & tableName & ".csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, columnTypes, "en-US")
in
    Typed

// ---------------------------------------------------------------- Query: fct_price_snapshot
let
    Result = fnLoadMart("fct_price_snapshot", {
        {"snapshot_date", type date}, {"product_id", Int64.Type}, {"price_usd", type number},
        {"price_mxn", type number}, {"price_cop", type number}, {"price_brl", type number},
        {"price_ars", type number}, {"price_clp", type number}, {"price_pen", type number},
        {"review_count", Int64.Type}, {"rating", type number}, {"prev_snapshot_date", type date},
        {"prev_price_usd", type number}, {"price_change_usd", type number}, {"price_change_pct", type number}
    })
in
    Result

// ---------------------------------------------------------------- Query: dim_product
let
    Result = fnLoadMart("dim_product", {
        {"product_id", Int64.Type}, {"ram_gb", Int64.Type}, {"storage_gb", Int64.Type},
        {"screen_in", type number}, {"latest_price_usd", type number}, {"first_seen_date", type date},
        {"last_seen_date", type date}, {"snapshots_count", Int64.Type}, {"is_active", type logical}
    })
in
    Result

// ---------------------------------------------------------------- Query: mart_brand_share
let
    Result = fnLoadMart("mart_brand_share", {
        {"snapshot_date", type date}, {"listings", Int64.Type}, {"share_of_listings", type number},
        {"avg_price_usd", type number}, {"median_price_usd", type number},
        {"min_price_usd", type number}, {"max_price_usd", type number}
    })
in
    Result

// ---------------------------------------------------------------- Query: mart_cpu_share
let
    Result = fnLoadMart("mart_cpu_share", {
        {"snapshot_date", type date}, {"listings", Int64.Type}, {"share_within_segment", type number},
        {"share_of_snapshot", type number}, {"avg_price_usd", type number}
    })
in
    Result

// ---------------------------------------------------------------- Query: mart_segment_prices
let
    Result = fnLoadMart("mart_segment_prices", {
        {"snapshot_date", type date}, {"listings", Int64.Type}, {"avg_price_usd", type number},
        {"median_price_usd", type number}, {"min_price_usd", type number}, {"max_price_usd", type number}
    })
in
    Result

// ---------------------------------------------------------------- Query: mart_price_movers
let
    Result = fnLoadMart("mart_price_movers", {
        {"snapshot_date", type date}, {"product_id", Int64.Type}, {"prev_snapshot_date", type date},
        {"prev_price_usd", type number}, {"price_usd", type number}, {"price_change_usd", type number},
        {"price_change_pct", type number}, {"rank_in_direction", Int64.Type}
    })
in
    Result

// ---------------------------------------------------------------- Query: mart_prices_latam
let
    Result = fnLoadMart("mart_prices_latam", {
        {"snapshot_date", type date}, {"listings", Int64.Type}, {"avg_price_usd", type number},
        {"avg_price_mxn", type number}, {"avg_price_cop", type number}, {"avg_price_brl", type number},
        {"avg_price_ars", type number}, {"avg_price_clp", type number}, {"avg_price_pen", type number}
    })
in
    Result
