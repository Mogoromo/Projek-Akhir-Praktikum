import os
import shelve
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox
import pandas as pd

# Lokasi file (otomatis mengikuti folder script ini)
folder = os.path.dirname(os.path.abspath(__file__))
file_excel = os.path.join(folder, "EsemkaLibrary_Data.xlsx")
file_shelve = os.path.join(folder, "esemka_library.data")

# Fungsi lambda untuk merapikan tanggal (Modul 8)
rapi_tgl = lambda val: "-" if pd.isna(val) or not str(val).strip() else pd.to_datetime(val).strftime("%Y-%m-%d")


# --- 1. BACA EXCEL & SIMPAN KE SHELVE (Modul 9) ---
def muat_excel():
    shelve_file = shelve.open(file_shelve)

    df_m = pd.read_excel(file_excel, "Members")
    df_b = pd.read_excel(file_excel, "Books")
    df_p = pd.read_excel(file_excel, "Borrowings")

    list_member = []
    for r in df_m.itertuples():
        if pd.isna(r.deleted_at):
            list_member.append({
                "id": int(r.id),
                "name": str(r.name),
                "email": str(r.email)
            })

    list_buku = []
    for r in df_b.itertuples():
        list_buku.append({
            "id": int(r.id),
            "title": str(r.title),
            "author": str(r.author),
            "genres": str(r.genres),
            "stock": int(r.stock)
        })

    list_pinjam = []
    for r in df_p.itertuples():
        denda = 0 if pd.isna(r.fine) else int(r.fine)
        list_pinjam.append({
            "id": int(r.id),
            "mid": int(r.member_id),
            "bid": int(r.book_id),
            "bd": rapi_tgl(r.borrow_date),
            "rd": rapi_tgl(r.return_date),
            "fine": denda,
            "del": 0
        })

    shelve_file["m"] = list_member
    shelve_file["b"] = list_buku
    shelve_file["p"] = list_pinjam
    shelve_file.close()


def akses_db(data_baru=None):
    # Jika file shelve belum ada, buat dari Excel dulu
    ada = False
    for ext in ("", ".db", ".dat", ".dir"):
        if os.path.exists(file_shelve + ext):
            ada = True
    if not ada:
        muat_excel()

    shelve_file = shelve.open(file_shelve)
    if data_baru is not None:
        shelve_file["m"] = data_baru["m"]
        shelve_file["b"] = data_baru["b"]
        shelve_file["p"] = data_baru["p"]

    hasil = {
        "m": shelve_file.get("m", []),
        "b": shelve_file.get("b", []),
        "p": shelve_file.get("p", [])
    }
    shelve_file.close()
    return hasil


