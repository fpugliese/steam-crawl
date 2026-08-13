# This code contains most of the logic behind the requests to the remote APIs.
# Most of the code present here is from a project by Nik Davis, "steam-data-science-project":
# https://github.com/nik-davis/steam-data-science-project

import requests
import time
import threading
import numpy as np
import os
import csv
import datetime as dt
import statistics
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed

# Lock used by all threads to prevent interleaved console output
_print_lock = threading.Lock()


def _log(msg: str, end: str = "\n"):
    """Thread-safe print."""
    with _print_lock:
        print(msg, end=end, flush=True)


def request(url, params=None, retries=5, timeout=15):
    """Make a GET request with bounded retries and a connection timeout.
    
    Raises RuntimeError if all attempts fail.
    """
    for attempt in range(retries):
        try:
            response = requests.get(url, params=params, timeout=timeout)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Attempt {attempt + 1}/{retries} failed: {e}")
            if attempt < retries - 1:
                time.sleep(10)
    raise RuntimeError(f"All {retries} attempts failed for URL: {url} | params: {params}")
    
#-------------------------------------------------------------

def get_app_data(start, stop, parser, pause, max_workers=5):
    """
    Return list of app data generated from parser, fetched concurrently.

    parser     : function to handle request
    max_workers: number of concurrent threads (default 5)
    """
    try:
        app_list = pd.read_csv('data/steam_spy/id_name.csv')
    except FileNotFoundError:
        _log("[✗] File 'id_name.csv' not found. Run 'get_steam_spy_data.py' first.")
        return []
    except pd.errors.EmptyDataError:
        _log("[✗] File 'id_name.csv' is empty. Check file contents.")
        return []

    slice_ = app_list[start:stop]
    total = len(slice_)
    app_data = []
    completed_count = 0

    def fetch_row(index, row):
        data = parser(row['appid'], row['name'])
        time.sleep(pause)  # per-thread pause to avoid hammering the API
        return data

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(fetch_row, index, row): index
            for index, row in slice_.iterrows()
        }
        for future in as_completed(futures):
            idx = futures[future]
            try:
                app_data.append(future.result())
                completed_count += 1
                _log(f"  Fetching apps... [{completed_count}/{total}]", end="\r")
            except Exception as e:
                _log(f"\n  [✗] Error fetching index {idx}: {e}")

    _log("")  # newline after the \r progress line
    return app_data



def process_batches(parser, app_list, download_path, data_filename, index_filename,
                    columns, begin=0, end=-1, batchsize=100, pause=1):
    """Process app data in batches, writing directly to file.

    parser        : custom function to format request
    app_list      : dataframe of appid and name
    download_path : path to store data
    data_filename : filename to save app data
    index_filename: filename to store highest index written
    columns       : column names for file

    Keyword arguments:

    begin     : starting index (get from index_filename, default 0)
    end       : index to finish (defaults to end of app_list)
    batchsize : number of apps to write in each batch (default 100)
    pause     : time to wait after each api request (default 1)

    returns: none
    """
    _log(f'Starting at index {begin}:\n')

    # by default, process all apps in app_list
    if end == -1:
        end = len(app_list) + 1

    # generate array of batch begin and end points
    batches = np.arange(begin, end, batchsize)
    batches = np.append(batches, end)

    apps_written = 0
    batch_times = []
    total_batches = len(batches) - 1

    for i in range(total_batches):
        start_time = time.time()

        start = batches[i]
        stop = batches[i+1]

        _log(f'[Batch {i + 1}/{total_batches}] Fetching apps {start}–{stop - 1}...')
        app_data = get_app_data(start, stop, parser, pause)

        rel_path = os.path.join(download_path, data_filename)

        # Writing app data to file
        _log(f'  Writing {len(app_data)} rows to {data_filename}...')
        with open(rel_path, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=columns, extrasaction='ignore')
            writer.writerows(app_data)

        apps_written += len(app_data)

        idx_path = os.path.join(download_path, index_filename)

        # Writing last index to file
        with open(idx_path, 'w') as f:
            print(stop, file=f)

        # Logging time taken
        end_time = time.time()
        time_taken = end_time - start_time

        batch_times.append(time_taken)
        mean_time = statistics.mean(batch_times)

        est_remaining = (total_batches - i - 1) * mean_time

        time_td      = dt.timedelta(seconds=round(time_taken))
        mean_td      = dt.timedelta(seconds=round(mean_time))
        remaining_td = dt.timedelta(seconds=round(est_remaining))

        _log(f'  [✓] Done — time: {time_td} | avg: {mean_td} | remaining: {remaining_td}\n')

    _log(f'Pipeline complete. {apps_written} apps written to {data_filename}.')


def reset_index(download_path, index_filename):
    """Reset index in file to 0."""
    rel_path = os.path.join(download_path, index_filename)
    
    with open(rel_path, 'w') as f:
        print(0, file=f)
        

def get_index(download_path, index_filename):
    """Retrieve index from file, returning 0 if file not found."""
    try:
        rel_path = os.path.join(download_path, index_filename)

        with open(rel_path, 'r') as f:
            index = int(f.readline())
    
    except FileNotFoundError:
        index = 0
        
    return index


def prepare_data_file(download_path, filename, index, columns):
    """Create file and write headers if index is 0."""
    if index == 0:
        rel_path = os.path.join(download_path, filename)

        with open(rel_path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()

def check_folder():
    if not os.path.exists("data/steam_spy"):
        print("Creating data/steam_spy directory...\n")
        os.makedirs("data/steam_spy")
    if not os.path.exists("data/steam_store"):
        print("Creating data/steam_store directory...\n")
        os.makedirs("data/steam_store")