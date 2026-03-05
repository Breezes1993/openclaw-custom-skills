#!/bin/bash

# A robust script to create an Apple Note from a file's content.

# --- Validation ---
# Check for correct number of arguments
if [ "$#" -ne 2 ]; then
    echo "Usage: $0 \"<Note Title>\" \"<File Path>\""
    echo "Error: Exactly two arguments are required."
    exit 1
fi

NOTE_TITLE="$1"
FILE_PATH="$2"

# Check if the file exists and is readable
if [ ! -r "$FILE_PATH" ]; then
    echo "Error: File not found or is not readable at '$FILE_PATH'"
    exit 1
fi

# --- Main Logic ---
# Use osascript with 'on run argv' to safely pass shell variables as arguments to the AppleScript.
# This avoids all the quoting and escaping hell we experienced before.
OUTPUT=$(osascript -e '
on run argv
    -- Assign arguments to variables for clarity
    set noteTitle to item 1 of argv
    set filePath to item 2 of argv

    -- Read the file content
    try
        set noteBody to (read POSIX file filePath as «class utf8»)
    on error err_msg
        return "AppleScript Error: Could not read file. Details: " & err_msg
    end try

    -- Tell Notes.app to create the note
    tell application "Notes"
        try
            set newNote to make new note with properties {name:noteTitle, body:noteBody}
            return "Success: Note created with ID " & id of newNote
        on error err_msg
            return "AppleScript Error: Could not create note. Details: " & err_msg
        end try
    end tell
end run
' "$NOTE_TITLE" "$FILE_PATH")

# --- Output ---
# Check the output from the script to determine success or failure
if [[ "$OUTPUT" == "Success:"* ]]; then
    echo "$OUTPUT"
    exit 0
else
    echo "Script failed."
    echo "Details: $OUTPUT"
    exit 1
fi
