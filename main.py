import customtkinter as ctk
from database import Database
from tkinter import messagebox, filedialog
from PIL import Image
import os, shutil, time

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class App:
    def __init__(self):
        self.db = Database()
        self.user_id = self.role = self.username = None
        self.selected = self.temp_img = None
        self.img_dir = "product_images"
        os.makedirs(self.img_dir, exist_ok=True)

        self.win = ctk.CTk()
        self.win.title("Магазин одежды")
        self.win.geometry("1100x700")
        self._login()
        self.win.mainloop()

    # ====== ВСПОМОГАТЕЛЬНЫЕ ======
    def _clear(self):
        for w in self.win.winfo_children(): w.destroy()

    def _entry(self, p, ph, w=300, h=40, show=""):
        e = ctk.CTkEntry(p, placeholder_text=ph, width=w, height=h)
        if show: e.configure(show=show)
        e.pack(pady=10)
        return e

    def _btn(self, p, text, cmd, w=300, h=40, color=None):
        kw = {"fg_color": color} if color else {}
        b = ctk.CTkButton(p, text=text, command=cmd, width=w, height=h, **kw)
        b.pack(pady=5)
        return b

    def _lbl(self, p, text, size=14, bold=False, color=None):
        kw = {"text_color": color} if color else {}
        return ctk.CTkLabel(p, text=text, font=ctk.CTkFont(size=size, weight="bold" if bold else "normal"), **kw)

    def _img(self, path, size=(100, 100)):
        try:
            if path and os.path.exists(path):
                im = Image.open(path).resize(size, Image.Resampling.LANCZOS)
                return ctk.CTkImage(light_image=im, dark_image=im, size=size)
        except:
            pass
        return None

    def _show_img(self, p, product, w, h):
        img = self._img(product[6] if len(product) > 6 else None, (w, h))
        if img:
            ctk.CTkLabel(p, text="", image=img, width=w, height=h).pack(side="left", padx=5)
        else:
            ctk.CTkLabel(p, text="Нет фото", width=w, height=h).pack(side="left", padx=5)

    def _pick_img(self):
        f = filedialog.askopenfilename(filetypes=[("Картинки", "*.png *.jpg *.jpeg")])
        if f:
            self.temp_img = f
            img = self._img(f, (150, 150))
            if img: self.preview.configure(image=img, text="")

    def _save_img(self):
        if not self.temp_img: return None
        name = f"img_{int(time.time())}_{os.path.basename(self.temp_img)}"
        shutil.copy2(self.temp_img, os.path.join(self.img_dir, name))
        return os.path.join(self.img_dir, name)

    # ====== АВТОРИЗАЦИЯ ======
    def _login(self):
        self._clear()
        f = ctk.CTkFrame(self.win)
        f.pack(expand=True, fill="both", padx=40, pady=40)

        self._lbl(f, "Добро пожаловать!", 28, True).pack(pady=20)
        self.log_ent = self._entry(f, "Логин")
        self.pass_ent = self._entry(f, "Пароль", show="*")

        self._btn(f, "Войти", self._do_login)
        self._btn(f, "Регистрация", self._register_form)

        self.err = self._lbl(f, "", color="red")
        self.err.pack(pady=10)
        self._lbl(f, "admin/admin123 | user/user123", 12, color="gray").pack(pady=20)

    def _do_login(self):
        u, p = self.log_ent.get(), self.pass_ent.get()
        if not u or not p: self.err.configure(text="Заполните поля!"); return

        ok, role, uid = self.db.check_login(u, p)
        if ok:
            self.user_id, self.role, self.username = uid, role, u
            self._admin() if role == "admin" else self._shop()
        else:
            self.err.configure(text="Неверный логин или пароль!")

    def _register_form(self):
        self._clear()
        f = ctk.CTkFrame(self.win)
        f.pack(expand=True, fill="both", padx=40, pady=40)

        self._lbl(f, "Регистрация", 28, True).pack(pady=20)
        self.reg_log = self._entry(f, "Логин")
        self.reg_pass = self._entry(f, "Пароль", show="*")
        self._btn(f, "Зарегистрироваться", self._do_register)
        self._btn(f, "Назад", self._login)
        self.reg_err = self._lbl(f, "", color="red")
        self.reg_err.pack(pady=10)

    def _do_register(self):
        u, p = self.reg_log.get(), self.reg_pass.get()
        if not u or not p: self.reg_err.configure(text="Заполните поля!"); return
        if self.db.add_user(u, p):
            messagebox.showinfo("Успех", "Зарегистрирован! Войдите.")
            self._login()
        else:
            self.reg_err.configure(text="Такой логин уже есть!")

    # ====== АДМИНКА ======
    def _admin(self):
        self._clear()
        top = ctk.CTkFrame(self.win, height=60)
        top.pack(fill="x", padx=10, pady=10)
        self._lbl(top, "Админ панель", 20, True).pack(side="left", padx=20)
        self._lbl(top, f"👤 {self.username}", 14).pack(side="right", padx=10)
        ctk.CTkButton(top, text="Выйти", command=self._logout, width=100).pack(side="right", padx=10)

        tab = ctk.CTkTabview(self.win)
        tab.pack(expand=True, fill="both", padx=10, pady=10)
        self._admin_products(tab.add("Товары"))
        self._admin_orders(tab.add("Заказы"))

    def _admin_products(self, p):
        btns = ctk.CTkFrame(p)
        btns.pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(btns, text="➕ Добавить", command=self._add_prod_dlg, width=110).pack(side="left", padx=3)
        ctk.CTkButton(btns, text="✏️ Изменить", command=self._edit_prod_dlg, width=110).pack(side="left", padx=3)
        ctk.CTkButton(btns, text="🗑️ Удалить", command=self._del_prod, width=110, fg_color="red").pack(side="left",
                                                                                                       padx=3)
        ctk.CTkButton(btns, text="🔄 Обновить", command=self._refresh_admin, width=110).pack(side="left", padx=3)

        self.admin_tbl = ctk.CTkScrollableFrame(p)
        self.admin_tbl.pack(expand=True, fill="both", padx=10, pady=10)
        self._refresh_admin()

    def _refresh_admin(self):
        for w in self.admin_tbl.winfo_children(): w.destroy()
        prods = self.db.get_products()
        if not prods: self._lbl(self.admin_tbl, "Нет товаров", 16).pack(pady=50); return

        for prod in prods:
            row = ctk.CTkFrame(self.admin_tbl)
            row.pack(fill="x", pady=2)
            ctk.CTkButton(row, text=str(prod[0]), width=40, command=lambda p=prod: self._select(p)).pack(side="left",
                                                                                                         padx=2)
            self._show_img(row, prod, 80, 80)
            for v, w in zip([prod[1], prod[2], prod[3], f"{prod[4]:.2f}₽", prod[5]], [130, 100, 70, 90, 60]):
                ctk.CTkLabel(row, text=str(v), width=w).pack(side="left", padx=2)

    def _select(self, p):
        self.selected = p
        messagebox.showinfo("Выбрано", p[1])

    def _prod_dialog(self, title, save_cmd, data=None):
        dlg = ctk.CTkToplevel(self.win)
        dlg.title(title)
        dlg.geometry("400x550")
        dlg.grab_set()

        self.temp_img = None
        self.preview = ctk.CTkLabel(dlg, text="Нет фото", width=150, height=150)
        self.preview.pack(pady=10)
        if data and data[6]:
            img = self._img(data[6], (150, 150))
            if img: self.preview.configure(image=img, text="")

        ctk.CTkButton(dlg, text="📷 Выбрать фото", command=self._pick_img).pack(pady=5)

        fields = ["Название", "Категория", "Размер", "Цена", "Количество"]
        entries = {}
        for f in fields:
            ctk.CTkLabel(dlg, text=f + ":").pack(pady=(10, 0))
            e = ctk.CTkEntry(dlg, width=300)
            if data: e.insert(0, str(data[fields.index(f) + 1]))
            e.pack(pady=5)
            entries[f] = e

        def save():
            try:
                img = self._save_img() if self.temp_img else (data[6] if data else None)
                save_cmd(
                    entries["Название"].get(), entries["Категория"].get(), entries["Размер"].get(),
                    float(entries["Цена"].get()), int(entries["Количество"].get()), img
                )
                self._refresh_admin()
                dlg.destroy()
                messagebox.showinfo("Успех", "Готово!")
            except:
                messagebox.showerror("Ошибка", "Проверь данные!")

        ctk.CTkButton(dlg, text="Сохранить", command=save).pack(pady=20)

    def _add_prod_dlg(self):
        self._prod_dialog("Добавить", lambda n, c, s, p, q, img: self.db.add_product(n, c, s, p, q, img))

    def _edit_prod_dlg(self):
        if not self.selected: messagebox.showwarning("Эй", "Выбери товар сначала!"); return
        self._prod_dialog("Изменить",
                          lambda n, c, s, p, q, img: self.db.update_product(self.selected[0], n, c, s, p, q, img),
                          self.selected)

    def _del_prod(self):
        if not self.selected: messagebox.showwarning("Эй", "Выбери товар!"); return
        if messagebox.askyesno("Точно?", f"Удалить {self.selected[1]}?"):
            self.db.delete_product(self.selected[0])
            self._refresh_admin()
            self.selected = None

    def _admin_orders(self, p):
        tbl = ctk.CTkScrollableFrame(p)
        tbl.pack(expand=True, fill="both", padx=10, pady=10)
        ctk.CTkButton(p, text="🔄 Обновить", command=lambda: self._refresh_orders(tbl), width=150).pack(pady=10)
        self._refresh_orders(tbl)

    def _refresh_orders(self, tbl):
        for w in tbl.winfo_children(): w.destroy()
        orders = self.db.get_all_orders()
        if not orders: self._lbl(tbl, "Нет заказов", 16).pack(pady=50); return
        for o in orders:
            row = ctk.CTkFrame(tbl)
            row.pack(fill="x", pady=2)
            for v in [o[0], o[1], o[2], f"{o[3]:.2f}₽", o[4], o[5]]:
                ctk.CTkLabel(row, text=str(v), width=110).pack(side="left", padx=3)
            ctk.CTkButton(row, text="Детали", width=70, command=lambda oid=o[0]: self._order_info(oid)).pack(
                side="left", padx=3)

    def _order_info(self, oid):
        items = self.db.get_order_items(oid)
        txt = "\n".join([f"{i[0]} ({i[1]}) - {i[3]}шт x {i[2]:.2f}₽" for i in items])
        messagebox.showinfo("Заказ", txt or "Пусто")

    # ====== МАГАЗИН ======
    def _shop(self):
        self._clear()
        top = ctk.CTkFrame(self.win, height=60)
        top.pack(fill="x", padx=10, pady=10)
        self._lbl(top, "🛍️ Магазин", 24, True).pack(side="left", padx=20)
        self._lbl(top, f"👤 {self.username}", 14).pack(side="right", padx=10)
        ctk.CTkButton(top, text="Выйти", command=self._logout, width=100).pack(side="right", padx=10)

        tab = ctk.CTkTabview(self.win)
        tab.pack(expand=True, fill="both", padx=10, pady=10)
        self._catalog(tab.add("Товары"))
        self._cart_panel(tab.add("Корзина"))
        self._my_orders(tab.add("Мои заказы"))

    def _catalog(self, p):
        search = ctk.CTkFrame(p)
        search.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(search, text="Поиск:").pack(side="left", padx=5)
        self.search_ent = ctk.CTkEntry(search, width=200)
        self.search_ent.pack(side="left", padx=5)
        ctk.CTkButton(search, text="🔍", command=self._search, width=50).pack(side="left", padx=5)
        ctk.CTkButton(search, text="Сброс", command=self._refresh_catalog, width=80).pack(side="left", padx=5)

        self.cat_tbl = ctk.CTkScrollableFrame(p)
        self.cat_tbl.pack(expand=True, fill="both", padx=10, pady=10)
        self._refresh_catalog()

    def _refresh_catalog(self, term=None):
        for w in self.cat_tbl.winfo_children(): w.destroy()
        prods = self.db.get_products()
        if term: prods = [p for p in prods if term.lower() in p[1].lower() or term.lower() in p[2].lower()]
        if not prods: self._lbl(self.cat_tbl, "Ничего не найдено", 16).pack(pady=50); return

        for prod in prods:
            row = ctk.CTkFrame(self.cat_tbl)
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text=str(prod[0]), width=30).pack(side="left", padx=2)
            self._show_img(row, prod, 80, 80)
            for v, w in zip([prod[1], prod[2], prod[3], f"{prod[4]:.2f}₽", prod[5]], [120, 100, 60, 80, 60]):
                ctk.CTkLabel(row, text=str(v), width=w).pack(side="left", padx=2)
            if prod[5] > 0:
                ctk.CTkButton(row, text="🛒", width=80, command=lambda p=prod: self._add_cart_dlg(p)).pack(side="left",
                                                                                                          padx=5)
            else:
                ctk.CTkButton(row, text="Нет", width=80, state="disabled").pack(side="left", padx=5)

    def _search(self):
        self._refresh_catalog(self.search_ent.get())

    def _add_cart_dlg(self, prod):
        dlg = ctk.CTkToplevel(self.win)
        dlg.title("В корзину")
        dlg.geometry("300x300")
        dlg.grab_set()

        self._lbl(dlg, prod[1], 14, True).pack(pady=10)
        self._lbl(dlg, f"Цена: {prod[4]:.2f}₽ | Размер: {prod[3]} | Есть: {prod[5]}").pack()
        ctk.CTkLabel(dlg, text="Сколько?").pack(pady=(20, 0))
        qty = ctk.CTkEntry(dlg, width=150)
        qty.insert(0, "1")
        qty.pack(pady=5)

        def ok():
            try:
                n = int(qty.get())
                if n < 1 or n > prod[5]: raise ValueError
                self.db.add_to_cart(self.user_id, prod[0], prod[1], prod[3], prod[4], n)
                messagebox.showinfo("OK", "Добавлено!")
                dlg.destroy()
            except:
                messagebox.showerror("Ошибка", "Неверное количество!")

        ctk.CTkButton(dlg, text="В корзину", command=ok).pack(pady=20)

    def _cart_panel(self, p):
        self.cart_frame = ctk.CTkFrame(p)
        self.cart_frame.pack(expand=True, fill="both", padx=10, pady=10)
        btns = ctk.CTkFrame(p)
        btns.pack(fill="x", padx=10, pady=5)
        ctk.CTkButton(btns, text="🔄 Обновить", command=self._refresh_cart, width=130).pack(side="left", padx=5)
        ctk.CTkButton(btns, text="✅ Заказать", command=self._checkout, width=130, fg_color="green").pack(side="left",
                                                                                                         padx=5)
        self._refresh_cart()

    def _refresh_cart(self):
        for w in self.cart_frame.winfo_children(): w.destroy()
        items = self.db.get_cart(self.user_id)
        if not items: self._lbl(self.cart_frame, "Корзина пуста", 16).pack(pady=50); return

        total = 0
        for i in items:
            st = i[5] * i[6]
            total += st
            row = ctk.CTkFrame(self.cart_frame)
            row.pack(fill="x", pady=3, padx=10)
            self._lbl(row, f"{i[3]} | {i[4]} | {i[5]:.2f}₽ x {i[6]} = {st:.2f}₽").pack(side="left", padx=10)
            ctk.CTkButton(row, text="Кол-во", width=70, command=lambda cid=i[0]: self._chg_qty(cid)).pack(side="right",
                                                                                                          padx=3)
            ctk.CTkButton(row, text="❌", width=50, fg_color="red", command=lambda cid=i[0]: self._del_cart(cid)).pack(
                side="right", padx=3)

        self._lbl(self.cart_frame, f"ИТОГО: {total:.2f}₽", 18, True).pack(pady=20)

    def _chg_qty(self, cid):
        dlg = ctk.CTkToplevel(self.win)
        dlg.title("Количество")
        dlg.geometry("250x200")
        dlg.grab_set()
        ctk.CTkLabel(dlg, text="Новое кол-во:").pack(pady=20)
        e = ctk.CTkEntry(dlg, width=150)
        e.pack(pady=10)

        def ok():
            try:
                self.db.update_cart_qty(cid, int(e.get()))
                self._refresh_cart()
                dlg.destroy()
            except:
                messagebox.showerror("Ошибка", "Введи число!")

        ctk.CTkButton(dlg, text="OK", command=ok).pack(pady=20)

    def _del_cart(self, cid):
        if messagebox.askyesno("?", "Удалить?"):
            self.db.delete_from_cart(cid)
            self._refresh_cart()

    def _checkout(self):
        items = self.db.get_cart(self.user_id)
        if not items: messagebox.showwarning("!", "Корзина пуста!"); return
        total = sum(i[5] * i[6] for i in items)
        if messagebox.askyesno("?", f"Заказ на {total:.2f}₽?"):
            num = self.db.create_order(self.user_id, self.username)
            if num:
                messagebox.showinfo("OK", f"Заказ {num} оформлен!")
                self._refresh_cart()

    def _my_orders(self, p):
        self.ord_frame = ctk.CTkFrame(p)
        self.ord_frame.pack(expand=True, fill="both", padx=10, pady=10)
        ctk.CTkButton(p, text="🔄 Обновить", command=self._refresh_my_orders, width=150).pack(pady=10)
        self._refresh_my_orders()

    def _refresh_my_orders(self):
        for w in self.ord_frame.winfo_children(): w.destroy()
        orders = self.db.get_user_orders(self.user_id)
        if not orders: self._lbl(self.ord_frame, "Нет заказов", 16).pack(pady=50); return
        for o in orders:
            row = ctk.CTkFrame(self.ord_frame)
            row.pack(fill="x", pady=3, padx=10)
            self._lbl(row, f"№{o[1]} | {o[3]} | {o[2]:.2f}₽ | {o[4]}").pack(side="left", padx=10)
            ctk.CTkButton(row, text="Детали", width=70, command=lambda oid=o[0]: self._order_info(oid)).pack(
                side="right", padx=10)

    def _logout(self):
        self.user_id = self.role = self.username = None
        self.selected = None
        self._login()


if __name__ == "__main__":
    App()