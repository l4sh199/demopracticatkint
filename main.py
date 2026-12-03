import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

FOLDER = Path(__file__).resolve().parent


def load_products():
    db = sqlite3.connect((FOLDER / "tropa.db").as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        return db.execute("SELECT * FROM catalog ORDER BY article").fetchall()
    finally:
        db.close()


def thumbnail(path, size):
    if not path.is_file():
        path = FOLDER / "picture.png"
    image = tk.PhotoImage(file=str(path))
    step = max(1, (max(image.width(), image.height()) + size - 1) // size)
    return image.subsample(step)


def show_catalog(root, products):
    root.title("Тропа — каталог снаряжения")
    root.geometry("900x620")
    root.minsize(660, 400)
    root.configure(bg="white")
    root.option_add("*Font", "Arial 10")
    root.iconbitmap(str(FOLDER / "app.ico"))

    header = tk.Frame(root, bg="#E5F1EA", padx=12, pady=6)
    header.pack(fill="x")
    logo = thumbnail(FOLDER / "logo.png", 54)
    logo_label = tk.Label(header, image=logo, bg="#E5F1EA")
    logo_label.image = logo
    logo_label.pack(side="left")
    tk.Label(header, text="Каталог снаряжения", fg="#24684D", bg="#E5F1EA",
             font=("Arial", 18, "bold")).pack(side="left", padx=12)

    canvas = tk.Canvas(root, bg="white", highlightthickness=0)
    scroll = ttk.Scrollbar(root, command=canvas.yview)
    scroll.pack(side="right", fill="y")
    canvas.configure(yscrollcommand=scroll.set)
    canvas.pack(fill="both", expand=True)
    cards = tk.Frame(canvas, bg="white")
    window = canvas.create_window(0, 0, window=cards, anchor="nw")
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window, width=event.width))
    cards.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
    root.bind_all("<MouseWheel>", lambda event: canvas.yview_scroll(-int(event.delta / 120), "units"))

    for product in products:
        total = product["total"] or 0
        color = "#FFC5AD" if total <= 3 else "#E5F1EA"
        card = tk.Frame(cards, bg=color, padx=10, pady=8)
        card.pack(fill="x", padx=10, pady=4)
        photo = thumbnail(FOLDER / "Images" / (product["image"] or ""), 82)
        picture = tk.Label(card, image=photo, bg=color, width=88)
        picture.image = photo
        picture.pack(side="left")

        price = product["price"]
        tk.Label(card, text=f"{price // 100} руб. {price % 100:02d} коп.", bg=color,
                 fg="#24684D", font=("Arial", 12, "bold")).pack(side="right")
        title = product["maker"] + " | " + product["name"]
        tk.Label(card, text=title, bg=color, font=("Arial", 12, "bold")).pack(anchor="w")
        level = "много" if total > 5 else "мало"
        details = f"{product['category']}\n{product['material']}\nВ наличии: {level} ({total} шт.)"
        tk.Label(card, text=details, bg=color, justify="left", wraplength=380).pack(anchor="w")


if __name__ == "__main__":
    root = tk.Tk()
    try:
        show_catalog(root, load_products())
    except (sqlite3.Error, tk.TclError) as error:
        messagebox.showerror("Ошибка открытия каталога", str(error), parent=root)
        root.destroy()
    else:
        root.mainloop()
