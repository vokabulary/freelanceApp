# -*- coding: utf-8 -*-
"""Приложение для фрилансеров на Kivy.

Запуск:  python main.py
Функции: регистрация и вход, личный кабинет (ФИО, резюме, телефон, мессенджер, фото),
каталог из 23 заданий с фильтрами, карточка задания, отклик (письмо заказчику),
оценка задания и заказчика 1-5 с комментарием, статистика выполненных заказов
и баланс в рублях по курсу ЦБ РФ.
"""
import os
import threading
import webbrowser
from urllib.parse import quote

from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen
from kivy.utils import platform

from database import Database, money

HERE = os.path.dirname(os.path.abspath(__file__))
ALL_CATS, ANY_TYPE = "Все категории", "Любой вид"


def show_message(text, title="Сообщение"):
    box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
    lab = Label(text=text, halign="center", valign="middle")
    lab.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
    btn = Button(text="OK", size_hint_y=None, height=dp(44))
    box.add_widget(lab)
    box.add_widget(btn)
    popup = Popup(title=title, content=box, size_hint=(0.88, 0.4))
    btn.bind(on_release=popup.dismiss)
    popup.open()


def open_mail(to, subject, body):
    """Открывает почтовый клиент с готовым письмом (mailto)."""
    url = "mailto:%s?subject=%s&body=%s" % (quote(to), quote(subject), quote(body))
    if platform == "android":
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        intent = Intent(Intent.ACTION_SENDTO)
        intent.setData(Uri.parse(url))
        activity.startActivity(intent)
    else:
        webbrowser.open(url)


class TaskCard(ButtonBehavior, BoxLayout):
    task_id = NumericProperty(0)
    title = StringProperty("")
    meta = StringProperty("")
    price = StringProperty("")
    customer = StringProperty("")


class LoginScreen(Screen):
    def do_login(self):
        app = App.get_running_app()
        uid, err = app.db.login(self.ids.email.text, self.ids.password.text)
        self.ids.password.text = ""
        if err:
            return show_message(err, "Ошибка входа")
        app.user_id = uid
        app.go("tasks")


class RegisterScreen(Screen):
    def do_register(self):
        app = App.get_running_app()
        i = self.ids
        uid, err = app.db.register(i.name.text, i.email.text, i.password.text, i.confirm.text)
        if err:
            return show_message(err, "Ошибка регистрации")
        for f in (i.name, i.password, i.confirm):
            f.text = ""
        i.email.text = ""
        show_message("Регистрация выполнена. Теперь войдите в приложение.")
        app.go("login")


class TasksScreen(Screen):
    def on_pre_enter(self, *args):
        app = App.get_running_app()
        if not getattr(self, "_filled", False):
            self._cats = {r["name"]: r["category_id"] for r in app.db.categories()}
            self.ids.cat.values = [ALL_CATS] + list(self._cats)
            self._filled = True
        self.refresh()

    def refresh(self, *args):
        if not getattr(self, "_filled", False):
            return
        app = App.get_running_app()
        cat = self._cats.get(self.ids.cat.text)
        typ = self.ids.typ.text if self.ids.typ.text != ANY_TYPE else None
        rows = app.db.list_tasks(cat, typ, self.ids.q.text)
        box = self.ids.list
        box.clear_widgets()
        for t in rows:
            rating = "  |  оценка %.1f" % t["avg_task"] if t["avg_task"] else ""
            card = TaskCard(
                task_id=t["task_id"], title=t["title"],
                meta="%s  |  %s  |  срок: %s%s" % (t["category"], t["task_type"], t["term"], rating),
                price="%s %s" % (money(t["price"]), t["currency_code"]), customer=t["customer"])
            card.bind(on_release=lambda c: app.open_task(c.task_id))
            box.add_widget(card)
        self.ids.count.text = "Найдено заданий: %d" % len(rows)


class DetailScreen(Screen):
    def show(self, task_id):
        app = App.get_running_app()
        d = app.db.get_task(task_id)
        t = d["task"]
        i = self.ids
        i.title.text = t["title"]
        i.meta.text = "Категория: %s\nВид задания: %s\nСрок: %s" % (t["category"], t["task_type"], t["term"])
        i.price.text = "Стоимость: %s %s" % (money(t["price"]), t["currency_code"])
        i.descr.text = t["description"] or ""
        i.customer.text = "Заказчик: %s\nE-mail: %s" % (t["customer"], t["customer_email"])
        at = ("%.1f" % d["avg_task"]) if d["avg_task"] else "нет оценок"
        ac = ("%.1f" % d["avg_customer"]) if d["avg_customer"] else "нет оценок"
        i.ratings.text = "Средняя оценка задания: %s\nСредняя оценка заказчика: %s" % (at, ac)
        if d["comments"]:
            i.comments.text = "Комментарии о заказчике:\n" + "\n".join(
                "- %s (%d/5): %s" % (c["full_name"], c["customer_rating"], c["comment"]) for c in d["comments"])
        else:
            i.comments.text = "Комментариев о заказчике пока нет."


