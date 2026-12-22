from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
import tkinter as tk
from tkinter import messagebox


MAX_LOAN_DAYS = 7
FINE_PER_DAY = Decimal("2000.00")


def now_dt() -> datetime:
    return datetime.now()


def quantize_money(amount: Decimal) -> Decimal:
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass
class Genre:
    id: int
    name: str
    created_at: datetime = field(default_factory=now_dt)
    deleted_at: datetime | None = None


@dataclass
class Book:
    id: int
    title: str
    author: str
    publish_date: str  # YYYY-MM-DD
    stock: int
    created_at: datetime = field(default_factory=now_dt)
    deleted_at: datetime | None = None


@dataclass
class BookGenre:
    id: int
    book_id: int
    genre_id: int
    created_at: datetime = field(default_factory=now_dt)
    deleted_at: datetime | None = None


@dataclass
class Member:
    id: int
    name: str
    email: str
    created_at: datetime = field(default_factory=now_dt)
    deleted_at: datetime | None = None


@dataclass
class Borrowing:
    id: int
    member_id: int
    book_id: int
    borrow_date: datetime
    return_date: datetime | None = None
    fine: Decimal = Decimal("0.00")
    created_at: datetime = field(default_factory=now_dt)
    deleted_at: datetime | None = None

    @property
    def due_date(self) -> datetime:
        return self.borrow_date + timedelta(days=MAX_LOAN_DAYS)


