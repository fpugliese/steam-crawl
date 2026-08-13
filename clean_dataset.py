# third-party imports
import os
import pandas as pd
import tkinter as tk
from tkinter import filedialog


def main():
    # Open a file dialog to let the user pick the CSV to clean
    root = tk.Tk()
    root.withdraw()  # Hide the root window
    path_file = filedialog.askopenfilename(
        title="Select the CSV file for cleanup",
        filetypes=[("CSV files", "*.csv")]
    )

    if not path_file:
        print("No file selected. Exiting.")
        return

    try:
        raw_steam_data = pd.read_csv(path_file, encoding='UTF-16', engine='python')
    except FileNotFoundError:
        print(f"File '{path_file}' not found.")
        return
    except pd.errors.EmptyDataError:
        print(f"File '{path_file}' is empty. Check file contents.")
        return

    # Print out number of rows and columns
    print('Rows:', raw_steam_data.shape[0])
    print('Columns:', raw_steam_data.shape[1])
    print("Cleaning data...")

    # Derive output path from the input file: add _clean before the extension
    base, ext = os.path.splitext(path_file)
    output_path = f"{base}_clean{ext}"

    process(raw_steam_data).to_csv(output_path, index=True)
    print(f"Cleaned data saved to '{output_path}'")


def drop_null_cols(df, thresh=0.5):
    """Drop columns with more than a certain proportion of missing values (Default 50%)."""
    cutoff_count = len(df) * thresh
    return df.dropna(thresh=cutoff_count, axis=1)


def process_name_type(df):
    """Remove null values in name and type columns, and remove type column."""
    df = df[df['type'].notnull()]
    df = df[df['name'].notnull()]
    df = df[df['name'] != 'none']
    df = df.drop('type', axis=1)
    return df


def drop_irrelevant_cols(df):
    """Drop columns that are not relevant to our analysis."""
    irrelevant_cols = [
        'detailed_description', 'about_the_game', 'short_description',
        'supported_languages', 'header_image', 'website', 'pc_requirements',
        'mac_requirements', 'linux_requirements', 'legal_notice', 'drm_notice',
        'screenshots', 'movies', 'background', 'dlc', 'packages', 'package_groups',
        'required_age', 'controller_support', 'ext_user_account_notice', 'demos', 'fullgame',
        'support_info', 'content_descriptors'
    ]
    df = df.drop(columns=[col for col in irrelevant_cols if col in df.columns])
    return df


def process(df):
    """Process data set. Will eventually contain calls to all functions we write."""

    # Copy the input dataframe to avoid accidentally modifying original data
    df = df.copy()

    # Remove duplicate rows - all appids should be unique
    df = df.drop_duplicates()

    # Remove columns with more than 50% null values
    df = drop_null_cols(df)

    # Process rest of columns
    df = process_name_type(df)

    # Drop irrelevant columns
    df = drop_irrelevant_cols(df)

    return df


if __name__ == "__main__":
    main()