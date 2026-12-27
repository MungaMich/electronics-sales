"""Write the clean tables that the Power BI dashboard loads."""
from pathlib import Path

import pipeline

ROOT = Path(__file__).resolve().parents[1]


def main():
    sales, _ = pipeline.clean(pipeline.read_months(ROOT / "data"))
    folder = ROOT / "dashboard" / "data"
    folder.mkdir(parents=True, exist_ok=True)
    for name, table in pipeline.dashboard_tables(sales).items():
        table.to_csv(folder / f"{name}.csv", index=False, date_format="%Y-%m-%d")
        print(f"{name:13} {len(table):>8,} rows")


if __name__ == "__main__":
    main()
