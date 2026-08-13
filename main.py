"""
Steam Crawl - Main Entry Point
-------------------------------
Provides an interactive menu to run each step of the pipeline:
  1. Fetch SteamSpy data  →  builds data/steam_spy/id_name.csv
  2. Crawl Steam Store    →  builds data/steam_store/steam_app_data.csv
  3. Clean dataset        →  opens file dialog to pick and clean a CSV
"""

import importlib
import os
import sys


# Key pipeline files — used to show live status in the menu
_PIPELINE_FILES = {
    "SteamSpy CSV":   "data/steam_spy/id_name.csv",
    "Steam Store CSV": "data/steam_store/steam_app_data.csv",
    "Crawl index":    "data/steam_store/steam_index.txt",
}


def _file_status(path: str) -> str:
    """Return a short status string for a pipeline file."""
    if not os.path.exists(path):
        return "✗ not found"
    size = os.path.getsize(path)
    if size < 1024:
        return f"✓ {size} B"
    elif size < 1024 ** 2:
        return f"✓ {size / 1024:.1f} KB"
    else:
        return f"✓ {size / 1024 ** 2:.1f} MB"


def _crawl_progress() -> str:
    """Return current crawl resume index, or '-' if not started."""
    index_path = _PIPELINE_FILES["Crawl index"]
    if not os.path.exists(index_path):
        return "-"
    try:
        with open(index_path) as f:
            return f.read().strip()
    except OSError:
        return "?"


def _print_menu():
    spy_status   = _file_status(_PIPELINE_FILES["SteamSpy CSV"])
    store_status = _file_status(_PIPELINE_FILES["Steam Store CSV"])
    crawl_idx    = _crawl_progress()

    print(f"""
╔══════════════════════════════════════════════════╗
║             Steam Crawl Pipeline                 ║
╠══════════════════════════════════════════════════╣
║  Pipeline state:                                 ║
║    id_name.csv       : {spy_status:<26s}║
║    steam_app_data.csv: {store_status:<26s}║
║    Crawl resume idx  : {crawl_idx:<26s}║
╠══════════════════════════════════════════════════╣
║  1. Fetch SteamSpy data                          ║
║  2. Crawl Steam Store API                        ║
║  3. Clean dataset                                ║
║  0. Exit                                         ║
╚══════════════════════════════════════════════════╝""")


def _run_step(module_name: str):
    """Dynamically import and run the main() of a pipeline module."""
    try:
        module = importlib.import_module(module_name)
        module.main()
    except KeyboardInterrupt:
        print("\n\n[!] Step interrupted by user.")
    except Exception as e:
        print(f"\n[✗] Unexpected error in '{module_name}': {e}")


def main():
    actions = {
        "1": ("get_steam_spy_data", "Fetching SteamSpy data..."),
        "2": ("crawl",              "Crawling Steam Store API..."),
        "3": ("clean_dataset",      "Opening dataset cleaner..."),
    }

    while True:
        _print_menu()
        choice = input("Select an option: ").strip()

        if choice == "0":
            print("Goodbye!")
            sys.exit(0)
        elif choice in actions:
            module_name, message = actions[choice]
            print(f"\n[→] {message}\n")
            _run_step(module_name)
            input("\nPress Enter to return to the menu...")
        else:
            print("[!] Invalid option. Please enter 0, 1, 2, or 3.")


if __name__ == "__main__":
    main()
