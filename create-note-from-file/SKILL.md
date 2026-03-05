---
name: create-note-from-file
description: Creates an Apple Note from the contents of a text or HTML file. Uses AppleScript to ensure compatibility.
---

# Create Note from File

This skill provides a robust script to create a new note in Apple Notes using the content of a local file. It is designed to work around the limitations and inconsistencies of other CLI tools by using a reliable AppleScript-based method.

The note's body will be the full content of the specified file. This works well for both plain text and HTML files (Apple Notes will render the HTML).

## Usage

To use this skill, execute the `create_note.sh` script located in the `scripts/` directory.

The script requires two arguments:
1.  **Note Title**: The title for the new note (should be in quotes if it contains spaces).
2.  **File Path**: The absolute path to the file containing the note's content.

### Example

```bash
skills/create-note-from-file/scripts/create_note.sh "My Awesome Note" "/Users/me/Documents/note.txt"
```

This command will create a new note in Apple Notes with the title "My Awesome Note" and the body containing the content from `/Users/me/Documents/note.txt`.
