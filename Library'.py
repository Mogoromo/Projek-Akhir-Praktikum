import tkinter as tk
from datetime import datetime


# ==========================================
# FORM 2: NEW BORROWING FORM (UI ONLY)
# ==========================================
class NewBorrowingForm(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("ESEMKA Library - New Borrowing Form")
        self.geometry("820x460")
        self.resizable(False, False)
        self.configure(bg="#F5F5F5")

        # Saat form ini ditutup lewat tombol X, tampilkan kembali Main Form
        self.protocol("WM_DELETE_WINDOW", self.close_form)

        self.build_ui()

    def close_form(self):
        self.destroy()
        self.parent.deiconify()  # Tampilkan kembali Main Form

    def build_ui(self):
        # Judul
        tk.Label(
            self, text="New Borrowing",
            font=("Segoe UI", 16, "bold"), bg="#F5F5F5"
        ).pack(pady=(20, 15))

        # Baris Pencarian Buku
        search_frame = tk.Frame(self, bg="#F5F5F5")
        search_frame.pack(fill="x", padx=30, pady=5)

        tk.Label(
            search_frame, text="Book Title",
            font=("Segoe UI", 10, "bold"), bg="#F5F5F5"
        ).pack(side="left", padx=(0, 20))

        self.txt_search = tk.Entry(search_frame, font=("Segoe UI", 10))
        self.txt_search.pack(side="left", fill="x", expand=True, padx=(0, 10), ipady=3)

        tk.Button(
            search_frame, text="Search",
            font=("Segoe UI", 9, "bold"), width=12
        ).pack(side="left", ipady=2)

        # Area Tabel Kosong
        table_border = tk.Frame(self, bg="#000000", bd=1)
        table_border.pack(fill="both", expand=True, padx=30, pady=(15, 25))

        table_container = tk.Frame(table_border, bg="#A0A0A0")
        table_container.pack(fill="both", expand=True)

        headers = [
            ("Title", 26, True),
            ("Genre", 30, True),
            ("Author", 16, False),
            ("Publish Date", 18, False),
            ("Stock", 8, False),
            ("Action", 10, False),
        ]

        header_frame = tk.Frame(table_container, bg="#FFFFFF")
        header_frame.pack(fill="x")

        for text, width, expand in headers:
            lbl = tk.Label(
                header_frame, text=text, font=("Segoe UI", 9, "bold"),
                bg="#FFFFFF", anchor="w", padx=6, pady=6,
                relief="solid", bd=1, width=width
            )
            lbl.pack(side="left", fill="x", expand=expand)

        tk.Frame(table_container, bg="#A0A0A0").pack(fill="both", expand=True)


# ==========================================
# FORM 1: MAIN FORM (UI ONLY)
# ==========================================
class EsemkaLibraryUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ESEMKA Library")
        self.geometry("820x480")
        self.resizable(False, False)
        self.configure(bg="#F5F5F5")

        self.build_ui()
        self.update_clock()

    def open_new_borrowing(self):
        self.withdraw()  # Sembunyikan Main Form
        NewBorrowingForm(self)

    def build_ui(self):
        # Header Judul
        tk.Label(
            self, text="ESEMKA Library Management System",
            font=("Segoe UI", 16, "bold"), bg="#F5F5F5"
        ).pack(pady=(20, 10))

        # GroupBox: Member Data
        member_group = tk.LabelFrame(
            self, text="Member Data", font=("Segoe UI", 9, "bold"),
            bg="#F5F5F5", padx=15, pady=12
        )
        member_group.pack(fill="x", padx=25, pady=(5, 10))

        tk.Label(
            member_group, text="Name", font=("Segoe UI", 10, "bold"),
            bg="#F5F5F5"
        ).pack(side="left", padx=(5, 25))

        self.txt_name = tk.Entry(member_group, font=("Segoe UI", 10))
        self.txt_name.pack(side="left", fill="x", expand=True, padx=(0, 15), ipady=3)

        tk.Button(
            member_group, text="Search",
            font=("Segoe UI", 9, "bold"), width=12
        ).pack(side="left", ipady=2)

        # GroupBox: Borrowing Data
        borrow_group = tk.LabelFrame(
            self, text="Borrowing Data", font=("Segoe UI", 9, "bold"),
            bg="#F5F5F5", padx=12, pady=12
        )
        borrow_group.pack(fill="both", expand=True, padx=25, pady=5)

        table_border = tk.Frame(borrow_group, bg="#000000", bd=1)
        table_border.pack(fill="both", expand=True)

        table_container = tk.Frame(table_border, bg="#A0A0A0")
        table_container.pack(fill="both", expand=True)

        headers = [
            ("Title", 32, True),
            ("Borrow Date", 18, False),
            ("Due Date", 18, False),
            ("Overdue Day(s)", 16, False),
            ("Action", 11, False),
        ]

        header_frame = tk.Frame(table_container, bg="#FFFFFF")
        header_frame.pack(fill="x")

        for text, width, expand in headers:
            lbl = tk.Label(
                header_frame, text=text, font=("Segoe UI", 9, "bold"),
                bg="#FFFFFF", anchor="w", padx=6, pady=5,
                relief="solid", bd=1, width=width
            )
            lbl.pack(side="left", fill="x", expand=expand)

        tk.Frame(table_container, bg="#A0A0A0").pack(fill="both", expand=True)

        # Bagian Bawah: Tombol New Borrowing & Jam Live
        bottom_frame = tk.Frame(self, bg="#F5F5F5")
        bottom_frame.pack(fill="x", padx=25, pady=(12, 18))

        self.btn_new_borrow = tk.Button(
            bottom_frame, text="New Borrowing",
            font=("Segoe UI", 9, "bold"), width=16,
            command=self.open_new_borrowing  # Panggil fungsi hide & open
        )
        self.btn_new_borrow.pack(side="left", ipady=3)

        self.lbl_clock = tk.Label(
            bottom_frame, text="", font=("Segoe UI", 10, "bold"),
            bg="#F5F5F5"
        )
        self.lbl_clock.pack(side="right")

    def update_clock(self):
        now_str = datetime.now().strftime("%A, %d %B %Y %H:%M:%S")
        self.lbl_clock.config(text=now_str)
        self.after(1000, self.update_clock)


if __name__ == "__main__":
    app = EsemkaLibraryUI()
    app.mainloop()