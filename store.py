import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TODAY = "2027-06-01"
CLIENT = "Авторизованный пользователь"


def connect(path=ROOT / "tropa.db"):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def money(cents):
    rubles = f"{cents // 100:,}".replace(",", " ")
    return f"{rubles},{cents % 100:02d} ₽"


def checkout(db, client, cart):
    if not cart:
        raise ValueError("Добавьте хотя бы один товар.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        customer = db.execute("SELECT role FROM users WHERE login=?", (client,)).fetchone()
        if customer is None or customer[0] != CLIENT:
            raise ValueError("Выберите покупателя из списка.")
        number = db.execute("INSERT INTO orders(day,client) VALUES(?,?)", (TODAY, client)).lastrowid
        for item, quantity in cart.items():
            if type(quantity) is not int or quantity <= 0:
                raise ValueError("Введите положительное целое количество.")
            changed = db.execute("UPDATE stock SET available=available-? WHERE id=? AND available>=?",
                                 (quantity, item, quantity))
            if not changed.rowcount:
                raise ValueError("На складе недостаточно товара. Измените количество в корзине.")
            db.execute("""INSERT INTO lines SELECT ?,s.id,?,p.price FROM stock s
                          JOIN catalog p USING(article) WHERE s.id=?""", (number, quantity, item))
    return number


def remove(db, number, item=None):
    with db:
        db.execute("BEGIN IMMEDIATE")
        rows = db.execute("""SELECT stock_id,qty FROM lines WHERE order_id=?
                             AND (? IS NULL OR stock_id=?)""", (number, item, item)).fetchall()
        for row in rows:
            db.execute("UPDATE stock SET available=available+? WHERE id=?", (row["qty"], row["stock_id"]))
        if item is None:
            db.execute("DELETE FROM orders WHERE id=?", (number,))
        else:
            db.execute("DELETE FROM lines WHERE order_id=? AND stock_id=?", (number, item))
            db.execute("""DELETE FROM orders WHERE id=? AND NOT EXISTS
                          (SELECT 1 FROM lines WHERE order_id=?)""", (number, number))
