import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import date
from store import ROOT, CLIENT, connect, checkout, remove, money

GREEN = "#24684D"
PALE = "#E5F1EA"
LOW = "#FFC5AD"


def label(parent, text, **options):
    return tk.Label(parent, text=text, bg=parent["bg"], anchor="w", **options)


def button(parent, text, action):
    b = tk.Button(parent, text=text, command=action, bg=GREEN, fg="white", padx=10, pady=4, relief="flat")
    b.pack(side="left", padx=3, pady=4)
    return b


class Shop:
    def __init__(self, root, db):
        self.root = root
        self.db = db
        self.user = None
        self.cart = {}
        self.images = {}
        root.geometry("960x680")
        root.minsize(740, 540)
        root.option_add("*Font", "Arial 10")
        root.iconbitmap(str(ROOT / "app.ico"))
        root.report_callback_exception = self.error
        self.search = tk.StringVar()
        self.category = tk.StringVar(value="Все категории")
        self.sort = tk.StringVar(value="По артикулу")
        self.catalog()

    def error(self, kind, value, trace):
        messagebox.showerror("Не удалось выполнить действие", str(value), parent=self.root)

    def photo(self, filename, size):
        key = (filename, size)
        if key not in self.images:
            path = ROOT / filename
            src = tk.PhotoImage(file=str(path if path.is_file() else ROOT / "picture.png"))
            factor = max(1, (max(src.width(), src.height()) + size - 1) // size)
            self.images[key] = src.subsample(factor)
        return self.images[key]

    def page(self, title, back=None):
        for widget in self.root.winfo_children():
            widget.destroy()
        self.root.unbind_all("<MouseWheel>")
        self.root.title("Тропа — " + title)
        header = tk.Frame(self.root, bg=PALE, padx=12, pady=5)
        header.pack(fill="x")
        label(header, "", image=self.photo("logo.png", 52)).pack(side="left")
        label(header, title, font=("Arial", 17, "bold"), fg=GREEN).pack(side="left", padx=12)
        name = self.user["name"] if self.user else "Гость"
        label(header, name).pack(side="right")
        self.body = tk.Frame(self.root, bg="white", padx=14, pady=8)
        self.body.pack(fill="both", expand=True)
        self.bar = tk.Frame(self.body, bg="white")
        self.bar.pack(fill="x")
        if back:
            button(self.bar, "Назад", back)

    def login(self):
        value = simpledialog.askstring("Вход в «Тропу»", "Введите логин", parent=self.root)
        if value is None:
            return
        user = self.db.execute("SELECT * FROM users WHERE login=?", (value.strip(),)).fetchone()
        if not user:
            raise ValueError("Логин не найден. Проверьте написание и повторите вход.")
        self.user = user
        self.catalog()

    def logout(self):
        if self.cart and not messagebox.askyesno("Выход", "Очистить корзину и выйти?"):
            return
        self.user = None
        self.cart.clear()
        self.search.set("")
        self.category.set("Все категории")
        self.sort.set("По артикулу")
        self.catalog()

    def catalog(self):
        self.page("Каталог снаряжения")
        if self.user:
            button(self.bar, f"Корзина ({sum(self.cart.values())})", self.basket)
            if self.user["role"] != CLIENT:
                button(self.bar, "Заказы", self.orders)
            button(self.bar, "Выйти", self.logout)
            filters = tk.Frame(self.body, bg="white")
            filters.pack(fill="x", pady=5)
            label(filters, "Поиск").pack(side="left")
            entry = ttk.Entry(filters, textvariable=self.search)
            entry.pack(side="left", fill="x", expand=True, padx=5)
            entry.bind("<KeyRelease>", lambda _: self.cards())
            cats = [r[0] for r in self.db.execute("SELECT DISTINCT category FROM catalog ORDER BY category")]
            for variable, choices in [(self.category, ["Все категории"] + cats),
                                      (self.sort, ["По артикулу", "Сначала дешевле", "Сначала дороже"])]:
                box = ttk.Combobox(filters, values=choices, textvariable=variable, state="readonly")
                box.pack(side="left", padx=3)
                box.bind("<<ComboboxSelected>>", lambda _: self.cards())
        else:
            button(self.bar, "Войти по логину", self.login)
        canvas = tk.Canvas(self.body, bg="white", highlightthickness=0)
        scroll = ttk.Scrollbar(self.body, command=canvas.yview)
        scroll.pack(side="right", fill="y")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(fill="both", expand=True)
        self.listing = tk.Frame(canvas, bg="white")
        window = canvas.create_window(0, 0, anchor="nw", window=self.listing)
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
        self.listing.bind("<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        self.root.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-int(e.delta / 120), "units"))
        self.cards()

    def cards(self):
        for widget in self.listing.winfo_children():
            widget.destroy()
        items = list(self.db.execute("SELECT * FROM catalog ORDER BY article"))
        if self.sort.get() != "По артикулу":
            items.sort(key=lambda p: p["price"], reverse=self.sort.get() == "Сначала дороже")
        shown = 0
        for p in items:
            if self.category.get() not in ("Все категории", p["category"]):
                continue
            if self.search.get().strip().casefold() not in (p["name"] + " " + p["description"]).casefold():
                continue
            shown += 1
            card = tk.Frame(self.listing, bg=LOW if p["total"] <= 3 else PALE, padx=10, pady=6)
            card.pack(fill="x", pady=3)
            label(card, "", image=self.photo("Images/" + (p["image"] or ""), 78)).pack(side="left", padx=6)
            info = tk.Frame(card, bg=card["bg"])
            info.pack(side="left")
            label(info, p["maker"] + "  |  " + p["name"], font=("Arial", 12, "bold")).pack(anchor="w")
            label(info, p["category"] + "  ·  " + p["material"], wraplength=410).pack(anchor="w")
            level = "много" if p["total"] > 5 else "мало"
            label(info, f"Наличие: {level} ({p['total']} шт.)").pack(anchor="w")
            action = tk.Frame(card, bg=card["bg"])
            action.pack(side="right")
            label(action, money(p["price"]), font=("Arial", 12, "bold")).pack()
            button(action, "Подробнее", lambda a=p["article"]: self.detail(a))
            for w in [card, info, *info.winfo_children()]:
                w.bind("<Button-1>", lambda _, a=p["article"]: self.detail(a))
        if not shown:
            label(self.listing, "Товары не найдены. Измените поиск или категорию.").pack(pady=20)

    def detail(self, article):
        p = self.db.execute("SELECT * FROM catalog WHERE article=?", (article,)).fetchone()
        self.page(p["name"], self.catalog)
        label(self.body, "", image=self.photo("Images/" + (p["image"] or ""), 140)).pack(anchor="w")
        for field in ["maker", "category", "subcategory", "material", "description"]:
            label(self.body, p[field], wraplength=680).pack(anchor="w")
        label(self.body, money(p["price"]), fg=GREEN, font=("Arial", 15, "bold")).pack(anchor="w", pady=5)
        rows = list(self.db.execute("SELECT * FROM stock WHERE article=? ORDER BY id", (article,)))
        label(self.body, "Исполнение и доступный остаток").pack(anchor="w")
        box = ttk.Combobox(self.body, state="readonly", width=35,
                           values=[f"{s['variant']} — {s['available']} шт." for s in rows])
        box.pack(anchor="w")
        if rows:
            box.current(next((i for i, s in enumerate(rows) if s["available"]), 0))
        if self.user and rows:
            label(self.body, "Количество").pack(anchor="w")
            qty = tk.StringVar(value="1")
            ttk.Entry(self.body, textvariable=qty, width=10).pack(anchor="w")
            def add():
                s = rows[box.current()]
                n = self.quantity(qty.get())
                total = self.cart.get(s["id"], 0) + n
                if total > s["available"]:
                    raise ValueError("С учётом корзины количество превышает доступный остаток.")
                self.cart[s["id"]] = total
                self.catalog()
            button(self.body, "Добавить в корзину", add)

    @staticmethod
    def quantity(value):
        if not value.isascii() or not value.isdecimal() or len(value) > 9 or int(value) < 1:
            raise ValueError("Введите положительное целое количество.")
        return int(value)

    def table(self, headings):
        frame = tk.Frame(self.body, bg="white")
        frame.pack(fill="both", expand=True, pady=6)
        tree = ttk.Treeview(frame, columns=list(range(len(headings))), show="headings", selectmode="browse")
        for i, (title, width) in enumerate(headings):
            tree.heading(i, text=title)
            tree.column(i, width=width, minwidth=40)
        scroll = ttk.Scrollbar(frame, command=tree.yview)
        scroll.pack(side="right", fill="y")
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(fill="both", expand=True)
        return tree

    @staticmethod
    def selected(tree):
        if not tree.selection():
            raise ValueError("Сначала выберите строку в списке.")
        return int(tree.selection()[0])

    def basket(self):
        self.page("Корзина", self.catalog)
        tree = self.table([("Товар", 220), ("Исполнение", 130), ("Кол-во", 65), ("Цена", 95), ("Сумма", 100)])
        total = 0
        for item, qty in self.cart.items():
            p = self.db.execute("SELECT * FROM stock JOIN catalog USING(article) WHERE id=?", (item,)).fetchone()
            total += p["price"] * qty
            tree.insert("", "end", iid=item, values=(p["name"], p["variant"], qty, money(p["price"]), money(p["price"] * qty)))
        label(self.body, "Итого  " + money(total), font=("Arial", 14, "bold")).pack(anchor="e")
        client = self.user["login"]
        if self.user["role"] != CLIENT:
            users = list(self.db.execute("SELECT * FROM users WHERE role=? ORDER BY name", (CLIENT,)))
            label(self.body, "Покупатель").pack(anchor="w")
            box = ttk.Combobox(self.body, values=[u["name"] for u in users], state="readonly", width=38)
            box.pack(anchor="w")
            box.set("Выберите покупателя")
        def confirm():
            target = client
            if self.user["role"] != CLIENT:
                if box.current() < 0:
                    raise ValueError("Выберите покупателя для заказа.")
                target = users[box.current()]["login"]
            number = checkout(self.db, target, self.cart)
            self.cart.clear()
            messagebox.showinfo("Заказ оформлен", f"Номер заказа {number}")
            if self.user["role"] == CLIENT:
                self.catalog()
            else:
                self.orders()

        def change():
            item = self.selected(tree)
            value = simpledialog.askstring("Количество", "Новое количество", initialvalue=str(self.cart[item]))
            if value is None:
                return
            n = self.quantity(value)
            if n > self.db.execute("SELECT available FROM stock WHERE id=?", (item,)).fetchone()[0]:
                raise ValueError("Количество превышает остаток на складе.")
            self.cart[item] = n
            self.basket()
        def drop():
            del self.cart[self.selected(tree)]
            self.basket()
        button(self.bar, "Изменить количество", change)
        button(self.bar, "Убрать позицию", drop)
        button(self.bar, "Подтвердить заказ", confirm)

    def orders(self):
        self.page("Заказы", self.catalog)
        tree = self.table([("Номер", 80), ("Дата", 120), ("Покупатель", 320)])
        for r in self.db.execute("SELECT id,day,name FROM orders JOIN users ON login=client ORDER BY id DESC"):
            tree.insert("", "end", iid=r["id"], values=tuple(r))
        def open_order():
            self.order(self.selected(tree))
        def delete():
            number = self.selected(tree)
            if messagebox.askyesno("Удаление заказа", f"Удалить заказ {number} и вернуть товары на склад?"):
                remove(self.db, number)
                self.orders()
        tree.bind("<Double-1>", lambda _: open_order())
        button(self.bar, "Состав заказа", open_order)
        button(self.bar, "Добавить заказ", self.catalog)
        button(self.bar, "Удалить заказ", delete)

    def order(self, number):
        order = self.db.execute("SELECT day,name FROM orders JOIN users ON login=client WHERE id=?", (number,)).fetchone()
        self.page(f"Заказ № {number}", self.orders)
        label(self.body, order["day"] + "   " + order["name"]).pack(anchor="w")
        tree = self.table([("Модель", 160), ("Производитель", 125), ("Исполнение", 95),
                           ("Кол-во", 50), ("Цена", 80), ("Сумма", 95)])
        total = 0
        for r in self.db.execute("""SELECT l.*,p.name,p.maker,s.variant FROM lines l
                                  JOIN stock s ON s.id=l.stock_id JOIN products p USING(article)
                                  WHERE order_id=?""", (number,)):
            subtotal = r["qty"] * r["price"]
            total += subtotal
            tree.insert("", "end", iid=r["stock_id"], values=(r["name"], r["maker"], r["variant"],
                                                              r["qty"], money(r["price"]), money(subtotal)))
        label(self.body, "Итого  " + money(total), font=("Arial", 14, "bold")).pack(anchor="e")
        if self.user["role"] != "Администратор":
            return
        def edit_date():
            value = simpledialog.askstring("Дата заказа", "Введите дату в формате ГГГГ-ММ-ДД", initialvalue=order["day"])
            if value is None:
                return
            try:
                day = date.fromisoformat(value)
                if day.isoformat() != value:
                    raise ValueError
            except ValueError:
                raise ValueError("Укажите существующую дату в формате ГГГГ-ММ-ДД.") from None
            with self.db:
                self.db.execute("UPDATE orders SET day=? WHERE id=?", (value, number))
            self.order(number)
        def drop():
            item = self.selected(tree)
            prompt = "Удалить позицию и вернуть товар на склад?"
            if len(tree.get_children()) == 1:
                prompt = "Это последняя позиция. Удалить заказ и вернуть товар на склад?"
            if messagebox.askyesno("Удаление позиции", prompt):
                remove(self.db, number, item)
                if self.db.execute("SELECT 1 FROM orders WHERE id=?", (number,)).fetchone():
                    self.order(number)
                else:
                    self.orders()
        button(self.bar, "Изменить дату", edit_date)
        button(self.bar, "Удалить позицию", drop)


if __name__ == "__main__":
    root = tk.Tk()
    db = connect()
    try:
        Shop(root, db)
        root.mainloop()
    finally:
        db.close()
