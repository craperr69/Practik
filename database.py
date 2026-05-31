import sqlite3, bcrypt
from datetime import datetime


class Database:
    def __init__(self):
        self.conn = sqlite3.connect('store.db')
        self.cur = self.conn.cursor()
        self._init_db()

    def _init_db(self):
        # Юзеры
        self.cur.execute('''CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT, role TEXT DEFAULT 'user')''')
        # Товары
        self.cur.execute('''CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, category TEXT, size TEXT, price REAL, quantity INTEGER, image_path TEXT)''')
        # Корзина
        self.cur.execute('''CREATE TABLE IF NOT EXISTS cart(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, product_id INTEGER, product_name TEXT, size TEXT, price REAL, quantity INTEGER)''')
        # Заказы
        self.cur.execute('''CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT, order_number TEXT, user_id INTEGER, username TEXT, total_amount REAL, status TEXT DEFAULT 'Обрабатывается', created_at TEXT)''')
        # Товары в заказе
        self.cur.execute('''CREATE TABLE IF NOT EXISTS order_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER, product_name TEXT, size TEXT, price REAL, quantity INTEGER)''')
        self.conn.commit()

        # Тестовые юзеры
        self.cur.execute("SELECT COUNT(*) FROM users")
        if self.cur.fetchone()[0] == 0:
            self.add_user("admin", "admin123", "admin")
            self.add_user("user", "user123")

    def add_user(self, username, password, role="user"):
        h = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        try:
            self.cur.execute("INSERT INTO users (username, password, role) VALUES (?,?,?)", (username, h, role))
            self.conn.commit()
            return True
        except:
            return False

    def check_login(self, username, password):
        self.cur.execute("SELECT id, password, role FROM users WHERE username=?", (username,))
        u = self.cur.fetchone()
        if u and bcrypt.checkpw(password.encode(), u[1].encode() if isinstance(u[1], str) else u[1]):
            return True, u[2], u[0]
        return False, None, None

    # Товары
    def get_products(self):
        self.cur.execute("SELECT * FROM products ORDER BY id")
        return self.cur.fetchall()

    def add_product(self, name, category, size, price, qty, img=None):
        self.cur.execute("INSERT INTO products VALUES (NULL,?,?,?,?,?,?)", (name, category, size, price, qty, img))
        self.conn.commit()

    def update_product(self, id, name, category, size, price, qty, img=None):
        self.cur.execute("UPDATE products SET name=?,category=?,size=?,price=?,quantity=?,image_path=? WHERE id=?",
                         (name, category, size, price, qty, img, id))
        self.conn.commit()

    def delete_product(self, id):
        self.cur.execute("DELETE FROM products WHERE id=?", (id,))
        self.conn.commit()

    # Корзина
    def add_to_cart(self, user_id, pid, name, size, price, qty):
        self.cur.execute("SELECT id, quantity FROM cart WHERE user_id=? AND product_id=? AND size=?",
                         (user_id, pid, size))
        row = self.cur.fetchone()
        if row:
            self.cur.execute("UPDATE cart SET quantity=? WHERE id=?", (row[1] + qty, row[0]))
        else:
            self.cur.execute("INSERT INTO cart VALUES (NULL,?,?,?,?,?,?)", (user_id, pid, name, size, price, qty))
        self.conn.commit()

    def get_cart(self, user_id):
        self.cur.execute("SELECT * FROM cart WHERE user_id=?", (user_id,))
        return self.cur.fetchall()

    def update_cart_qty(self, cart_id, qty):
        if qty <= 0:
            self.cur.execute("DELETE FROM cart WHERE id=?", (cart_id,))
        else:
            self.cur.execute("UPDATE cart SET quantity=? WHERE id=?", (qty, cart_id))
        self.conn.commit()

    def delete_from_cart(self, cart_id):
        self.cur.execute("DELETE FROM cart WHERE id=?", (cart_id,))
        self.conn.commit()

    # Заказы
    def create_order(self, user_id, username):
        items = self.get_cart(user_id)
        if not items: return None
        total = sum(i[5] * i[6] for i in items)
        order_num = f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}-{user_id}"
        self.cur.execute("INSERT INTO orders VALUES (NULL,?,?,?,?,?,?)",
                         (order_num, user_id, username, total, 'Обрабатывается',
                          datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
        oid = self.cur.lastrowid
        for i in items:
            self.cur.execute("INSERT INTO order_items VALUES (NULL,?,?,?,?,?)", (oid, i[3], i[4], i[5], i[6]))
            self.cur.execute("UPDATE products SET quantity=quantity-? WHERE id=?", (i[6], i[2]))
        self.cur.execute("DELETE FROM cart WHERE user_id=?", (user_id,))
        self.conn.commit()
        return order_num

    def get_all_orders(self):
        self.cur.execute(
            "SELECT id, order_number, username, total_amount, status, created_at FROM orders ORDER BY id DESC")
        return self.cur.fetchall()

    def get_user_orders(self, user_id):
        self.cur.execute(
            "SELECT id, order_number, total_amount, status, created_at FROM orders WHERE user_id=? ORDER BY id DESC",
            (user_id,))
        return self.cur.fetchall()

    def get_order_items(self, order_id):
        self.cur.execute("SELECT product_name, size, price, quantity FROM order_items WHERE order_id=?", (order_id,))
        return self.cur.fetchall()

    def close(self):
        self.conn.close()