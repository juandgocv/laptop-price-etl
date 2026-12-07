# Power BI guide

Three ways to use Power BI Desktop with the marts. Menu paths are written for the English interface.

Files in this folder:

- `measures.dax`: the DAX measures used by the report (also defined inside the PBIP).
- `pbip/`: a ready-made Power BI Project with the data model and a 2-page report (option C).
- `powerquery_web.m`: Power Query (M) for option B.
- `laptop_prices.pbids`: Power BI data source file for option A (PostgreSQL on localhost, database `laptop_prices`).

## Option A: local PostgreSQL

Use this when you run the pipeline on your own machine (see the Quickstart in the main README).

1. Start the database and load data: `make up`, then `make run` (or `make demo` for offline sample data), then `make dbt`.
2. In Power BI Desktop go to **Home > Get data > PostgreSQL database**. Alternatively double click `laptop_prices.pbids` to prefill the server and database.
3. Server: `localhost:5432`. Database: `laptop_prices`. Data Connectivity mode: **Import**. Select **OK**.
4. On the credentials prompt choose the **Database** tab and enter the user and password from your `.env` (default `postgres` / `postgres`). Select **Connect**.
   - If Power BI warns about encryption on a local database, select **OK** to continue without it.
5. In the **Navigator**, expand the `analytics` schema and tick: `dim_product`, `fct_price_snapshot`, `mart_brand_share`, `mart_cpu_share`, `mart_segment_prices`, `mart_price_movers`, `mart_prices_latam`.
6. Select **Load**.
7. Refresh later with **Home > Refresh** after each new pipeline run.

## Option B: zero setup, straight from GitHub

Use this when you only want the report. The scheduled GitHub Action commits fresh CSVs to `data/marts/` every day, and Power BI reads them over HTTPS.

Quick way (one table at a time):

1. **Home > Get data > Web**.
2. Paste the URL of a mart, for example `https://raw.githubusercontent.com/juandgocv/laptop-price-etl/main/data/marts/fct_price_snapshot.csv` and select **OK**.
3. Select **Anonymous** authentication, then **Connect**.
4. In the preview select **Transform Data** to check the column types, then **Close & Apply**.
5. Repeat for the other six files.

Scripted way (all tables with typed columns):

1. **Home > Get data > Blank query**, then **Home > Advanced Editor**.
2. Paste the `fnLoadMart` block from `powerquery_web.m`, select **Done** and rename the query to `fnLoadMart`.
3. Create one more blank query per table block in the same file, paste it, and rename each query to the table name (for example `fct_price_snapshot`).
4. **Home > Close & Apply**.
5. If Power BI shows a privacy level prompt, set the data source to **Public**.

The CSVs only exist after the first successful scheduled run (or after you trigger the workflow with **Actions > ETL > Run workflow**).

## Option C: open the PBIP project

Use this to get the finished 2-page report (model, measures and visuals) without building anything by hand. It reads the CSVs from GitHub, like option B.

1. In Power BI Desktop go to **File > Open report > Browse this device** and select `powerbi/pbip/LaptopPriceTracker.pbip`.
2. If Power BI says the project format is not enabled, go to **File > Options and settings > Options > Preview features**, tick **Power BI Project (.pbip) save option** and **Store reports using enhanced metadata format (PBIR)**, then restart Power BI Desktop and open the file again.
3. Select **Home > Refresh**. If asked about the data source, choose **Anonymous** and set the privacy level to **Public**.
4. Optional: **File > Save As** and save a `.pbix` copy to share the report as a single file.

The project contains the seven mart tables, a `dim_date` calculated table related to every `snapshot_date`, a `_Measures` table, and two pages: **Overview** and **Price Movements**. The data source URL lives in the `BaseUrl` parameter (**Home > Transform data > Manage parameters**). The price movers table stays empty until a second snapshot exists.

## Model

Relationships (**Model view**, drag to create):

- `dim_product[product_id]` 1 to many `fct_price_snapshot[product_id]` (single direction).
- `mart_price_movers[product_id]` many to 1 `dim_product[product_id]`, optional.

The share marts (`mart_brand_share`, `mart_cpu_share`, `mart_segment_prices`) are pre-aggregated by date and are used on their own. To slice them with one date control, create a date table with **Modeling > New table**:

```dax
Dim Date = CALENDAR ( MIN ( fct_price_snapshot[snapshot_date] ), MAX ( fct_price_snapshot[snapshot_date] ) )
```

and relate `Dim Date[Date]` to each `snapshot_date` column (1 to many).

Then add the measures from `measures.dax` (**Home > New measure**, paste one at a time).

## Suggested 2-page report

Page 1, **Market overview**

- Cards: `Listings`, `Avg Price USD`, `WoW Price Change %`, `Intel Share %`, `AMD Share %`, `Gaming Share %`.
- Line chart: `Price Index` by `snapshot_date`, with `segment` as legend (Gaming vs Non-Gaming).
- Stacked 100% column chart: `mart_cpu_share` listings by `snapshot_date`, legend `cpu_vendor`.
- Donut or bar chart: `mart_brand_share[share_of_listings]` by `brand`.
- Slicers: `snapshot_date` (between), `segment`, `brand`.

Page 2, **Prices and movers**

- Clustered bar chart: `mart_prices_latam` average price by `brand`, with a field parameter or buttons to switch between USD, MXN, COP, BRL, ARS, CLP and PEN (**Modeling > New parameter > Fields**).
- Table: `mart_price_movers` with `title`, `brand`, `prev_price_usd`, `price_usd`, `price_change_pct`, sorted by `rank_in_direction`, filtered by `direction` (drop or increase).
- Scatter chart: `fct_price_snapshot` with `price_usd` on Y, `review_count` on X, colored by `segment`.
- Table: `dim_product` with `title`, `cpu_model`, `ram_gb`, `storage_gb`, `screen_in`, `latest_price_usd`.

Styling: keep a single neutral palette (greys plus one accent) so the Gaming vs Non-Gaming and Intel vs AMD comparisons are the only color signals.
