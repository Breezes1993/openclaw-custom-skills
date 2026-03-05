import argparse
import os
import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from urllib.parse import urlparse, urljoin, quote
import subprocess
import json
import re

# Suppress insecure request warnings for self-signed certificates if needed
from requests.packages.urllib3.exceptions import InsecureRequestWarning
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

def get_info_from_google(video_id):
    """
    Searches Google for a video ID to find a descriptive title.
    Returns the title string or None.
    """
    print(f"Searching for info on: {video_id}")
    try:
        # Using openclaw cli to perform a web search
        # The query is tailored to find video metadata
        query = f"{video_id} javdb"
        command = [
            "openclaw", "web-search", 
            "--query", query, 
            "--country", "JP",
            "--search-lang", "zh-CN"
        ]
        
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        search_results = json.loads(result.stdout)
        
        # We need to find the most relevant title from the search results.
        # Let's check the first few results for a good title.
        if search_results and search_results.get("results"):
            for item in search_results["results"][:3]: # Check top 3 results
                title = item.get("title", "")
                # A good title often contains the video_id and more text.
                # Example: "[SUB] FNS-164 - Some Title Here - JavDB"
                # We can clean this up.
                if video_id.lower() in title.lower():
                    # Remove the site name and other common noise
                    cleaned_title = re.sub(r'(- JavDB|JavDB|\[SUB\]|\(Uncensored Leaked\))', '', title, flags=re.IGNORECASE)
                    # Remove the original video_id to avoid duplication in the folder name
                    cleaned_title = cleaned_title.replace(video_id, '')
                    # Clean up leading/trailing hyphens and spaces
                    cleaned_title = cleaned_title.strip(" -")
                    if cleaned_title:
                        print(f"Found title: {cleaned_title}")
                        return cleaned_title
            print("Could not find a suitable title from search results.")
            return None

    except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Error while searching for '{video_id}': {e}")
        return None

def parse_args_and_config(skill_config=None):
    parser = argparse.ArgumentParser(description="Automate DSM file organization via WebDAV.")
    parser.add_argument("--dsm-host", help="DSM WebDAV host (e.g., 192.168.3.199:50005)")
    parser.add_argument("--dsm-user", help="DSM WebDAV username")
    parser.add_argument("--dsm-pass", required=True, help="DSM WebDAV password")
    parser.add_argument("--dsm-source-path", required=True, help="Source path on DSM (e.g., /Download/complete/)")
    parser.add_argument("--local-dest-base-path", required=True, help="Base destination path on the local machine (e.g., /Volumes/2T/docker/Jellyfin/)")
    parser.add_argument("--dry-run", action="store_true", help="Perform a dry run without making any changes.")
    
    args = parser.parse_args()

    # Override args with skill_config if not provided via command line
    if skill_config:
        if not args.dsm_host and skill_config.get('dsm_host'):
            args.dsm_host = skill_config['dsm_host']
        if not args.dsm_user and skill_config.get('dsm_user'):
            args.dsm_user = skill_config['dsm_user']
    
    # Ensure required parameters are present after checking args and config
    if not args.dsm_host:
        parser.error("--dsm-host is required and not found in config.")
    if not args.dsm_user:
        parser.error("--dsm-user is required and not found in config.")
        
    return args

def webdav_url(host, path):
    """Constructs a full WebDAV URL, handling URL encoding."""
    if not host.startswith("http"):
        host = f"http://{host}"
    base = urlparse(host)
    # Reconstruct path ensuring parts are quoted, but slashes remain
    encoded_path_parts = [quote(p) for p in path.split('/') if p]
    encoded_path = '/' + '/'.join(encoded_path_parts)
    return urljoin(base.geturl(), encoded_path)

def propfind(url, auth, depth='1'):
    headers = {'Depth': depth, 'Content-Type': 'application/xml'}
    response = requests.request('PROPFIND', url, auth=auth, headers=headers, verify=False) # verify=False for local/self-signed
    response.raise_for_status()
    return response.text

def move(source_url, destination_url, auth):
    headers = {'Destination': destination_url}
    response = requests.request('MOVE', source_url, auth=auth, headers=headers, verify=False)
    response.raise_for_status()
    return response.status_code

def delete(url, auth):
    response = requests.delete(url, auth=auth, verify=False)
    response.raise_for_status()
    return response.status_code

