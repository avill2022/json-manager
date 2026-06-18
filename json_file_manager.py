import json
import os
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any, Dict, List, Optional

import customtkinter as ctk
from dotenv import load_dotenv


load_dotenv()


SAVE_SUFFIX = os.getenv("SAVE_SUFFIX", "_copy")
AUTO_ID_FIELD = os.getenv("AUTO_ID_FIELD", "id")


class FileHandler:
    """Handles file operations: opening, validating, and saving JSON files."""

    @staticmethod
    def open_file(filepath: str) -> List[Dict[str, Any]]:
        """Open and validate a JSON file containing an array of objects."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")
        if not os.access(filepath, os.R_OK):
            raise PermissionError(f"No read permission: {filepath}")
        if os.path.getsize(filepath) == 0:
            raise ValueError("File is empty.")

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON: {e}")

        if not isinstance(data, list):
            raise ValueError("Root element must be an array.")

        if not all(isinstance(item, dict) for item in data):
            raise ValueError("All elements must be objects.")

        return data

    @staticmethod
    def save_copy(data: List[Dict[str, Any]], filepath: str) -> None:
        """Save data to a new JSON file."""
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
        except (OSError, PermissionError) as e:
            raise IOError(f"Failed to save file: {e}")


class DataManager:
    """Manages the dataset: CRUD operations, search, and change tracking."""

    def __init__(self):
        self.records: List[Dict[str, Any]] = []
        self.filtered_records: List[Dict[str, Any]] = []
        self.fields: List[str] = []
        self.filename: str = ""
        self._has_changes: bool = False

    @property
    def has_changes(self) -> bool:
        return self._has_changes

    def load(self, records: List[Dict[str, Any]], filename: str) -> None:
        """Load records into the manager."""
        self.records = records
        self.filename = filename
        self._detect_fields()
        self.filtered_records = list(self.records)
        self._has_changes = False

    def _detect_fields(self) -> None:
        """Detect all available fields across all records."""
        fields: set = set()
        for record in self.records:
            fields.update(record.keys())
        self.fields = sorted(fields)

    def get_next_id(self) -> Optional[int]:
        """Generate the next available ID."""
        if AUTO_ID_FIELD not in self.fields:
            return None
        ids = [
            record.get(AUTO_ID_FIELD)
            for record in self.records
            if isinstance(record.get(AUTO_ID_FIELD), int)
        ]
        return max(ids) + 1 if ids else 1

    def _check_duplicate_id(self, record: Dict[str, Any], exclude_index: Optional[int] = None) -> Optional[int]:
        """Check if a record has a duplicate ID. Returns the index of the duplicate if found."""
        if AUTO_ID_FIELD not in record:
            return None
        record_id = record.get(AUTO_ID_FIELD)
        for i, existing in enumerate(self.records):
            if exclude_index is not None and i == exclude_index:
                continue
            if existing.get(AUTO_ID_FIELD) == record_id:
                return i
        return None

    def add_record(self, record: Dict[str, Any]) -> None:
        """Add a new record."""
        dup = self._check_duplicate_id(record)
        if dup is not None:
            raise ValueError(f"Duplicate ID '{record.get(AUTO_ID_FIELD)}' at record index {dup}.")
        self.records.append(record)
        self._has_changes = True
        new_keys = set(record.keys()) - set(self.fields)
        if new_keys:
            self.fields = sorted(self.fields + list(new_keys))

    def delete_records(self, display_indices: List[int]) -> None:
        """Delete records by their indices in the current display."""
        actual_indices = [
            self.records.index(self.filtered_records[i]) for i in display_indices
        ]
        for idx in sorted(actual_indices, reverse=True):
            del self.records[idx]
        self._has_changes = True

    def update_record(self, display_index: int, field: str, value: Any) -> None:
        """Update a field in a record by display index."""
        record = self.filtered_records[display_index]
        actual_index = self.records.index(record)
        self.records[actual_index][field] = value
        self._has_changes = True

    def search(self, query: str) -> None:
        """Filter records by text across all fields."""
        if not query:
            self.filtered_records = list(self.records)
            return
        query_lower = query.lower()
        self.filtered_records = [
            rec
            for rec in self.records
            if any(
                str(v).lower().find(query_lower) != -1
                for v in rec.values()
            )
        ]


class AddEditDialog(ctk.CTkToplevel):
    """Dialog for adding or editing a record."""

    def __init__(self, parent: ctk.CTk, fields: List[str], title: str, record: Optional[Dict[str, Any]] = None):
        super().__init__(parent)
        self.fields = fields
        self.record = record
        self.result: Optional[Dict[str, Any]] = None

        self.title(title)
        self.geometry("450x400")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._build_form()

    def _build_form(self) -> None:
        """Build the form with entry fields for each data field."""
        self.entries: Dict[str, ctk.CTkEntry] = {}

        main = ctk.CTkScrollableFrame(self)
        main.pack(fill="both", expand=True, padx=10, pady=10)

        for field in self.fields:
            label = ctk.CTkLabel(main, text=field, font=ctk.CTkFont(weight="bold"))
            label.pack(anchor="w", pady=(5, 0))

            current_value = self.record.get(field) if self.record else ""
            display_value = self._value_to_display(current_value)
            var = ctk.StringVar(value=display_value)
            entry = ctk.CTkEntry(main, textvariable=var)
            entry.pack(fill="x", pady=(0, 5))
            self.entries[field] = entry

        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(fill="x", padx=10, pady=10)

        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy).pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Save", command=self._save).pack(side="right", padx=5)

    @staticmethod
    def _value_to_display(value: Any) -> str:
        """Convert a Python value to its display string."""
        if value is None:
            return ""
        if isinstance(value, bool):
            return str(value).lower()
        return str(value)

    def _parse_value(self, field: str, text: str) -> Any:
        """Parse user input back to the appropriate Python type."""
        orig = self.record.get(field) if self.record else None

        if orig is not None:
            if isinstance(orig, bool):
                return text.lower() == "true"
            if isinstance(orig, int):
                try:
                    return int(text) if text else 0
                except ValueError:
                    return text
            if isinstance(orig, float):
                try:
                    return float(text) if text else 0.0
                except ValueError:
                    return text
            if orig is None:
                return None if text == "" else text
            return text

        if text == "":
            return ""
        if text.lower() == "true":
            return True
        if text.lower() == "false":
            return False
        try:
            return int(text)
        except ValueError:
            try:
                return float(text)
            except ValueError:
                return text

    def _save(self) -> None:
        """Collect form data and close the dialog."""
        result: Dict[str, Any] = {}
        for field in self.fields:
            text = self.entries[field].get()
            result[field] = self._parse_value(field, text)
        self.result = result
        self.destroy()


class App(ctk.CTk):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.data_manager = DataManager()
        self.file_handler = FileHandler()

        self.title("JSON File Manager")
        self.geometry("1200x700")
        self.minsize(800, 500)
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self._build_ui()

    def _build_ui(self) -> None:
        """Build the user interface."""
        self._build_toolbar()
        self._build_main_area()
        self._build_status_bar()

    def _build_toolbar(self) -> None:
        """Build the toolbar with action buttons and search."""
        toolbar = ctk.CTkFrame(self)
        toolbar.pack(fill="x", padx=5, pady=(5, 0))

        self.btn_open = ctk.CTkButton(toolbar, text="Open JSON", command=self._open_file)
        self.btn_open.pack(side="left", padx=2)

        self.btn_add = ctk.CTkButton(toolbar, text="Add Record", command=self._add_record)
        self.btn_add.pack(side="left", padx=2)

        self.btn_delete = ctk.CTkButton(toolbar, text="Delete Record", command=self._delete_records)
        self.btn_delete.pack(side="left", padx=2)

        self.btn_save = ctk.CTkButton(toolbar, text="Save Copy", command=self._save_copy)
        self.btn_save.pack(side="left", padx=2)

        self.search_var = ctk.StringVar()
        self.search_var.trace("w", lambda *_: self._search())
        self.search_entry = ctk.CTkEntry(
            toolbar, placeholder_text="Search across all fields...", textvariable=self.search_var
        )
        self.search_entry.pack(side="right", padx=2, fill="x", expand=True)

    def _build_main_area(self) -> None:
        """Build the main area containing the data table."""
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(fill="both", expand=True, padx=5, pady=5)

        self.tree_frame = ctk.CTkFrame(self.main_frame)
        self.tree_frame.pack(fill="both", expand=True)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", rowheight=28, font=("Segoe UI", 12))
        style.configure("Treeview.Heading", font=("Segoe UI", 12, "bold"))

        self.tree_scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical")
        self.tree_scrollbar.pack(side="right", fill="y")

        self.tree = ttk.Treeview(
            self.tree_frame,
            show="headings",
            yscrollcommand=self.tree_scrollbar.set,
            selectmode="extended",
        )
        self.tree.pack(fill="both", expand=True)
        self.tree_scrollbar.config(command=self.tree.yview)

        self.tree.bind("<Double-1>", self._edit_record_dialog)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _build_status_bar(self) -> None:
        """Build the status bar with file info and change indicator."""
        status_bar = ctk.CTkFrame(self)
        status_bar.pack(fill="x", padx=5, pady=(0, 5))

        self.lbl_filename = ctk.CTkLabel(status_bar, text="No file loaded")
        self.lbl_filename.pack(side="left", padx=5)

        self.lbl_total = ctk.CTkLabel(status_bar, text="Total: 0")
        self.lbl_total.pack(side="left", padx=15)

        self.lbl_selected = ctk.CTkLabel(status_bar, text="Selected: 0")
        self.lbl_selected.pack(side="left", padx=15)

        self.lbl_changes = ctk.CTkLabel(status_bar, text="", text_color="orange")
        self.lbl_changes.pack(side="right", padx=5)

    def _update_table_columns(self, fields: List[str]) -> None:
        """Update the table columns to match the given fields."""
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = fields

        for field in fields:
            self.tree.heading(field, text=field)
            self.tree.column(field, width=120, minwidth=80)

    def _refresh_table(self) -> None:
        """Refresh the table with current filtered records."""
        self.tree.delete(*self.tree.get_children())

        for record in self.data_manager.filtered_records:
            values = []
            for f in self.data_manager.fields:
                v = record.get(f)
                if v is None:
                    values.append("null")
                elif isinstance(v, bool):
                    values.append(str(v).lower())
                else:
                    values.append(str(v))
            self.tree.insert("", "end", values=values)

        self._update_status()

    def _update_status(self) -> None:
        """Update the status bar displays."""
        name = Path(self.data_manager.filename).name if self.data_manager.filename else "No file loaded"
        self.lbl_filename.configure(text=name)
        self.lbl_total.configure(text=f"Total: {len(self.data_manager.records)}")

        selected_count = len(self.tree.selection()) if hasattr(self, "tree") else 0
        self.lbl_selected.configure(text=f"Selected: {selected_count}")

        self.lbl_changes.configure(
            text="Unsaved changes" if self.data_manager.has_changes else ""
        )

    def _open_file(self) -> None:
        """Open a JSON file via file dialog."""
        filepath = filedialog.askopenfilename(
            title="Open JSON File",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if not filepath:
            return

        try:
            records = self.file_handler.open_file(filepath)
            self.data_manager.load(records, filepath)
            self._update_table_columns(self.data_manager.fields)
            self._refresh_table()
        except (FileNotFoundError, PermissionError, ValueError) as e:
            messagebox.showerror("Error", str(e))

    def _add_record(self) -> None:
        """Open dialog to add a new record."""
        if not self.data_manager.fields:
            messagebox.showinfo("Info", "Please open a JSON file first.")
            return

        dialog = AddEditDialog(self, self.data_manager.fields, "Add Record")
        self.wait_window(dialog)

        if dialog.result is not None:
            next_id = self.data_manager.get_next_id()
            if next_id is not None and AUTO_ID_FIELD not in dialog.result:
                dialog.result[AUTO_ID_FIELD] = next_id
            try:
                self.data_manager.add_record(dialog.result)
                self._refresh_table()
            except ValueError as e:
                messagebox.showerror("Error", str(e))

    def _edit_record_dialog(self, event: object) -> None:
        """Open edit dialog for the double-clicked record."""
        selected = self.tree.selection()
        if not selected:
            return

        item = selected[0]
        index = self.tree.index(item)
        record = self.data_manager.filtered_records[index]

        dialog = AddEditDialog(self, self.data_manager.fields, "Edit Record", record)
        self.wait_window(dialog)

        if dialog.result is not None:
            for field, value in dialog.result.items():
                self.data_manager.update_record(index, field, value)
            self._refresh_table()

    def _delete_records(self) -> None:
        """Delete selected records after confirmation."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Info", "Please select records to delete.")
            return

        count = len(selected)
        if not messagebox.askyesno("Confirm Deletion", f"Delete {count} selected record(s)?\nThis action cannot be undone."):
            return

        indices = [self.tree.index(item) for item in selected]
        self.data_manager.delete_records(indices)
        self._refresh_table()

    def _save_copy(self) -> None:
        """Save a copy of the data to a new file."""
        if not self.data_manager.records:
            messagebox.showinfo("Info", "No data to save.")
            return

        if self.data_manager.filename:
            p = Path(self.data_manager.filename)
            suggested = p.stem + SAVE_SUFFIX + p.suffix
        else:
            suggested = "data_copy.json"

        filepath = filedialog.asksaveasfilename(
            title="Save Copy",
            initialfile=suggested,
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if not filepath:
            return

        try:
            self.file_handler.save_copy(self.data_manager.records, filepath)
            self.data_manager.has_changes = False
            self._update_status()
            messagebox.showinfo("Success", f"Saved to {filepath}")
        except IOError as e:
            messagebox.showerror("Error", str(e))

    def _search(self) -> None:
        """Filter records based on search query."""
        query = self.search_var.get()
        self.data_manager.search(query)
        self._refresh_table()

    def _on_select(self, event: object) -> None:
        """Handle treeview selection change."""
        self._update_status()


def main() -> None:
    """Application entry point."""
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
