---
name: dsm-organize
description: Automates organizing media files from Synology DSM via WebDAV, transferring to local, and cleaning up original DSM folders. Use for recursive processing, file renaming, conditional deletion, subtitle handling, and local transfer.
---

# dsm-organize Skill

This skill automates the process of organizing media files from your Synology DSM (DiskStation Manager) via WebDAV, transferring them to a local machine, and cleaning up the original DSM folders.

## Features

-   **Recursive Processing:** Iterates through subfolders within a specified DSM source path.
-   **File Renaming:** Renames video and subtitle files within each subfolder to match the parent folder's name.
-   **Conditional Deletion:** Deletes video files that do not match the parent folder's name (based on similarity).
-   **Subtitle Handling:** Finds, renames, and moves SRT subtitle files into their corresponding media folders.
-   **Local Transfer:** Downloads processed files from DSM to a new, date-stamped folder on your local machine.
-   **DSM Cleanup:** Deletes the original processed folders from DSM after successful transfer.
-   **Dry Run Mode:** Allows you to simulate the operation without making any actual changes.

## Usage

This skill can be invoked with all parameters provided via the command line, or by configuring default values in your `openclaw.json` for `--dsm-host` and `--dsm-user`.

### Command Line Example

\`\`\`
dsm-organize \\
  --dsm-host <DSM_WEBDAV_HOST> \\
  --dsm-user <DSM_USERNAME> \\
  --dsm-pass <DSM_PASSWORD> \\
  --dsm-source-path <DSM_SOURCE_PATH> \\
  --local-dest-base-path <LOCAL_DEST_BASE_PATH> \\
  [--dry-run]
\`\`\`

### Parameters

-   \`--dsm-host\`: The IP address or hostname and port of your DSM's WebDAV service (e.g., `192.168.3.199:50005`). **(Optional if configured in `openclaw.json`)**
-   \`--dsm-user\`: Your DSM username for WebDAV access. **(Optional if configured in `openclaw.json`)**
-   \`--dsm-pass\` (Required): Your DSM password for WebDAV access. **Strongly recommended to be provided via 1Password CLI or environment variable.**
-   \`--dsm-source-path\` (Required): The base path on DSM where your media folders are located (e.g., `/Download/complete/`). This path should contain the subfolders you wish to process.
-   \`--local-dest-base-path\` (Required): The base path on your local machine where the processed DSM folders will be moved. A date-stamped folder (`YYYYMMDD`) will be created under this path for each run (e.g., `/Volumes/2T/docker/Jellyfin/`).
-   \`--dry-run\` (Optional): If set, the script will simulate all operations and print what it *would* do, without making any actual changes on DSM or your local machine.

### Configuration in \`openclaw.json\`

You can set default values for `dsm_host` and `dsm_user` in your OpenClaw configuration file (`openclaw.json`) under the `skills.entries` section. This way, you don't need to specify them every time you run the skill.

Example `openclaw.json` snippet:

\`\`\`json
{
  "skills": {
    "entries": {
      "dsm-organize": {
        "config": {
          "dsm_host": "192.168.3.199:50005",
          "dsm_user": "breezes1993"
        }
      }
    }
  }
}
\`\`\`

When configured like this, you can run the skill with fewer command-line arguments:

\`\`\`
dsm-organize \\
  --dsm-pass <DSM_PASSWORD> \\
  --dsm-source-path /Download/complete/ \\
  --local-dest-base-path /Volumes/2T/docker/Jellyfin/
\`\`\`

### Handling \`dsm-pass\` with 1Password

For enhanced security, it is highly recommended to retrieve your `dsm-pass` from 1Password and pass it as an argument using the `op` CLI.

Example (assuming you have `1Password` CLI (`op`) configured and a vault item for DSM credentials):

\`\`\`bash
# Replace 'YourVault' and 'DSM Credentials' with your actual vault and item names
DSM_PASSWORD=$(op read "op://YourVault/DSM Credentials/password")

dsm-organize \\
  --dsm-pass "$DSM_PASSWORD" \\
  --dsm-source-path /Download/complete/ \\
  --local-dest-base-path /Volumes/2T/docker/Jellyfin/
\`\`\`

## Example (Full Command Line)

\`\`\`
dsm-organize \\
  --dsm-host 192.168.3.199:50005 \\
  --dsm-user breezes1993 \\
  --dsm-pass YourSecurePassword \\
  --dsm-source-path /Download/complete/ \\
  --local-dest-base-path /Volumes/2T/docker/Jellyfin/ \\
  --dry-run
\`\`\`

## Logic Overview

1.  **Local Folder Creation:** A new folder named `YYYYMMDD` (today's date) is created under `local-dest-base-path` on your local machine.
2.  **DSM Source Scan:** The skill lists all top-level folders within `dsm-source-path` on DSM.
3.  **Folder Iteration:** For each detected subfolder on DSM (e.g., `FNS-164/` within `/Download/complete/`):
    *   A corresponding subfolder is created in the local date-stamped destination (e.g., `/Volumes/2T/docker/Jellyfin/20260223/FNS-164/`).
    *   **File Analysis & Action:**
        *   **Deletion:** Video files (e.g., `.mp4`, `.mkv`) whose names do *not* contain the parent folder's name (case-insensitive) are deleted from DSM.
        *   **Video Renaming & Download:** The primary video file (whose name *does* contain the parent folder's name) is renamed to match the parent folder's name (e.g., `FNS-164.mp4`) on DSM, then downloaded to the local subfolder.
        *   **SRT Renaming & Download:** SRT subtitle files whose names contain the parent folder's name are renamed (e.g., `FNS-164.srt`) on DSM, then downloaded to the local subfolder.
        *   **Other Files:** Any other files are downloaded as-is.
    *   **DSM Cleanup:** After all contents of a DSM subfolder are successfully processed and downloaded to local, the original DSM subfolder itself is deleted.

## Important Notes

-   **Security:** This skill handles sensitive credentials and performs destructive actions (file deletion). Ensure you trust the environment and the script before execution.
-   **Permissions:** The DSM user provided must have read, write, move, and delete permissions on the specified `dsm-source-path` and its contents via WebDAV.
-   **WebDAV Access:** Ensure your DSM's WebDAV service is enabled and accessible from where OpenClaw is running.
-   **Error Handling:** The script includes basic error handling for network requests and file operations.
-   **File Encoding:** The script uses `urllib.parse.quote` to handle potential special characters in WebDAV paths.
-   **`verify=False`:** For `requests` calls, `verify=False` is used to ignore SSL certificate warnings, which can be common with local DSM setups using self-signed certificates. In a production environment, consider proper certificate validation.