def download_file(webdav_file_url, local_file_path, auth):
    with requests.get(webdav_file_url, auth=auth, stream=True, verify=False) as r:
        r.raise_for_status()
        os.makedirs(os.path.dirname(local_file_path), exist_ok=True)
        with open(local_file_path, 'wb') as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
    print(f"Downloaded: {webdav_file_url} to {local_file_path}")

def get_directory_contents(webdav_path, auth):
    """Parses PROPFIND XML to get directory contents."""
    xml_response = propfind(webdav_path, auth)
    root = ET.fromstring(xml_response)
    
    # Namespace dictionary for parsing
    ns = {
        'D': 'DAV:',
        'S': 'http://www.synology.com/ds/dav/0.1/' # Synology specific namespace if needed
    }

    contents = []
    # Find all 'response' elements which represent individual resources
    for response_elem in root.findall('D:response', ns):
        href = response_elem.find('D:href', ns)
        if href is not None:
            resource_path = href.text
            # Exclude the directory itself and only consider direct children
            # resource_path will be like /some/path/item/ or /some/path/item
            # webdav_path will be like /some/path/
            # Ensure it's a child by checking prefix and an extra slash
            if resource_path.strip('/') != webdav_path.strip('/') and resource_path.strip('/').startswith(webdav_path.strip('/') + '/'):
                displayname_elem = response_elem.find('D:propstat/D:prop/D:displayname', ns)
                displayname = displayname_elem.text if displayname_elem is not None else os.path.basename(resource_path.strip('/'))
                
                resourcetype_elem = response_elem.find('D:propstat/D:prop/D:resourcetype', ns)
                is_collection = resourcetype_elem is not None and resourcetype_elem.find('D:collection', ns) is not None
                
                contents.append({'path': resource_path, 'name': displayname, 'is_collection': is_collection})
    return contents