class EsemkaLibraryRepository:
    """In-memory repository yang meniru aturan relasional + soft delete PRD."""

    def __init__(self) -> None:
        self.genres: list[Genre] = [
            Genre(1, "Fiction"),
            Genre(2, "Classics"),
            Genre(3, "Fantasy"),
            Genre(4, "Technology"),
        ]
        self.books: list[Book] = [
            Book(1, "Clean Code", "Robert C. Martin", "2008-08-01", 3),
            Book(2, "The Hobbit", "J.R.R. Tolkien", "1937-09-21", 2),
            Book(3, "1984", "George Orwell", "1949-06-08", 1),
            Book(4, "Buku Stok Habis", "Anonim", "2020-01-01", 0),
        ]
        self.book_genres: list[BookGenre] = [
            BookGenre(1, 1, 4),
            BookGenre(2, 2, 3),
            BookGenre(3, 3, 1),
            BookGenre(4, 3, 2),
            BookGenre(5, 4, 1),
        ]
        self.members: list[Member] = [
            Member(1, "Budi Santoso", "budi@example.com"),
            Member(2, "Siti Aminah", "siti@example.com"),
            Member(3, "Nufail Faris", "nufail@example.com"),
        ]
        # Contoh transaksi aktif yang sudah melewati batas 7 hari (untuk uji denda)
        past_borrow = now_dt() - timedelta(days=10)
        self.borrowings: list[Borrowing] = [
            Borrowing(
                id=1,
                member_id=1,
                book_id=3,
                borrow_date=past_borrow,
                return_date=None,
                fine=Decimal("0.00"),
            )
        ]
        self._next_borrow_id = 2

    def get_active_members(self) -> list[Member]:
        return [m for m in self.members if m.deleted_at is None]

    def get_active_books(self) -> list[Book]:
        return [b for b in self.books if b.deleted_at is None]

    def get_book_genres_label(self, book_id: int) -> str:
        genre_ids = {
            bg.genre_id for bg in self.book_genres
            if bg.book_id == book_id and bg.deleted_at is None
        }
        names = [
            g.name for g in self.genres
            if g.id in genre_ids and g.deleted_at is None
        ]
        return ", ".join(names) if names else "-"

    def search_member(self, query: str) -> Member | None:
        q = query.strip().lower()
        if not q:
            return None
        for m in self.get_active_members():
            if q in m.name.lower() or q in m.email.lower():
                return m
        return None

    def search_books(self, title_query: str) -> list[Book]:
        q = title_query.strip().lower()
        books = self.get_active_books()
        if not q:
            return books
        return [b for b in books if q in b.title.lower()]

    def calculate_overdue_and_fine(
        self, borrowing: Borrowing, reference_dt: datetime | None = None
    ) -> tuple[int, Decimal]:
        ref = borrowing.return_date or reference_dt or now_dt()
        overdue_days = max(0, (ref.date() - borrowing.due_date.date()).days)
        fine = quantize_money(Decimal(overdue_days) * FINE_PER_DAY)
        return overdue_days, fine

    def create_borrowing(self, member_id: int, book_id: int) -> tuple[bool, str]:
        member = next(
            (m for m in self.get_active_members() if m.id == member_id), None
        )
        if not member:
            return False, "Member tidak aktif atau tidak ditemukan."

        book = next((b for b in self.get_active_books() if b.id == book_id), None)
        if not book:
            return False, "Buku tidak ditemukan."
        if book.stock <= 0:
            return False, "Stok 0: peminjaman ditolak (zero-stock prevention)."

        borrow_dt = now_dt()
        book.stock -= 1

        record = Borrowing(
            id=self._next_borrow_id,
            member_id=member.id,
            book_id=book.id,
            borrow_date=borrow_dt,
            return_date=None,
            fine=Decimal("0.00"),
            created_at=borrow_dt,
            deleted_at=None,
        )
        self._next_borrow_id += 1
        self.borrowings.append(record)

        return (
            True,
            f"Peminjaman tercatat (#{record.id}).\n"
            f"Borrow Date : {record.borrow_date.strftime('%Y-%m-%d %H:%M')}\n"
            f"Due Date    : {record.due_date.strftime('%Y-%m-%d %H:%M')} (7 hari)\n"
            f"Stock Sisa  : {book.stock}",
        )

    def return_borrowing(self, borrowing_id: int) -> tuple[bool, str]:
        record = next(
            (r for r in self.borrowings if r.id == borrowing_id and r.deleted_at is None),
            None,
        )
        if not record:
            return False, "Transaksi peminjaman tidak ditemukan."
        if record.return_date is not None:
            return False, "Transaksi ini sudah dikembalikan."

        return_dt = now_dt()
        record.return_date = return_dt

        overdue_days, fine = self.calculate_overdue_and_fine(record, return_dt)
        record.fine = fine

        book = next((b for b in self.books if b.id == record.book_id), None)
        if book and book.deleted_at is None:
            book.stock += 1

        return (
            True,
            f"Pengembalian berhasil (#{record.id}).\n"
            f"Return Date : {return_dt.strftime('%Y-%m-%d %H:%M')}\n"
            f"Overdue     : {overdue_days} hari\n"
            f"Fine        : Rp {record.fine:,.2f}",
        )

    def soft_delete_borrowing(self, borrowing_id: int) -> tuple[bool, str]:
        record = next(
            (r for r in self.borrowings if r.id == borrowing_id and r.deleted_at is None),
            None,
        )
        if not record:
            return False, "Data sudah diarsipkan atau tidak ada."
        record.deleted_at = now_dt()
        return True, f"Transaksi #{borrowing_id} diarsipkan (soft delete)."

    def list_borrowings_for_member(self, member_id: int) -> list[dict]:
        rows = []
        for r in self.borrowings:
            if r.deleted_at is not None or r.member_id != member_id:
                continue
            book = next((b for b in self.books if b.id == r.book_id), None)
            overdue_days, live_fine = self.calculate_overdue_and_fine(r)
            fine_value = r.fine if r.return_date is not None else live_fine
            rows.append({
                "id": r.id,
                "title": book.title if book else f"Book #{r.book_id}",
                "borrow_date": r.borrow_date.strftime("%Y-%m-%d"),
                "due_date": r.due_date.strftime("%Y-%m-%d"),
                "return_date": r.return_date.strftime("%Y-%m-%d") if r.return_date else "-",
                "overdue_days": overdue_days,
                "fine": fine_value,
                "returned": r.return_date is not None,
            })
        return rows