class ResponsesScreen(Screen):
    def on_pre_enter(self, *args):
        app = App.get_running_app()
        box = self.ids.list
        box.clear_widgets()
        rows = app.db.user_responses(app.user_id)
        if not rows:
            box.add_widget(Label(text="Откликов пока нет", size_hint_y=None, height=dp(40)))
        for r in rows:
            item = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(120), padding=dp(6), spacing=dp(4))
            done = ("  |  выполнен: %s" % r["done_date"]) if r["done_date"] else ""
            text = "%s\nЗаказчик: %s\nОтклик: %s  |  Статус: %s%s" % (r["title"], r["customer"], r["response_date"], r["status"], done)
            lab = Label(text=text, halign="left", valign="top")
            lab.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
            row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
            for st in ("В работе", "Выполнен"):
                b = Button(text=st, disabled=(r["status"] == st or r["status"] == "Выполнен"))
                b.bind(on_release=lambda w, rid=r["response_id"], s=st: self.change(rid, s))
                row.add_widget(b)
            item.add_widget(lab)
            item.add_widget(row)
            box.add_widget(item)

    def change(self, response_id, status):
        App.get_running_app().db.set_status(response_id, status)
        self.on_pre_enter()


class ProfileScreen(Screen):
    def on_pre_enter(self, *args):
        app = App.get_running_app()
        u = app.db.get_user(app.user_id)
        self.ids.photo.source = u["photo_uri"] if u["photo_uri"] and os.path.exists(u["photo_uri"]) else ""
        self.ids.info.text = "ФИО: %s\nE-mail: %s\nТелефон: %s\nМессенджер: %s\nРезюме: %s" % (
            u["full_name"], u["email"], u["phone"] or "не указан", u["messenger"] or "не указан", u["resume"] or "не указано")
        n, total = app.db.stats(app.user_id)
        self.ids.stats.text = "Выполнено заказов: %d\nЗаработано всего: %s руб.\n(курсы валют ЦБ РФ на %s)" % (
            n, money(total), app.db.rates_date() or "—")


class EditScreen(Screen):
    photo = ""

    def on_pre_enter(self, *args):
        app = App.get_running_app()
        u = app.db.get_user(app.user_id)
        i = self.ids
        i.name.text, i.resume.text, i.phone.text, i.messenger.text = u["full_name"], u["resume"], u["phone"], u["messenger"]
        self.photo = u["photo_uri"] or ""
        i.photo_path.text = "Фото: " + (self.photo or "не выбрано")

    def choose_photo(self):
        chooser = FileChooserIconView(path=os.path.expanduser("~"), filters=["*.png", "*.jpg", "*.jpeg"])
        box = BoxLayout(orientation="vertical", spacing=dp(6))
        ok = Button(text="Выбрать", size_hint_y=None, height=dp(44))
        box.add_widget(chooser)
        box.add_widget(ok)
        popup = Popup(title="Выберите изображение", content=box, size_hint=(0.95, 0.9))

        def pick(*_):
            if chooser.selection:
                self.photo = chooser.selection[0]
                self.ids.photo_path.text = "Фото: " + self.photo
                popup.dismiss()
            else:
                show_message("Не удалось загрузить фото. Выберите файл изображения")
        ok.bind(on_release=pick)
        popup.open()

    def save(self):
        app = App.get_running_app()
        i = self.ids
        err = app.db.update_profile(app.user_id, i.name.text, i.resume.text, i.phone.text, i.messenger.text, self.photo)
        if err:
            return show_message(err, "Ошибка ввода")
        app.go("profile")


class ReviewScreen(Screen):
    def on_pre_enter(self, *args):
        app = App.get_running_app()
        self.ids.task.text = app.db.get_task(app.current_task)["task"]["title"]
        self.ids.tr.text = self.ids.cr.text = "Выберите"
        self.ids.comment.text = ""

    def submit(self):
        app = App.get_running_app()
        i = self.ids
        err = app.db.add_review(app.user_id, app.current_task, i.tr.text, i.cr.text, i.comment.text)
        if err:
            return show_message(err, "Отзыв")
        show_message("Спасибо! Отзыв сохранён.")
        app.open_task(app.current_task)


class FreelancerApp(App):
    title = "Приложение для фрилансеров"

    def build(self):
        os.makedirs(self.user_data_dir, exist_ok=True)
        self.db = Database(os.path.join(self.user_data_dir, "freelancer.db"))
        self.user_id = None
        self.current_task = None
        root = Builder.load_file(os.path.join(HERE, "ui.kv"))
        Clock.schedule_once(lambda dt: self.refresh_rates(), 0.5)
        return root

    def go(self, name):
        self.root.current = name

    def logout(self):
        self.user_id = None
        self.go("login")

    # --- курсы валют (в фоновом потоке, чтобы не блокировать интерфейс)
    def refresh_rates(self):
        path = self.db.path

        def work():
            ok = Database.update_rates_from_cbr(path)
            if not ok:
                Clock.schedule_once(lambda dt: show_message("Курсы валют могут быть неактуальны"))
        threading.Thread(target=work, daemon=True).start()

    # --- задания, отклик, отзыв
    def open_task(self, task_id):
        self.current_task = task_id
        self.root.get_screen("detail").show(task_id)
        self.go("detail")

    def respond(self):
        res = self.db.respond(self.user_id, self.current_task)
        if not res["ok"]:
            return show_message(res["error"], "Отклик")
        try:
            open_mail(res["to"], res["subject"], res["body"])
        except Exception:
            return show_message("Установите приложение для работы с электронной почтой")
        show_message("Заявка заказчику сформирована.\nОтправьте письмо в почтовом приложении.")

    def open_review(self):
        err = self.db.review_error(self.user_id, self.current_task)
        if err:
            return show_message(err, "Отзыв")
        self.go("review")


if __name__ == "__main__":
    FreelancerApp().run()
