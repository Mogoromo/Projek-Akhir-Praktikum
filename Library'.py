import os, shelve, tkinter as tk
from datetime import datetime as dt, timedelta as td
from tkinter import messagebox as mb
import pandas as pd

B = os.path.dirname(os.path.abspath(__file__))
XL, DB = os.path.join(B, "EsemkaLibrary_Data.xlsx"), os.path.join(B, "esemka_library.data")
ft = lambda v: "-" if pd.isna(v) or not str(v).strip() else pd.to_datetime(v).strftime("%Y-%m-%d")

def load():
    with shelve.open(DB) as f:
        f["m"] = [{"id": int(r.id), "name": str(r.name), "email": str(r.email)} for r in pd.read_excel(XL, "Members").itertuples() if pd.isna(r.deleted_at)]
        f["b"] = [{"id": int(r.id), "title": str(r.title), "author": str(r.author), "genres": str(r.genres), "stock": int(r.stock)} for r in pd.read_excel(XL, "Books").itertuples()]
        f["p"] = [{"id": int(r.id), "mid": int(r.member_id), "bid": int(r.book_id), "bd": ft(r.borrow_date), "rd": ft(r.return_date), "fine": 0 if pd.isna(r.fine) else int(r.fine), "del": 0} for r in pd.read_excel(XL, "Borrowings").itertuples()]

def db(save=None):
    if not any(os.path.exists(DB + e) for e in ("", ".db", ".dat", ".dir")): load()
    with shelve.open(DB) as f:
        if save: f.update(save)
        return dict(f)

def pinjam_win(m):
    d, w, q = db(), tk.Toplevel(root), tk.StringVar()
    w.title(f"Pinjam - {m['name']}"); w.geometry("760x360")
    bar, body = tk.Frame(w), tk.Frame(w); bar.pack(fill="x", padx=8, pady=8); body.pack(fill="both", expand=1, padx=8)
    tk.Entry(bar, textvariable=q, width=28).pack(side="left", padx=4)
    def ambil(bid):
        bk = next(x for x in d["b"] if x["id"] == bid); bk["stock"] -= 1
        d["p"].append({"id": max([x["id"] for x in d["p"]], default=0) + 1, "mid": m["id"], "bid": bid, "bd": f"{dt.now():%Y-%m-%d}", "rd": "-", "fine": 0, "del": 0})
        db(d); mb.showinfo("OK", f"Pinjam '{bk['title']}' berhasil!", parent=w); w.destroy(); refresh()
    def show():
        [c.destroy() for c in body.winfo_children()]
        for b in [x for x in d["b"] if q.get().lower() in x["title"].lower()]:
            bg = "#FFCDD2" if b["stock"] < 1 else "#FFF"
            r = tk.Frame(body, bg=bg, bd=1, relief="solid"); r.pack(fill="x", pady=1)
            tk.Label(r, text=f"{b['title']} | {b['genres']} | {b['author']} | Stok: {b['stock']}", bg=bg, anchor="w").pack(side="left", fill="x", expand=1, padx=4)
            tk.Button(r, text="Borrow" if b["stock"] else "Habis", state="normal" if b["stock"] else "disabled", command=lambda i=b["id"]: ambil(i)).pack(side="right", padx=2)
    tk.Button(bar, text="Search", command=show).pack(side="left"); show()

root, cur = tk.Tk(), [None]; root.title("EsemkaLibrary"); root.geometry("860x440")
top, tbl, bot = tk.Frame(root), tk.Frame(root, bg="#FFF", bd=1, relief="solid"), tk.Frame(root)
top.pack(fill="x", padx=12, pady=8); tbl.pack(fill="both", expand=1, padx=12); bot.pack(fill="x", padx=12, pady=8)
ent, info, jam = tk.Entry(top, width=26), tk.Label(top, text="Cari member...", fg="#555"), tk.Label(bot, font=("Segoe UI", 9, "bold"))
btn = tk.Button(bot, text="New Borrowing", state="disabled", command=lambda: pinjam_win(cur[0]))

def refresh():
    [c.destroy() for c in tbl.winfo_children()]
    if not cur[0]: return btn.config(state="disabled")
    d, m = db(), cur[0]; bm = {b["id"]: b["title"] for b in d["b"]}
    rows = [r for r in d["p"] if r["mid"] == m["id"] and not r["del"]]
    akt = sum(r["rd"] == "-" for r in rows); btn.config(state="normal" if akt < 3 else "disabled")
    info.config(text=f"{m['name']} ({akt}/3 buku)", fg="green")
    for r in rows:
        due = dt.strptime(r["bd"], "%Y-%m-%d") + td(days=7)
        telat = max(0, ((dt.now() if r["rd"] == "-" else dt.strptime(r["rd"], "%Y-%m-%d")).date() - due.date()).days)
        denda = r["fine"] if r["rd"] != "-" else telat * 2000
        bg = "#FFCDD2" if r["rd"] == "-" and telat else ("#FFF9C4" if r["rd"] == "-" and due.date() == dt.now().date() else "#FFF")
        f = tk.Frame(tbl, bg=bg, bd=1, relief="solid"); f.pack(fill="x", pady=1)
        tk.Label(f, text=f"{bm.get(r['bid'], '-')} | {r['bd']} → {due:%Y-%m-%d} | Kembali: {r['rd']} | Telat: {telat}h | Rp {denda:,}", bg=bg, anchor="w").pack(side="left", fill="x", expand=1, padx=4)
        def act(rid, arc=0):
            nd = db(); x = next(i for i in nd["p"] if i["id"] == rid)
            if arc: x["del"] = 1
            else:
                x["rd"] = f"{dt.now():%Y-%m-%d}"
                x["fine"] = max(0, (dt.now().date() - (dt.strptime(x["bd"], "%Y-%m-%d") + td(days=7)).date()).days) * 2000
                next(b for b in nd["b"] if b["id"] == x["bid"])["stock"] += 1
                mb.showinfo("Kembali", f"Denda: Rp {x['fine']:,}")
            db(nd); refresh()
        tk.Button(f, text="Archive", command=lambda i=r["id"]: act(i, 1)).pack(side="right", padx=2)
        if r["rd"] == "-": tk.Button(f, text="Return", command=lambda i=r["id"]: act(i)).pack(side="right", padx=2)

def cari():
    q = ent.get().strip().lower()
    cur[0] = next((m for m in db()["m"] if q and (q in m["name"].lower() or q in m["email"].lower())), None)
    if not cur[0]: info.config(text="Tidak ditemukan", fg="red")
    refresh()

tick = lambda: (jam.config(text=f"{dt.now():%A, %d %B %Y %H:%M:%S}"), root.after(1000, tick))
tk.Label(top, text="Member:").pack(side="left"); ent.pack(side="left", padx=4); tk.Button(top, text="Search", command=cari).pack(side="left"); info.pack(side="left", padx=8)
btn.pack(side="left"); tk.Button(bot, text="Reload Excel", command=lambda: [load(), refresh()]).pack(side="left", padx=6); jam.pack(side="right")
ent.bind("<Return>", lambda e: cari()); tick(); root.mainloop()