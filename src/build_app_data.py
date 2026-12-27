"""Write the summary totals that the web app reads. No individual orders are saved."""
from pathlib import Path

import pipeline

ROOT = Path(__file__).resolve().parents[1]


def main():
    sales, _ = pipeline.clean(pipeline.read_months(ROOT / "data"))
    folder = ROOT / "app" / "data"
    folder.mkdir(parents=True, exist_ok=True)
    for name, table in pipeline.app_tables(sales).items():
        table.to_csv(folder / f"{name}.csv", index=False)
        print(f"{name:11} {len(table):>6,} rows")


if __name__ == "__main__":
    main()
