"""Load, inspect, and clean the project's original Superstore CSV."""

from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent
SOURCE_FILE = PROJECT_ROOT / "archive" / "Sample - Superstore.csv"
CLEANED_FILE = PROJECT_ROOT / "data" / "cleaned_sales.csv"
REQUIRED_COLUMNS = [
    "Row ID",
    "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Customer ID",
    "Customer Name",
    "Segment",
    "Country",
    "City",
    "State",
    "Postal Code",
    "Region",
    "Product ID",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
]
DATE_COLUMNS = ("Order Date", "Ship Date")
NUMERIC_COLUMNS = ("Row ID", "Sales", "Quantity", "Discount", "Profit")


def load_source_csv(source_file=SOURCE_FILE):
    """Read the source file with explicit encoding fallbacks."""
    source_file = Path(source_file)
    last_encoding_error = None

    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(
                source_file,
                encoding=encoding,
                dtype={"Postal Code": "string"},
            ), encoding
        except UnicodeDecodeError as error:
            last_encoding_error = error

    raise UnicodeError(
        f"Could not decode {source_file} with the supported CSV encodings."
    ) from last_encoding_error


def clean_sales_data(source_data):
    """Normalize fields while retaining every transaction row."""
    cleaned = source_data.copy()
    cleaned.columns = cleaned.columns.astype(str).str.strip()

    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(cleaned.columns))
    if missing_columns:
        raise ValueError(
            "The Superstore CSV is missing required columns: "
            + ", ".join(missing_columns)
        )

    original_missing_values = source_data.isna().sum().to_dict()
    exact_duplicate_rows = int(source_data.duplicated().sum())
    invalid_dates = {}
    invalid_numeric_values = {}

    for column in DATE_COLUMNS:
        original_values = cleaned[column]
        parsed_values = pd.to_datetime(
            original_values,
            format="mixed",
            errors="coerce",
        )
        invalid_dates[column] = int(
            (original_values.notna() & parsed_values.isna()).sum()
        )
        cleaned[column] = parsed_values

    for column in NUMERIC_COLUMNS:
        original_values = cleaned[column]
        parsed_values = pd.to_numeric(original_values, errors="coerce")
        invalid_numeric_values[column] = int(
            (original_values.notna() & parsed_values.isna()).sum()
        )
        cleaned[column] = parsed_values

    for column in cleaned.select_dtypes(include=["object", "string"]).columns:
        cleaned[column] = cleaned[column].astype("string").str.strip()
        cleaned[column] = cleaned[column].replace("", pd.NA)
        if column != "Order ID":
            cleaned[column] = cleaned[column].fillna("Unknown")

    report = {
        "rows_before": len(source_data),
        "rows_after": len(cleaned),
        "columns": len(cleaned.columns),
        "encoding": None,
        "source_data_types": source_data.dtypes.astype(str).to_dict(),
        "cleaned_data_types": cleaned.dtypes.astype(str).to_dict(),
        "missing_values_before": original_missing_values,
        "missing_values_after": cleaned.isna().sum().to_dict(),
        "exact_duplicate_rows": exact_duplicate_rows,
        "invalid_dates": invalid_dates,
        "parsed_date_ranges": {
            column: (
                cleaned[column].min().strftime("%Y-%m-%d"),
                cleaned[column].max().strftime("%Y-%m-%d"),
            )
            if cleaned[column].notna().any()
            else None
            for column in DATE_COLUMNS
        },
        "invalid_numeric_values": invalid_numeric_values,
        "row_policy": "No rows were dropped or deduplicated.",
    }
    return cleaned, report


def create_cleaned_dataset(source_file=SOURCE_FILE, output_file=CLEANED_FILE):
    """Clean the source CSV and save its rows and columns as a CSV file."""
    source_data, encoding = load_source_csv(source_file)
    cleaned, report = clean_sales_data(source_data)
    report["encoding"] = encoding

    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(output_file, index=False, date_format="%Y-%m-%d", encoding="utf-8")
    return cleaned, report, output_file


def print_cleaning_report(report, output_file):
    """Print observed source-quality information and the output location."""
    print(f"Source encoding: {report['encoding']}")
    print(f"Rows preserved: {report['rows_after']:,} / {report['rows_before']:,}")
    print(f"Columns: {report['columns']}")
    print(f"Source data types: {report['source_data_types']}")
    print(f"Cleaned data types: {report['cleaned_data_types']}")
    print(f"Exact duplicate rows (retained): {report['exact_duplicate_rows']:,}")
    missing_after = {
        column: count
        for column, count in report["missing_values_after"].items()
        if count
    }

    missing_before = {
        column: count
        for column, count in report["missing_values_before"].items()
        if count
    }
    print(f"Missing values before cleaning: {missing_before or 'none'}")
    print(f"Missing values after cleaning: {missing_after or 'none'}")
    print(f"Invalid date values retained as missing: {report['invalid_dates']}")
    print(
        "Valid date ranges (ISO 8601): "
        f"{report['parsed_date_ranges']}"
    )
    print(
        "Invalid numeric values retained as missing: "
        f"{report['invalid_numeric_values']}"
    )
    print(f"Cleaned dataset: {output_file}")


if __name__ == "__main__":
    _, cleaning_report, cleaned_path = create_cleaned_dataset()
    print_cleaning_report(cleaning_report, cleaned_path)