# Added global_dsm_source_path parameter
def process_folder(dsm_host, dsm_user, dsm_pass, dsm_source_folder, local_dest_folder, dry_run, global_dsm_source_path):
    auth = (dsm_user, dsm_pass)
    
    print(f"\n--- Processing DSM folder: {dsm_source_folder} ---")
    
    dsm_source_url_base = webdav_url(dsm_host, dsm_source_folder)
    
    # 1. Get contents of the DSM source folder
    try:
        items_in_dsm_source = get_directory_contents(dsm_source_url_base, auth)
    except requests.exceptions.HTTPError as e:
        print(f"Error accessing DSM folder {dsm_source_url_base}: {e}")
        return # Skip this folder if we can't read its contents

    parent_folder_name = os.path.basename(dsm_source_folder.strip('/'))
    
    video_files_to_move = []
    srt_files_to_move = [] # SRTs found within the specific video folder
    other_files = []

    for item in items_in_dsm_source:
        if item['is_collection']:
            continue # Only process files directly under this folder

        file_name = item['name']
        dsm_file_path = item['path'] # This is the full WebDAV path returned by PROPFIND

        if file_name.lower().endswith(('.mp4', '.mkv', '.avi', '.mov')):
            # Check for parent folder name similarity (e.g., FNS-164)
            if parent_folder_name.lower() in file_name.lower():
                video_files_to_move.append({'current_name': file_name, 'dsm_path': dsm_file_path})
            else:
                print(f"Found non-matching video file to delete (or process): {file_name}")
                if not dry_run:
                    try:
                        delete(webdav_url(dsm_host, dsm_file_path), auth)
                        print(f"Deleted: {file_name}")
                    except requests.exceptions.HTTPError as e:
                        print(f"Error deleting {file_name}: {e}")
                else:
                    print(f"DRY RUN: Would delete: {file_name}")
        elif file_name.lower().endswith('.srt'):
            if parent_folder_name.lower() in file_name.lower():
                srt_files_to_move.append({'current_name': file_name, 'dsm_path': dsm_file_path})
            else:
                print(f"Found non-matching SRT file (not handled) in video folder: {file_name}. Deleting from DSM.")
                # For this script, we assume non-matching SRTs in the video folder are also deleted
                if not dry_run:
                    try:
                        delete(webdav_url(dsm_host, dsm_file_path), auth)
                        print(f"Deleted non-matching SRT: {file_name}")
                    except requests.exceptions.HTTPError as e:
                        print(f"Error deleting non-matching SRT {file_name}: {e}")
                else:
                    print(f"DRY RUN: Would delete non-matching SRT: {file_name}")
        else:
            other_files.append({'current_name': file_name, 'dsm_path': dsm_file_path})

    # Handle main video file renaming and download
    if video_files_to_move:
        # Assuming there's only one main video to rename based on previous interaction
        main_video = video_files_to_move[0]
        ext = os.path.splitext(main_video['current_name'])[1]
        new_video_name = f"{parent_folder_name}{ext}"
        new_dsm_video_path = dsm_source_folder.rstrip('/') + '/' + quote(new_video_name) # Ensure path is correctly formed for WebDAV
        
        print(f"Renaming video: {main_video['current_name']} to {new_video_name}")
        if not dry_run:
            try:
                # WebDAV MOVE for renaming
                move(webdav_url(dsm_host, main_video['dsm_path']), webdav_url(dsm_host, new_dsm_video_path), auth)
                print(f"Renamed {main_video['current_name']} to {new_video_name}")
            except requests.exceptions.HTTPError as e:
                print(f"Error renaming {main_video['current_name']}: {e}")
                new_dsm_video_path = main_video['dsm_path'] # If rename fails, use original path for download
        else:
            print(f"DRY RUN: Would rename {main_video['current_name']} to {new_video_name}")
            new_dsm_video_path = main_video['dsm_path'] # For dry run, use original path for simulated download

        # Download the renamed (or original) video
        local_video_path = os.path.join(local_dest_folder, new_video_name)
        if not dry_run:
            try:
                download_file(webdav_url(dsm_host, new_dsm_video_path), local_video_path, auth)
            except requests.exceptions.HTTPError as e:
                print(f"Error downloading {new_video_name}: {e}")
        else:
            print(f"DRY RUN: Would download {new_video_name} to {local_video_path}")
    else:
        print("No main video file found to rename/download.")

    # Handle SRT file renaming, moving, and download from the video folder
    for srt_file in srt_files_to_move:
        ext = os.path.splitext(srt_file['current_name'])[1]
        new_srt_name = f"{parent_folder_name}{ext}"
        new_dsm_srt_path = dsm_source_folder.rstrip('/') + '/' + quote(new_srt_name) # Ensure path is correctly formed for WebDAV
        
        print(f"Renaming SRT: {srt_file['current_name']} to {new_srt_name}")
        if not dry_run:
            try:
                move(webdav_url(dsm_host, srt_file['dsm_path']), webdav_url(dsm_host, new_dsm_srt_path), auth)
                print(f"Renamed {srt_file['current_name']} to {new_srt_name}")
            except requests.exceptions.HTTPError as e:
                print(f"Error renaming {srt_file['current_name']}: {e}")
                new_dsm_srt_path = srt_file['dsm_path'] # If rename fails, use original path for download
        else:
            print(f"DRY RUN: Would rename {srt_file['current_name']} to {new_srt_name}")
            new_dsm_srt_path = srt_file['dsm_path'] # For dry run, use original path for simulated download
            
        local_srt_path = os.path.join(local_dest_folder, new_srt_name)
        if not dry_run:
            try:
                download_file(webdav_url(dsm_host, new_dsm_srt_path), local_srt_path, auth)
            except requests.exceptions.HTTPError as e:
                print(f"Error downloading {new_srt_name}: {e}")
        else:
            print(f"DRY RUN: Would download {new_srt_name} to {local_srt_path}")

    # --- NEW LOGIC: Search for SRT in global_dsm_source_path if none found in video folder ---
    if not srt_files_to_move: # If no SRT was found in the current video folder
        print(f"No matching SRT found in video folder {dsm_source_folder}. Searching in global source path {global_dsm_source_path}...")
        
        try:
            items_in_global_source = get_directory_contents(webdav_url(dsm_host, global_dsm_source_path), auth)
            found_parent_srt = False
            for item in items_in_global_source:
                if not item['is_collection'] and item['name'].lower().endswith('.srt'):
                    file_name = item['name']
                    # Check if the SRT file in the global source path matches the current video's folder name
                    if parent_folder_name.lower() in file_name.lower():
                        print(f"Found matching SRT in global source path: {file_name}. Downloading...")
                        # Download directly without renaming on DSM
                        local_srt_path = os.path.join(local_dest_folder, file_name)
                        if not dry_run:
                            try:
                                download_file(webdav_url(dsm_host, item['path']), local_srt_path, auth)
                                found_parent_srt = True
                            except requests.exceptions.HTTPError as e:
                                print(f"Error downloading SRT from global source path {file_name}: {e}")
                        else:
                            print(f"DRY RUN: Would download SRT from global source path {file_name} to {local_srt_path}")
            if not found_parent_srt:
                print(f"No matching SRT found in global source path {global_dsm_source_path} for {parent_folder_name}.")
        except requests.exceptions.HTTPError as e:
            print(f"Error accessing global DSM source path {global_dsm_source_path}: {e}")
    # --- END NEW LOGIC ---

    # Handle other files (for now, download them as is)
    for other_file in other_files:
        local_other_path = os.path.join(local_dest_folder, other_file['current_name'])
        if not dry_run:
            try:
                download_file(webdav_url(dsm_host, other_file['dsm_path']), local_other_path, auth)
            except requests.exceptions.HTTPError as e:
                print(f"Error downloading {other_file['current_name']}: {e}")
        else:
            print(f"DRY RUN: Would download {other_file['current_name']} to {local_other_path}")


    # After processing, delete the original DSM source folder
    if not dry_run:
        try:
            delete(webdav_url(dsm_host, dsm_source_folder), auth)
            print(f"Deleted original DSM folder: {dsm_source_folder}")
        except requests.exceptions.HTTPError as e:
            print(f"Error deleting DSM folder {dsm_source_folder}: {e}")
    else:
        print(f"DRY RUN: Would delete original DSM folder: {dsm_source_folder}")

