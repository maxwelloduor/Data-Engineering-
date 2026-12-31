import argparse

import pandas as pd

def main() -> None:
	parser = argparse.ArgumentParser()
	parser.add_argument("month", nargs="?", type=int, default=1)
	month = parser.parse_args().month
	if not 1 <= month <= 12:
		parser.error("month must be between 1 and 12")

	df = pd.DataFrame({"A": [1, 2], "B": [3, 4]})
	print(df.head())
	df.to_parquet(f"output_month_{month}.parquet", index=False)
	print(f"Running pipeline for month {month}")


if __name__ == "__main__":
	main()