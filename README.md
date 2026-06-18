# JSON File Manager

A Python desktop application for managing and editing JSON files containing arrays of objects.

Built with **CustomTkinter** for a modern graphical interface.

## Features

- Open and validate JSON files (arrays of objects)
- View all records in a scrollable table with auto-detected fields
- Add new records with auto-ID generation
- Edit existing records via double-click
- Delete one or more records with confirmation
- Search and filter records across all fields
- Save modified data to a new file (original never overwritten)
- Status bar with filename, record count, and unsaved changes indicator

## Dependencies

- Python 3.11+
- [customtkinter](https://github.com/TomSchimansky/CustomTkinter) >= 5.2.2
- [python-dotenv](https://github.com/theskumar/python-dotenv) >= 1.0.1

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd json-manager
```

### 2. Set up environment variables

Copy or edit the `.env` file:

```
SAVE_SUFFIX=_copy
AUTO_ID_FIELD=id
```

- `SAVE_SUFFIX`: suffix appended to the original filename when suggesting a save copy (default: `_copy`)
- `AUTO_ID_FIELD`: field name used for auto-ID generation (default: `id`). Set to empty to disable.

### 3. Install dependencies

```bash
pip install -r requirement.txt
```

Or install manually:

```bash
pip install customtkinter python-dotenv
```

### 4. Run the application

```bash
python json_file_manager.py
```

## Usage

1. Click **Open JSON** to load a JSON file containing an array of objects.
2. View all records in the table. Fields are detected automatically.
3. Use **Add Record** to insert a new object. The next ID is auto-generated if `AUTO_ID_FIELD` is configured.
4. Double-click a row to edit its values.
5. Select one or more rows and click **Delete Record** to remove them.
6. Use the search box to filter records across all fields.
7. Click **Save Copy** to export the modified dataset to a new file.

## Nix (NixOS)

If using Nix, enter the development shell:

```bash
nix develop
```

Then run the application:

```bash
python json_file_manager.py
```
