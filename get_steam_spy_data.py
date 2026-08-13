# Description: This code fetches game IDs from the Steam Spy API using the "request all"
# parameter, iterating through pages until no more data is available, 
# and saves them into a CSV file.
# Documentation: https://steamspy.com/api.php

import os
import pandas
import time

import request_api


def _prompt_user_choice():
    """Ask the user once whether to save full data or just appid/name."""
    while True:
        choice = input(
            "Do you want all the info available on Steam Spy? \n"
            "If you intend to use crawl.py, you should choose 'No', "
            "so only the Game Name and AppID will be saved. (yes/no): "
        )
        if choice.lower() in ["yes", "y"]:
            print("Downloading all information...")
            return True
        elif choice.lower() in ["no", "n"]:
            print("Saving only name and AppID...")
            return False
        else:
            print("Invalid choice. Please choose between yes/no.")


def main():

    # Ask the user before any network activity begins
    save_all = _prompt_user_choice()

    # Defines Steam Spy's URL and the parameters for the requests
    url = "https://steamspy.com/api.php"
    page = 0

    request_api.check_folder()

    # Collect each page as a DataFrame; concat once at the end (avoids O(n²) copies)
    page_frames = []

    while page < 100:
        params = {"request": "all", "page": page}
        data = request_api.request(url, params=params)

        page_frames.append(pandas.DataFrame.from_dict(data, orient='index'))
        print(f"Found {len(data)} appids in page {page}.")

        # SteamSpy offers 1000 apps per all request; fewer means we've reached the end
        if len(data) < 1000:
            print("Less than 1000 appids found, wrapping up.")
            break

        page += 1
        print(f"Going to page {page}...")
        time.sleep(1)  # 1 second delay so we don't overload the server

    steam_spy_all = pandas.concat(page_frames, ignore_index=True)

    if save_all:
        output_path = "data/steam_spy/all_data.csv"
    else:
        output_path = "data/steam_spy/id_name.csv"

    if not _confirm_overwrite(output_path):
        print("Aborted. Existing file was not changed.")
        return

    if save_all:
        games = steam_spy_all.sort_values(by='appid').reset_index(drop=True)
        games.to_csv(output_path)
        print(f"[✓] All data saved to {output_path}")
    else:
        games = steam_spy_all[["appid", "name"]].sort_values(by='appid').reset_index(drop=True)
        games.to_csv(output_path)
        print(f"[✓] All data saved to {output_path}")


def _confirm_overwrite(output_path: str) -> bool:
    """Return True if it is safe to write to output_path.
    
    If the file already exists, prompt the user. If a crawl is already in
    progress against id_name.csv, emit an extra safety warning.
    """
    if not os.path.exists(output_path):
        return True  # file doesn't exist yet — safe to write

    # Check whether a crawl is already consuming id_name.csv
    index_file = "data/steam_store/steam_index.txt"
    crawl_in_progress = False
    if output_path.endswith("id_name.csv") and os.path.exists(index_file):
        try:
            with open(index_file) as f:
                idx = int(f.read().strip())
            if idx > 0:
                crawl_in_progress = True
                print(
                    f"\n[!] WARNING: A Steam Store crawl is already in progress at index {idx}.\n"
                    f"    Overwriting '{output_path}' will cause crawl.py to resume\n"
                    f"    from the wrong rows. You should either:\n"
                    f"      • Let the crawl finish before re-fetching SteamSpy data, or\n"
                    f"      • Reset the crawl index manually (request_api.reset_index).\n"
                )
        except (ValueError, OSError):
            pass

    if not crawl_in_progress:
        print(f"[!] '{output_path}' already exists.")

    confirm = input("Overwrite? (yes/no): ").strip()
    return confirm.lower() in ["yes", "y"]


if __name__ == "__main__":
    main()