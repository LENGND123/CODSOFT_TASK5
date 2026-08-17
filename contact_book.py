import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import re
from pathlib import Path
from datetime import datetime

DB_FILE = Path("contacts.db")


class ContactBookApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Contact Book - CodSoft Task 5")
        self.root.geometry("1100x700")
        self.root.minsize(950, 600)
        self.selected_id = None

        self.conn = sqlite3.connect(DB_FILE)
        self.conn.row_factory = sqlite3.Row
        self.create_database()
        self.setup_style()
        self.build_ui()
        self.load_contacts()
        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

    def create_database(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL,
                address TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT
            )
        """)
        self.conn.commit()

    def setup_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Title.TLabel", font=("Segoe UI", 24, "bold"))
        style.configure("Subtitle.TLabel", font=("Segoe UI", 10))
        style.configure("Section.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("TButton", font=("Segoe UI", 10), padding=8)
        style.configure("Treeview", font=("Segoe UI", 10), rowheight=32)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    def build_ui(self):
        header = ttk.Frame(self.root, padding=(25, 20, 25, 10))
        header.pack(fill="x")
        ttk.Label(header, text="CONTACT BOOK", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Manage your contacts easily - Add, View, Search, Update and Delete",
            style="Subtitle.TLabel"
        ).pack(anchor="w", pady=(4, 0))
        ttk.Separator(self.root).pack(fill="x", padx=25, pady=5)

        main = ttk.Frame(self.root, padding=25)
        main.pack(fill="both", expand=True)

        form = ttk.LabelFrame(main, text=" Contact Information ", padding=20)
        form.pack(side="left", fill="y", padx=(0, 15))

        self.name_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.address_var = tk.StringVar()

        fields = [
            ("Name", self.name_var),
            ("Phone Number", self.phone_var),
            ("Email", self.email_var),
            ("Address", self.address_var),
        ]

        for row, (label, variable) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=row*2, column=0, sticky="w", pady=(0, 5))
            ttk.Entry(form, textvariable=variable, width=32).grid(
                row=row*2+1, column=0, sticky="ew", pady=(0, 15)
            )

        form.columnconfigure(0, weight=1)
        ttk.Label(form, text="Actions", style="Section.TLabel").grid(
            row=8, column=0, sticky="w", pady=(5, 10)
        )

        buttons = [
            ("Add Contact", self.add_contact),
            ("Update Contact", self.update_contact),
            ("Delete Contact", self.delete_contact),
            ("Clear Form", self.clear_form),
            ("Export CSV", self.export_csv),
        ]
        for i, (text, command) in enumerate(buttons, start=9):
            ttk.Button(form, text=text, command=command).grid(
                row=i, column=0, sticky="ew", pady=4
            )

        right = ttk.Frame(main)
        right.pack(side="left", fill="both", expand=True)

        search_frame = ttk.LabelFrame(right, text=" Search Contact ", padding=12)
        search_frame.pack(fill="x", pady=(0, 12))

        self.search_var = tk.StringVar()
        ttk.Entry(search_frame, textvariable=self.search_var).pack(
            side="left", fill="x", expand=True, padx=(0, 10)
        )
        ttk.Button(search_frame, text="Search", command=self.search_contacts).pack(side="left", padx=3)
        ttk.Button(search_frame, text="Show All", command=self.show_all).pack(side="left", padx=3)

        table_frame = ttk.LabelFrame(right, text=" Contact List ", padding=10)
        table_frame.pack(fill="both", expand=True)

        columns = ("id", "name", "phone", "email", "address")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")

        headings = {"id":"ID", "name":"Name", "phone":"Phone Number", "email":"Email", "address":"Address"}
        widths = {"id":50, "name":150, "phone":140, "email":220, "address":230}

        for column in columns:
            self.tree.heading(column, text=headings[column])
            self.tree.column(column, width=widths[column], anchor="w")

        scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scroll_x = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(right, textvariable=self.status_var, relief="sunken", anchor="w", padding=6).pack(
            fill="x", pady=(10, 0)
        )

    @staticmethod
    def valid_name(name):
        return bool(re.fullmatch(r"[A-Za-z][A-Za-z .'-]{1,49}", name))

    @staticmethod
    def valid_phone(phone):
        return bool(re.fullmatch(r"[0-9+\-\s()]{7,20}", phone))

    @staticmethod
    def valid_email(email):
        return bool(re.fullmatch(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email))

    def get_form_data(self):
        name = self.name_var.get().strip()
        phone = self.phone_var.get().strip()
        email = self.email_var.get().strip()
        address = self.address_var.get().strip()

        if not self.valid_name(name):
            messagebox.showerror("Invalid Name", "Please enter a valid name.")
            return None
        if not self.valid_phone(phone):
            messagebox.showerror("Invalid Phone", "Please enter a valid phone number.")
            return None
        if not self.valid_email(email):
            messagebox.showerror("Invalid Email", "Please enter a valid email address.")
            return None
        if not address:
            messagebox.showerror("Invalid Address", "Address cannot be empty.")
            return None
        return name, phone, email, address

    def add_contact(self):
        data = self.get_form_data()
        if not data:
            return
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            self.conn.execute(
                "INSERT INTO contacts (name, phone, email, address, created_at) VALUES (?, ?, ?, ?, ?)",
                (*data, now)
            )
            self.conn.commit()
            self.clear_form()
            self.load_contacts()
            messagebox.showinfo("Success", "Contact added successfully.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Contact", "A contact with this phone number already exists.")

    def update_contact(self):
        if self.selected_id is None:
            messagebox.showwarning("Select Contact", "Please select a contact from the table first.")
            return
        data = self.get_form_data()
        if not data:
            return
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            self.conn.execute(
                "UPDATE contacts SET name=?, phone=?, email=?, address=?, updated_at=? WHERE id=?",
                (*data, now, self.selected_id)
            )
            self.conn.commit()
            self.clear_form()
            self.load_contacts()
            messagebox.showinfo("Success", "Contact updated successfully.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Phone", "Another contact already uses this phone number.")

    def delete_contact(self):
        if self.selected_id is None:
            messagebox.showwarning("Select Contact", "Please select a contact first.")
            return
        contact = self.conn.execute("SELECT name FROM contacts WHERE id=?", (self.selected_id,)).fetchone()
        if not contact:
            messagebox.showerror("Error", "Contact not found.")
            return
        if not messagebox.askyesno("Confirm Delete", f"Delete contact '{contact['name']}'?"):
            return
        self.conn.execute("DELETE FROM contacts WHERE id=?", (self.selected_id,))
        self.conn.commit()
        self.clear_form()
        self.load_contacts()
        messagebox.showinfo("Deleted", "Contact deleted successfully.")

    def load_contacts(self, keyword=None):
        for item in self.tree.get_children():
            self.tree.delete(item)

        if keyword:
            pattern = f"%{keyword}%"
            rows = self.conn.execute(
                "SELECT id,name,phone,email,address FROM contacts WHERE name LIKE ? OR phone LIKE ? ORDER BY name COLLATE NOCASE",
                (pattern, pattern)
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT id,name,phone,email,address FROM contacts ORDER BY name COLLATE NOCASE"
            ).fetchall()

        for row in rows:
            self.tree.insert("", "end", values=(row["id"], row["name"], row["phone"], row["email"], row["address"]))

        self.status_var.set(f"{len(rows)} contact(s) displayed.")

    def search_contacts(self):
        keyword = self.search_var.get().strip()
        self.load_contacts(keyword if keyword else None)

    def show_all(self):
        self.search_var.set("")
        self.load_contacts()

    def on_select(self, _event):
        selection = self.tree.selection()
        if not selection:
            return
        values = self.tree.item(selection[0], "values")
        self.selected_id = int(values[0])
        self.name_var.set(values[1])
        self.phone_var.set(values[2])
        self.email_var.set(values[3])
        self.address_var.set(values[4])
        self.status_var.set(f"Selected contact #{self.selected_id}: {values[1]}")

    def clear_form(self):
        self.selected_id = None
        self.name_var.set("")
        self.phone_var.set("")
        self.email_var.set("")
        self.address_var.set("")
        for item in self.tree.selection():
            self.tree.selection_remove(item)
        self.status_var.set("Form cleared.")

    def export_csv(self):
        rows = self.conn.execute(
            "SELECT id,name,phone,email,address,created_at,updated_at FROM contacts ORDER BY name COLLATE NOCASE"
        ).fetchall()
        if not rows:
            messagebox.showinfo("Export", "There are no contacts to export.")
            return

        filename = filedialog.asksaveasfilename(
            title="Export Contacts", defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")]
        )
        if not filename:
            return

        try:
            with open(filename, "w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(["ID","Name","Phone","Email","Address","Created At","Updated At"])
                for row in rows:
                    writer.writerow([row["id"],row["name"],row["phone"],row["email"],row["address"],row["created_at"],row["updated_at"] or ""])
            messagebox.showinfo("Export Complete", f"Contacts exported successfully.\n\n{filename}")
        except OSError as error:
            messagebox.showerror("Export Error", str(error))

    def close_app(self):
        self.conn.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    ContactBookApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