class NewBorrowingDialog(tk.Toplevel):
    def __init__(self, parent: EsemkaLibraryBorrowingApp, member: Member) -> None:
        super().__init__(parent)
        self.parent = parent
        self.repo = parent.repo
        self.member = member
        self.title("EsemkaLibrary - New Borrowing")
        self.geometry("900x460")
        self.resizable(False, False)
        self.configure(bg="#F5F5F5")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self._build_ui()
        self.refresh_books("")

    def on_close(self) -> None:
        self.destroy()
        self.parent.deiconify()
        self.parent.refresh_borrowings()

    def _build_ui(self) -> None:
        tk.Label(
            self,
            text=f"New Borrowing — {self.member.name} (Max 7 Days)",
            font=("Segoe UI", 14, "bold"),
            bg="#F5F5F5",
        ).pack(pady=(16, 10))

        bar = tk.Frame(self, bg="#F5F5F5")
        bar.pack(fill="x", padx=24, pady=6)

        tk.Label(bar, text="Book Title", font=("Segoe UI", 10, "bold"), bg="#F5F5F5").pack(
            side="left", padx=(0, 12)
        )
        self.ent_query = tk.Entry(bar, font=("Segoe UI", 10))
        self.ent_query.pack(side="left", fill="x", expand=True, padx=(0, 10), ipady=3)
        self.ent_query.bind("<Return>", lambda _e: self.refresh_books(self.ent_query.get()))

        tk.Button(
            bar,
            text="Search",
            font=("Segoe UI", 9, "bold"),
            width=12,
            command=lambda: self.refresh_books(self.ent_query.get()),
        ).pack(side="left", ipady=2)

        frame = tk.Frame(self, bg="#FFFFFF", bd=1, relief="solid")
        frame.pack(fill="both", expand=True, padx=24, pady=14)

        headers = [
            ("Title", 26, True),
            ("Genres", 18, False),
            ("Author", 18, False),
            ("Publish", 12, False),
            ("Stock", 7, False),
            ("Action", 12, False),
        ]
        hdr = tk.Frame(frame, bg="#E6E6E6")
        hdr.pack(fill="x")
        for text, width, expand in headers:
            tk.Label(
                hdr,
                text=text,
                font=("Segoe UI", 9, "bold"),
                bg="#E6E6E6",
                anchor="w",
                padx=6,
                pady=6,
                relief="solid",
                bd=1,
                width=width,
            ).pack(side="left", fill="x", expand=expand)

        self.body = tk.Frame(frame, bg="#FFFFFF")
        self.body.pack(fill="both", expand=True)

    def refresh_books(self, query: str) -> None:
        for child in self.body.winfo_children():
            child.destroy()

        books = self.repo.search_books(query)
        if not books:
            tk.Label(
                self.body,
                text="Buku tidak ditemukan.",
                font=("Segoe UI", 9, "italic"),
                bg="#FFFFFF",
                pady=18,
            ).pack()
            return

        for idx, book in enumerate(books):
            bg = "#FFFFFF" if idx % 2 == 0 else "#F7F7F7"
            row = tk.Frame(self.body, bg=bg)
            row.pack(fill="x")

            genres_str = self.repo.get_book_genres_label(book.id)
            cols = [
                (book.title, 26, True),
                (genres_str, 18, False),
                (book.author, 18, False),
                (book.publish_date, 12, False),
                (str(book.stock), 7, False),
            ]
            for val, width, expand in cols:
                tk.Label(
                    row,
                    text=val,
                    font=("Segoe UI", 9),
                    bg=bg,
                    anchor="w",
                    padx=6,
                    pady=5,
                    relief="solid",
                    bd=1,
                    width=width,
                ).pack(side="left", fill="both", expand=expand)

            action = tk.Frame(row, bg=bg, relief="solid", bd=1, width=96)
            action.pack(side="left", fill="y")
            action.pack_propagate(False)

            state = "normal" if book.stock > 0 else "disabled"
            tk.Button(
                action,
                text="Borrow" if book.stock > 0 else "Out of Stock",
                font=("Segoe UI", 8, "bold"),
                state=state,
                command=lambda bid=book.id: self._handle_borrow(bid),
            ).pack(expand=True, fill="both", padx=3, pady=2)

    def _handle_borrow(self, book_id: int) -> None:
        ok, msg = self.repo.create_borrowing(self.member.id, book_id)
        if ok:
            messagebox.showinfo("Sukses", msg, parent=self)
            self.refresh_books(self.ent_query.get())
        else:
            messagebox.showwarning("Ditolak", msg, parent=self)


class EsemkaLibraryBorrowingApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.repo = EsemkaLibraryRepository()
        self.active_member: Member | None = None

        self.title("EsemkaLibrary - Circulation & Borrowing")
        self.geometry("980x520")
        self.resizable(False, False)
        self.configure(bg="#F5F5F5")

        self._build_ui()
        self._tick_clock()

    def _build_ui(self) -> None:
        tk.Label(
            self,
            text="EsemkaLibrary Management System",
            font=("Segoe UI", 16, "bold"),
            bg="#F5F5F5",
        ).pack(pady=(16, 8))

        member_box = tk.LabelFrame(
            self,
            text="Member Data",
            font=("Segoe UI", 9, "bold"),
            bg="#F5F5F5",
            padx=14,
            pady=10,
        )
        member_box.pack(fill="x", padx=24, pady=6)

        tk.Label(member_box, text="Name / Email", font=("Segoe UI", 10, "bold"), bg="#F5F5F5").pack(
            side="left", padx=(0, 12)
        )
        self.ent_member = tk.Entry(member_box, font=("Segoe UI", 10))
        self.ent_member.pack(side="left", fill="x", expand=True, padx=(0, 10), ipady=3)
        self.ent_member.bind("<Return>", lambda _e: self.on_search_member())

        tk.Button(
            member_box,
            text="Search",
            font=("Segoe UI", 9, "bold"),
            width=12,
            command=self.on_search_member,
        ).pack(side="left", ipady=2)

        self.lbl_member = tk.Label(
            member_box,
            text="Coba: Budi Santoso, Siti Aminah, Nufail Faris",
            font=("Segoe UI", 8, "italic"),
            bg="#F5F5F5",
            fg="#555555",
        )
        self.lbl_member.pack(side="left", padx=(12, 0))

        borrow_box = tk.LabelFrame(
            self,
            text="Borrowing Records (Fine: Rp 2.000 / day after 7 days)",
            font=("Segoe UI", 9, "bold"),
            bg="#F5F5F5",
            padx=12,
            pady=10,
        )
        borrow_box.pack(fill="both", expand=True, padx=24, pady=6)

        container = tk.Frame(borrow_box, bg="#FFFFFF", bd=1, relief="solid")
        container.pack(fill="both", expand=True)

        headers = [
            ("Title", 24, True),
            ("Borrow Date", 12, False),
            ("Due Date", 12, False),
            ("Return Date", 12, False),
            ("Overdue", 9, False),
            ("Fine (Rp)", 13, False),
            ("Action", 16, False),
        ]
        hdr = tk.Frame(container, bg="#E6E6E6")
        hdr.pack(fill="x")
        for text, width, expand in headers:
            tk.Label(
                hdr,
                text=text,
                font=("Segoe UI", 9, "bold"),
                bg="#E6E6E6",
                anchor="w",
                padx=5,
                pady=5,
                relief="solid",
                bd=1,
                width=width,
            ).pack(side="left", fill="x", expand=expand)

        self.rows_frame = tk.Frame(container, bg="#FFFFFF")
        self.rows_frame.pack(fill="both", expand=True)

        bottom = tk.Frame(self, bg="#F5F5F5")
        bottom.pack(fill="x", padx=24, pady=(10, 16))

        tk.Button(
            bottom,
            text="New Borrowing",
            font=("Segoe UI", 9, "bold"),
            width=16,
            command=self.on_open_new_borrowing,
        ).pack(side="left", ipady=3)

        self.lbl_clock = tk.Label(bottom, text="", font=("Segoe UI", 10, "bold"), bg="#F5F5F5")
        self.lbl_clock.pack(side="right")

    def on_search_member(self) -> None:
        member = self.repo.search_member(self.ent_member.get())
        if not member:
            self.active_member = None
            self.lbl_member.config(text="Member tidak ditemukan", fg="#B00020")
            self.refresh_borrowings()
            return
        self.active_member = member
        self.lbl_member.config(text=f"Aktif: {member.name} ({member.email})", fg="#1B5E20")
        self.refresh_borrowings()

    def on_open_new_borrowing(self) -> None:
        if not self.active_member:
            messagebox.showwarning("Pilih Member", "Cari dan pilih member terlebih dahulu.")
            return
        self.withdraw()
        NewBorrowingDialog(self, self.active_member)

    def on_return(self, borrowing_id: int) -> None:
        ok, msg = self.repo.return_borrowing(borrowing_id)
        messagebox.showinfo("Info", msg) if ok else messagebox.showwarning("Peringatan", msg)
        self.refresh_borrowings()

    def on_archive(self, borrowing_id: int) -> None:
        ok, msg = self.repo.soft_delete_borrowing(borrowing_id)
        messagebox.showinfo("Soft Delete", msg) if ok else messagebox.showwarning("Peringatan", msg)
        self.refresh_borrowings()

    def refresh_borrowings(self) -> None:
        for child in self.rows_frame.winfo_children():
            child.destroy()

        if not self.active_member:
            return

        rows = self.repo.list_borrowings_for_member(self.active_member.id)
        if not rows:
            tk.Label(
                self.rows_frame,
                text="Tidak ada transaksi aktif/riwayat untuk member ini.",
                font=("Segoe UI", 9, "italic"),
                bg="#FFFFFF",
                pady=18,
            ).pack()
            return

        for idx, r in enumerate(rows):
            bg = "#FFFFFF" if idx % 2 == 0 else "#F7F7F7"
            row = tk.Frame(self.rows_frame, bg=bg)
            row.pack(fill="x")

            overdue_fg = "#B00020" if r["overdue_days"] > 0 else "#000000"
            fine_str = f"{r['fine']:,.2f}"

            cols = [
                (r["title"], 24, True, "#000000"),
                (r["borrow_date"], 12, False, "#000000"),
                (r["due_date"], 12, False, "#000000"),
                (r["return_date"], 12, False, "#000000"),
                (f"{r['overdue_days']}d", 9, False, overdue_fg),
                (fine_str, 13, False, overdue_fg),
            ]
            for val, width, expand, fg in cols:
                tk.Label(
                    row,
                    text=val,
                    font=("Segoe UI", 9),
                    bg=bg,
                    fg=fg,
                    anchor="w",
                    padx=5,
                    pady=5,
                    relief="solid",
                    bd=1,
                    width=width,
                ).pack(side="left", fill="both", expand=expand)

            action = tk.Frame(row, bg=bg, relief="solid", bd=1, width=132)
            action.pack(side="left", fill="y")
            action.pack_propagate(False)

            if not r["returned"]:
                tk.Button(
                    action,
                    text="Return",
                    font=("Segoe UI", 8, "bold"),
                    command=lambda bid=r["id"]: self.on_return(bid),
                ).pack(side="left", expand=True, fill="both", padx=2, pady=2)

            tk.Button(
                action,
                text="Archive",
                font=("Segoe UI", 8),
                command=lambda bid=r["id"]: self.on_archive(bid),
            ).pack(side="left", expand=True, fill="both", padx=2, pady=2)

    def _tick_clock(self) -> None:
        self.lbl_clock.config(text=now_dt().strftime("%A, %d %B %Y %H:%M:%S"))
        self.after(1000, self._tick_clock)


if __name__ == "__main__":
    EsemkaLibraryBorrowingApp().mainloop()