def main(skill_config=None):
    args = parse_args_and_config(skill_config)

    # Create local destination base path
    today_folder_name = datetime.now().strftime("%Y%m%d")
    local_dest_full_path = os.path.join(args.local_dest_base_path, today_folder_name)
    os.makedirs(local_dest_full_path, exist_ok=True)
    print(f"Created local destination folder: {local_dest_full_path}")

    auth = (args.dsm_user, args.dsm_pass)
    dsm_source_path_base = args.dsm_source_path.rstrip('/') + '/' # Ensure it ends with a slash for PROPFIND

    # Get top-level folders in DSM source path
    try:
        top_level_items = get_directory_contents(webdav_url(args.dsm_host, dsm_source_path_base), auth)
    except requests.exceptions.HTTPError as e:
        print(f"Error accessing DSM source path {dsm_source_path_base}: {e}")
        return

    folders_to_process = [item['path'] for item in top_level_items if item['is_collection']]

    if not folders_to_process:
        print(f"No subfolders found in {dsm_source_path_base} to process.")
        return

    for folder_path in folders_to_process:
        # Construct local destination subfolder path (e.g., .../20260223/FNS-164)
        folder_name = os.path.basename(folder_path.strip('/'))
        local_sub_dest_folder = os.path.join(local_dest_full_path, folder_name)
        os.makedirs(local_sub_dest_folder, exist_ok=True)
        
        # Process each subfolder, downloading files into the local folder
        # Pass args.dsm_source_path as global_dsm_source_path
        process_folder(args.dsm_host, args.dsm_user, args.dsm_pass, folder_path, local_sub_dest_folder, args.dry_run, args.dsm_source_path)

        # After processing, try to get info and rename the local folder
        if not args.dry_run:
            print(f"\n--- Post-processing: Renaming local folder for {folder_name} ---")
            title = get_info_from_google(folder_name)
            if title:
                # Sanitize title to make it a valid folder name
                safe_title = re.sub(r'[<>:"/\\|?*]', '-', title).strip()
                new_folder_name = f"{folder_name}-{safe_title}"
                new_local_path = os.path.join(local_dest_full_path, new_folder_name)
                
                print(f"Renaming local folder: {local_sub_dest_folder} -> {new_local_path}")
                try:
                    os.rename(local_sub_dest_folder, new_local_path)
                    print("Local folder renamed successfully.")
                except OSError as e:
                    print(f"Error renaming local folder: {e}")
            else:
                print(f"No title found for {folder_name}, local folder not renamed.")
        else:
            print(f"DRY RUN: Would attempt to find title and rename local folder for {folder_name}.")


    print("\nAll specified DSM folders processed.")
    if args.dry_run:
        print("This was a DRY RUN. No actual changes were made on DSM or locally.")

if __name__ == "__main__":
    main()