# --- 2. JENDELA PINJAM BUKU (DENGAN SCROLLBAR) ---
def buka_pinjam(member):
    data = akses_db()
    win = tk.Toplevel(root)
    win.title("Pinjam - " + member["name"])
    win.geometry("760x360")

    bar = tk.Frame(win)
    bar.pack(fill="x", padx=8, pady=8)

    # Wadah untuk Canvas + Scrollbar
    wadah = tk.Frame(win)
    wadah.pack(fill="both", expand=1, padx=8, pady=(0, 8))

    canvas = tk.Canvas(wadah, highlightthickness=0)
    scrollbar = tk.Scrollbar(wadah, orient="vertical", command=canvas.yview)
    body = tk.Frame(canvas)

    # Agar area scroll otomatis menyesuaikan isi daftar buku
    body.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    canvas_window = canvas.create_window((0, 0), window=body, anchor="nw")
    # Agar lebar baris buku selalu penuh mengikuti lebar jendela
    canvas.bind(
        "<Configure>",
        lambda e: canvas.itemconfig(canvas_window, width=e.width)
    )

    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=1)
    scrollbar.pack(side="right", fill="y")

    # Dukungan scroll pakai roda mouse
    def scroll_mouse(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", scroll_mouse))
    canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

    cari_var = tk.StringVar()
    tk.Entry(bar, textvariable=cari_var, width=28).pack(side="left", padx=4)

    def ambil_buku(book_id):
        for buku in data["b"]:
            if buku["id"] == book_id:
                buku["stock"] = buku["stock"] - 1
                id_baru = max([x["id"] for x in data["p"]], default=0) + 1
                tgl_hari_ini = datetime.now().strftime("%Y-%m-%d")
                data["p"].append({
                    "id": id_baru,
                    "mid": member["id"],
                    "bid": book_id,
                    "bd": tgl_hari_ini,
                    "rd": "-",
                    "fine": 0,
                    "del": 0
                })
                akses_db(data)
                messagebox.showinfo("OK", f"Pinjam '{buku['title']}' berhasil!", parent=win)
                canvas.unbind_all("<MouseWheel>")
                win.destroy()
                refresh()
                break

    def tampil_buku():
        for widget in body.winfo_children():
            widget.destroy()

        kata = cari_var.get().lower()
        for buku in data["b"]:
            if kata in buku["title"].lower():
                if buku["stock"] < 1:
                    warna = "#FFCDD2"
                    teks_tombol = "Habis"
                    status_tombol = "disabled"
                else:
                    warna = "#FFFFFF"
                    teks_tombol = "Borrow"
                    status_tombol = "normal"

                baris = tk.Frame(body, bg=warna, bd=1, relief="solid")
                baris.pack(fill="x", pady=1)

                info_buku = f"{buku['title']} | {buku['genres']} | {buku['author']} | Stok: {buku['stock']}"
                tk.Label(baris, text=info_buku, bg=warna, anchor="w").pack(side="left", fill="x", expand=1, padx=4)
                tk.Button(
                    baris,
                    text=teks_tombol,
                    state=status_tombol,
                    command=lambda i=buku["id"]: ambil_buku(i)
                ).pack(side="right", padx=2)

        canvas.yview_moveto(0)

    tk.Button(bar, text="Search", command=tampil_buku).pack(side="left")
    win.protocol("WM_DELETE_WINDOW", lambda: (canvas.unbind_all("<MouseWheel>"), win.destroy()))
    tampil_buku()


# --- 3. TAMPILAN UTAMA ---
root = tk.Tk()
root.title("EsemkaLibrary")
root.geometry("860x440")

member_aktif = [None]

top = tk.Frame(root)
top.pack(fill="x", padx=12, pady=8)

tbl = tk.Frame(root, bg="#FFFFFF", bd=1, relief="solid")
tbl.pack(fill="both", expand=1, padx=12)

bot = tk.Frame(root)
bot.pack(fill="x", padx=12, pady=8)

ent = tk.Entry(top, width=26)
info = tk.Label(top, text="Cari member...", fg="#555")
jam = tk.Label(bot, font=("Segoe UI", 9, "bold"))
btn_new = tk.Button(bot, text="New Borrowing", state="disabled", command=lambda: buka_pinjam(member_aktif[0]))


def refresh():
    for widget in tbl.winfo_children():
        widget.destroy()

    if member_aktif[0] is None:
        btn_new.config(state="disabled")
        return

    data = akses_db()
    m = member_aktif[0]
    peta_buku = {}
    for b in data["b"]:
        peta_buku[b["id"]] = b["title"]

    baris_pinjam = []
    jumlah_aktif = 0
    for r in data["p"]:
        if r["mid"] == m["id"] and r["del"] == 0:
            baris_pinjam.append(r)
            if r["rd"] == "-":
                jumlah_aktif = jumlah_aktif + 1

    if jumlah_aktif < 3:
        btn_new.config(state="normal")
    else:
        btn_new.config(state="disabled")

    info.config(text=f"{m['name']} ({jumlah_aktif}/3 buku)", fg="green")

    for r in baris_pinjam:
        tgl_pinjam = datetime.strptime(r["bd"], "%Y-%m-%d")
        jatuh_tempo = tgl_pinjam + timedelta(days=7)

        if r["rd"] == "-":
            tgl_acuan = datetime.now()
        else:
            tgl_acuan = datetime.strptime(r["rd"], "%Y-%m-%d")

        selisih = (tgl_acuan.date() - jatuh_tempo.date()).days
        telat = max(0, selisih)

        if r["rd"] != "-":
            denda = r["fine"]
        else:
            denda = telat * 2000

        if r["rd"] == "-" and telat > 0:
            warna = "#FFCDD2"
        elif r["rd"] == "-" and jatuh_tempo.date() == datetime.now().date():
            warna = "#FFF9C4"
        else:
            warna = "#FFFFFF"

        f = tk.Frame(tbl, bg=warna, bd=1, relief="solid")
        f.pack(fill="x", pady=1)

        judul = peta_buku.get(r["bid"], "-")
        teks = f"{judul} | {r['bd']} -> {jatuh_tempo:%Y-%m-%d} | Kembali: {r['rd']} | Telat: {telat}h | Rp {denda:,}"
        tk.Label(f, text=teks, bg=warna, anchor="w").pack(side="left", fill="x", expand=1, padx=4)

        def aksi(rid, arsip=0):
            nd = akses_db()
            for x in nd["p"]:
                if x["id"] == rid:
                    if arsip == 1:
                        x["del"] = 1
                    else:
                        x["rd"] = datetime.now().strftime("%Y-%m-%d")
                        jt = datetime.strptime(x["bd"], "%Y-%m-%d") + timedelta(days=7)
                        hari_telat = max(0, (datetime.now().date() - jt.date()).days)
                        x["fine"] = hari_telat * 2000
                        for b in nd["b"]:
                            if b["id"] == x["bid"]:
                                b["stock"] = b["stock"] + 1
                        messagebox.showinfo("Kembali", f"Denda: Rp {x['fine']:,}")
                    break
            akses_db(nd)
            refresh()

        tk.Button(f, text="Archive", command=lambda i=r["id"]: aksi(i, 1)).pack(side="right", padx=2)
        if r["rd"] == "-":
            tk.Button(f, text="Return", command=lambda i=r["id"]: aksi(i, 0)).pack(side="right", padx=2)


def cari():
    q = ent.get().strip().lower()
    data = akses_db()
    ketemu = None
    for m in data["m"]:
        if q != "" and (q in m["name"].lower() or q in m["email"].lower()):
            ketemu = m
            break
    member_aktif[0] = ketemu
    if ketemu is None:
        info.config(text="Tidak ditemukan", fg="red")
    refresh()


def update_jam():
    jam.config(text=datetime.now().strftime("%A, %d %B %Y %H:%M:%S"))
    root.after(1000, update_jam)


def reload_data():
    muat_excel()
    refresh()


tk.Label(top, text="Member:").pack(side="left")
ent.pack(side="left", padx=4)
tk.Button(top, text="Search", command=cari).pack(side="left")
info.pack(side="left", padx=8)

btn_new.pack(side="left")
tk.Button(bot, text="Reload Excel", command=reload_data).pack(side="left", padx=6)
jam.pack(side="right")

ent.bind("<Return>", lambda e: cari())
update_jam()
root.mainloop()