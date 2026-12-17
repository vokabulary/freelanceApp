# -*- coding: utf-8 -*-
"""Слой данных приложения для фрилансеров (SQLite).

Схема соответствует описанию БД из пояснительной записки:
users, customers, categories, currencies, tasks, responses, reviews.
"""
import hashlib
import hmac
import os
import re
import sqlite3
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

CBR_URL = "https://www.cbr.ru/scripts/XML_daily.asp"
STATUSES = ("Отправлен", "В работе", "Выполнен")
TYPES = ("Одноразовое", "Долгосрочное")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def money(x):
    """1234567.8 -> '1 234 567,80'"""
    return "{:,.2f}".format(x).replace(",", " ").replace(".", ",")


def now():
    return datetime.now().strftime("%d.%m.%Y %H:%M")


def make_hash(password):
    salt = os.urandom(16)
    digest = hashlib.sha256(salt + password.encode("utf-8")).hexdigest()
    return salt.hex() + ":" + digest


def check_hash(password, stored):
    try:
        salt_hex, digest = stored.split(":")
    except ValueError:
        return False
    calc = hashlib.sha256(bytes.fromhex(salt_hex) + password.encode("utf-8")).hexdigest()
    return hmac.compare_digest(calc, digest)


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    resume TEXT DEFAULT '', phone TEXT DEFAULT '', messenger TEXT DEFAULT '', photo_uri TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, email TEXT NOT NULL, customer_type TEXT
);
CREATE TABLE IF NOT EXISTS categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS currencies (
    currency_code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    nominal INTEGER NOT NULL CHECK (nominal >= 1),
    rate REAL NOT NULL,
    rate_date TEXT
);
CREATE TABLE IF NOT EXISTS tasks (
    task_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL, description TEXT,
    category_id INTEGER NOT NULL REFERENCES categories(category_id),
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    price REAL NOT NULL CHECK (price >= 0),
    currency_code TEXT NOT NULL REFERENCES currencies(currency_code),
    task_type TEXT NOT NULL CHECK (task_type IN ('Одноразовое','Долгосрочное')),
    term TEXT
);
CREATE TABLE IF NOT EXISTS responses (
    response_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id),
    task_id INTEGER NOT NULL REFERENCES tasks(task_id),
    response_date TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('Отправлен','В работе','Выполнен')),
    done_date TEXT,
    UNIQUE (user_id, task_id)
);
CREATE TABLE IF NOT EXISTS reviews (
    review_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(user_id),
    task_id INTEGER NOT NULL REFERENCES tasks(task_id),
    task_rating INTEGER NOT NULL CHECK (task_rating BETWEEN 1 AND 5),
    customer_rating INTEGER NOT NULL CHECK (customer_rating BETWEEN 1 AND 5),
    comment TEXT, review_date TEXT NOT NULL,
    UNIQUE (user_id, task_id)
);
"""

CATEGORIES = ["Разработка приложений", "Веб-разработка", "Дизайн и логотипы", "Написание статей",
              "Копирайтинг и SEO", "Переводы", "Видео и аудио", "Тестирование и поддержка"]

CUSTOMERS = [
    ("ООО «ТехноВижн»", "techvision@example.com", "Организация"),
    ("ИП Смирнов А. В.", "smirnov.av@example.com", "Физическое лицо"),
    ("ООО «Ромашка»", "romashka@example.com", "Организация"),
    ("Кофейня «Лаванда»", "lavanda@example.com", "Организация"),
    ("Петрова Мария Сергеевна", "petrova.ms@example.com", "Физическое лицо"),
    ("Студия «Пиксель»", "pixel@example.com", "Организация"),
    ("Global Soft Ltd", "hr@globalsoft.example.com", "Организация"),
    ("Издательство «Горизонт»", "horizon@example.com", "Организация"),
    ("ООО «Логистик-Плюс»", "logisticplus@example.com", "Организация"),
    ("Фитнес-клуб «Энергия»", "energy.fit@example.com", "Организация"),
    ("Образовательный центр «Знание»", "znanie@example.com", "Организация"),
    ("ТОО «Алма-Трейд»", "almatrade@example.com", "Организация"),
    ("ЗАО «БелТех»", "beltech@example.com", "Организация"),
    ("Кузнецов Дмитрий Игоревич", "kuznetsov.d@example.com", "Физическое лицо"),
]

# Условные курсы для первого запуска без интернета; обновляются с сайта ЦБ РФ
CURRENCIES = [("RUB", "Российский рубль", 1, 1.0), ("USD", "Доллар США", 1, 90.0), ("EUR", "Евро", 1, 100.0),
              ("CNY", "Китайский юань", 1, 12.5), ("KZT", "Казахстанский тенге", 100, 17.0),
              ("BYN", "Белорусский рубль", 1, 28.0)]

# (название, описание, код категории, код заказчика, стоимость, валюта, вид, срок)
TASKS = [
    ("Мобильное приложение для службы доставки", "Разработка приложения для курьеров и клиентов: каталог заказов, статусы доставки, история. Нужен опыт Android или Flutter.", 1, 1, 150000, "RUB", "Долгосрочное", "4 мес."),
    ("Добавление push-уведомлений в Android-приложение", "Подключить push-уведомления к существующему приложению, настроить рассылку и обработку нажатий.", 1, 7, 600, "USD", "Одноразовое", "5 дней"),
    ("Android-приложение «Меню» для кофейни", "Небольшое приложение с меню, ценами и акциями кофейни. Данные хранятся локально.", 1, 4, 80000, "RUB", "Одноразовое", "3 нед."),
    ("Сопровождение мобильного приложения", "Исправление ошибок, выпуск обновлений и поддержка совместимости с новыми версиями Android в течение года.", 1, 7, 8400, "USD", "Долгосрочное", "12 мес."),
    ("Лендинг для школы танцев", "Одностраничный сайт с описанием направлений, расписанием и формой записи на пробное занятие.", 2, 2, 25000, "RUB", "Одноразовое", "10 дней"),
    ("Интернет-магазин на готовой CMS", "Настройка интернет-магазина, загрузка каталога, подключение онлайн-оплаты и доставки.", 2, 3, 90000, "RUB", "Одноразовое", "1 мес."),
    ("Техническая поддержка корпоративного сайта", "Обновление контента, резервное копирование, устранение неполадок и мелкие доработки.", 2, 1, 120000, "RUB", "Долгосрочное", "6 мес."),
    ("Логотип для кофейни", "Разработка логотипа в трёх вариантах, исходники в векторном формате.", 3, 4, 8000, "RUB", "Одноразовое", "5 дней"),
    ("Фирменный стиль для студии йоги", "Логотип, визитка, шаблоны для социальных сетей и краткое руководство по использованию.", 3, 5, 35000, "RUB", "Одноразовое", "3 нед."),
    ("Иллюстрации для детской книги (12 шт.)", "Цветные иллюстрации в мягком акварельном стиле по готовому тексту.", 3, 8, 60000, "RUB", "Одноразовое", "2 мес."),
    ("Дизайн интерфейса мобильного приложения", "Прототип в Figma: 15 экранов, UI-кит и анимации переходов.", 3, 6, 400, "EUR", "Одноразовое", "2 нед."),
    ("Серия статей о здоровом питании", "Пять статей по 5000 знаков с проверкой фактов и списком источников.", 4, 10, 15000, "RUB", "Одноразовое", "2 нед."),
    ("Ведение корпоративного блога", "Четыре статьи в месяц на логистические темы, согласование тем и публикация.", 4, 9, 90000, "RUB", "Долгосрочное", "6 мес."),
    ("Научно-популярная статья об искусственном интеллекте", "Статья на 8000 знаков для широкой аудитории, без сложной терминологии.", 4, 8, 5000, "RUB", "Одноразовое", "1 нед."),
    ("SEO-тексты для карточек товаров", "Уникальные описания для 100 товаров с ключевыми словами из семантического ядра.", 5, 3, 20000, "RUB", "Одноразовое", "3 нед."),
    ("Ведение социальных сетей интернет-магазина", "Контент-план, подготовка постов и сторис, ответы на комментарии.", 5, 12, 450000, "KZT", "Долгосрочное", "6 мес."),
    ("Перевод технической документации (EN – RU)", "Перевод руководства пользователя на 60 страниц с сохранением терминологии.", 6, 7, 300, "USD", "Одноразовое", "2 нед."),
    ("Перевод сайта на китайский язык", "Перевод и адаптация текстов корпоративного сайта, около 30 страниц.", 6, 9, 2500, "CNY", "Одноразовое", "1 мес."),
    ("Синхронный перевод онлайн-семинара", "Синхронный перевод вебинара длительностью 4 часа (русский – английский).", 6, 11, 12000, "RUB", "Одноразовое", "1 день"),
    ("Монтаж рекламного видеоролика", "Монтаж ролика 60 секунд из готовых материалов, цветокоррекция и титры.", 7, 10, 12000, "RUB", "Одноразовое", "1 нед."),
    ("Озвучивание обучающих курсов", "Озвучивание 40 видеоуроков профессиональным голосом, обработка звука.", 7, 11, 150000, "RUB", "Долгосрочное", "5 мес."),
    ("Ручное тестирование Android-приложения", "Составление тест-кейсов, проверка на разных устройствах, отчёты об ошибках.", 8, 13, 900, "BYN", "Одноразовое", "2 нед."),
    ("Настройка сервера и резервного копирования", "Настройка VPS, веб-сервера, регулярных резервных копий и мониторинга.", 8, 14, 18000, "RUB", "Одноразовое", "3 дня"),
]


class Database:
    def __init__(self, path="freelancer.db"):
        self.path = path
        self.conn = self._connect(path)
        self.conn.executescript(SCHEMA)
        self._seed()

    @staticmethod
    def _connect(path):
        conn = sqlite3.connect(path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _seed(self):
        c = self.conn
        if c.execute("SELECT COUNT(*) FROM categories").fetchone()[0]:
            return
        c.executemany("INSERT INTO categories(name) VALUES (?)", [(n,) for n in CATEGORIES])
        c.executemany("INSERT INTO customers(name, email, customer_type) VALUES (?,?,?)", CUSTOMERS)
        c.executemany("INSERT INTO currencies VALUES (?,?,?,?,'условный курс')", CURRENCIES)
        c.executemany("INSERT INTO tasks(title, description, category_id, customer_id, price, currency_code, task_type, term) "
                      "VALUES (?,?,?,?,?,?,?,?)", TASKS)
        c.commit()

    # ------------------------------------------------------------ пользователи
    def register(self, full_name, email, password, confirm):
        full_name, email = full_name.strip(), email.strip().lower()
        if not (full_name and email and password and confirm):
            return None, "Заполните все поля"
        if not EMAIL_RE.match(email):
            return None, "Введите корректный адрес электронной почты"
        if len(password) < 6:
            return None, "Пароль должен содержать не менее 6 символов"
        if password != confirm:
            return None, "Пароли не совпадают"
        if self.conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            return None, "Пользователь с таким e-mail уже зарегистрирован"
        cur = self.conn.execute("INSERT INTO users(email, password_hash, full_name) VALUES (?,?,?)",
                                (email, make_hash(password), full_name))
        self.conn.commit()
        return cur.lastrowid, None

    def login(self, email, password):
        email = email.strip().lower()
        if not email or not password:
            return None, "Заполните все поля"
        row = self.conn.execute("SELECT user_id, password_hash FROM users WHERE email = ?", (email,)).fetchone()
        if not row or not check_hash(password, row["password_hash"]):
            return None, "Неверный e-mail или пароль"
        return row["user_id"], None

    def get_user(self, user_id):
        return self.conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()

    def update_profile(self, user_id, full_name, resume, phone, messenger, photo_uri):
        full_name = full_name.strip()
        if not full_name:
            return "Введите ФИО"
        phone = phone.strip()
        if phone and not re.fullmatch(r"\d{11}", phone):
            return "Введите номер телефона в формате 89XXXXXXXXX"
        if len(resume) > 500:
            return "Резюме не должно превышать 500 символов"
        self.conn.execute("UPDATE users SET full_name=?, resume=?, phone=?, messenger=?, photo_uri=? WHERE user_id=?",
                          (full_name, resume.strip(), phone, messenger.strip(), photo_uri, user_id))
        self.conn.commit()
        return None

    # ------------------------------------------------------------ задания
    def categories(self):
        return self.conn.execute("SELECT category_id, name FROM categories ORDER BY category_id").fetchall()

    def list_tasks(self, category_id=None, task_type=None, query=""):
        sql = ("SELECT t.task_id, t.title, t.price, t.currency_code, t.task_type, t.term, "
               "c.name AS category, z.name AS customer, "
               "(SELECT ROUND(AVG(task_rating), 1) FROM reviews r WHERE r.task_id = t.task_id) AS avg_task "
               "FROM tasks t JOIN categories c ON c.category_id = t.category_id "
               "JOIN customers z ON z.customer_id = t.customer_id WHERE 1=1")
        args = []
        if category_id:
            sql += " AND t.category_id = ?"; args.append(category_id)
        if task_type:
            sql += " AND t.task_type = ?"; args.append(task_type)
        rows = self.conn.execute(sql + " ORDER BY t.task_id", args).fetchall()
        q = query.strip().lower()
        if q:  # LIKE в SQLite не учитывает регистр кириллицы, поэтому фильтруем в Python
            rows = [r for r in rows if q in r["title"].lower()]
        return rows

    def get_task(self, task_id):
        task = self.conn.execute(
            "SELECT t.*, c.name AS category, z.name AS customer, z.email AS customer_email "
            "FROM tasks t JOIN categories c ON c.category_id = t.category_id "
            "JOIN customers z ON z.customer_id = t.customer_id WHERE t.task_id = ?", (task_id,)).fetchone()
        if not task:
            return None
        avg_task = self.conn.execute("SELECT ROUND(AVG(task_rating),1) FROM reviews WHERE task_id=?", (task_id,)).fetchone()[0]
        avg_cust = self.conn.execute(
            "SELECT ROUND(AVG(r.customer_rating),1) FROM reviews r JOIN tasks t ON t.task_id = r.task_id "
            "WHERE t.customer_id = ?", (task["customer_id"],)).fetchone()[0]
        comments = self.conn.execute(
            "SELECT u.full_name, r.customer_rating, r.comment, r.review_date FROM reviews r "
            "JOIN users u ON u.user_id = r.user_id JOIN tasks t ON t.task_id = r.task_id "
            "WHERE t.customer_id = ? AND r.comment <> '' ORDER BY r.review_id DESC", (task["customer_id"],)).fetchall()
        return {"task": task, "avg_task": avg_task, "avg_customer": avg_cust, "comments": comments}

    # ------------------------------------------------------------ отклики
    def respond(self, user_id, task_id):
        """Регистрирует отклик и возвращает данные для письма заказчику."""
        user = self.get_user(user_id)
        if not all((user["full_name"], user["resume"], user["phone"], user["messenger"])):
            return {"ok": False, "error": "Заполните профиль в личном кабинете (ФИО, резюме, телефон, мессенджер)"}
        if self.conn.execute("SELECT 1 FROM responses WHERE user_id=? AND task_id=?", (user_id, task_id)).fetchone():
            return {"ok": False, "error": "Вы уже откликались на это задание"}
        info = self.get_task(task_id)["task"]
        self.conn.execute("INSERT INTO responses(user_id, task_id, response_date, status) VALUES (?,?,?,'Отправлен')",
                          (user_id, task_id, now()))
        self.conn.commit()
        subject = "Отклик на задание «%s»" % info["title"]
        body = ("Здравствуйте!\n\nМеня заинтересовало Ваше задание «%s».\n\n"
                "Исполнитель: %s\nКраткое резюме: %s\nТелефон: %s\nМессенджер: %s\n\n"
                "Готов обсудить условия сотрудничества.") % (
            info["title"], user["full_name"], user["resume"], user["phone"], user["messenger"])
        return {"ok": True, "to": info["customer_email"], "subject": subject, "body": body}

    def user_responses(self, user_id):
        return self.conn.execute(
            "SELECT r.response_id, r.task_id, r.response_date, r.status, r.done_date, t.title, z.name AS customer "
            "FROM responses r JOIN tasks t ON t.task_id = r.task_id JOIN customers z ON z.customer_id = t.customer_id "
            "WHERE r.user_id = ? ORDER BY r.response_id DESC", (user_id,)).fetchall()

    def response_status(self, user_id, task_id):
        row = self.conn.execute("SELECT status FROM responses WHERE user_id=? AND task_id=?", (user_id, task_id)).fetchone()
        return row["status"] if row else None

    def set_status(self, response_id, status):
        if status not in STATUSES:
            return
        self.conn.execute("UPDATE responses SET status=?, done_date=? WHERE response_id=?",
                          (status, now() if status == "Выполнен" else None, response_id))
        self.conn.commit()

    # ------------------------------------------------------------ отзывы
    def review_error(self, user_id, task_id):
        status = self.response_status(user_id, task_id)
        if status != "Выполнен":
            return "Оценка доступна после выполнения задания"
        if self.conn.execute("SELECT 1 FROM reviews WHERE user_id=? AND task_id=?", (user_id, task_id)).fetchone():
            return "Отзыв по этому заданию уже оставлен"
        return None

    def add_review(self, user_id, task_id, task_rating, customer_rating, comment):
        err = self.review_error(user_id, task_id)
        if err:
            return err
        try:
            tr, cr = int(task_rating), int(customer_rating)
        except (TypeError, ValueError):
            return "Выберите оценки от 1 до 5"
        if not (1 <= tr <= 5 and 1 <= cr <= 5):
            return "Выберите оценки от 1 до 5"
        self.conn.execute("INSERT INTO reviews(user_id, task_id, task_rating, customer_rating, comment, review_date) "
                          "VALUES (?,?,?,?,?,?)", (user_id, task_id, tr, cr, comment.strip(), now()))
        self.conn.commit()
        return None

    # ------------------------------------------------------------ статистика и валюты
    def stats(self, user_id):
        """Число выполненных заказов и сумма в рублях: Σ цена × курс / номинал."""
        rows = self.conn.execute(
            "SELECT t.price, c.nominal, c.rate FROM responses r JOIN tasks t ON t.task_id = r.task_id "
            "JOIN currencies c ON c.currency_code = t.currency_code WHERE r.user_id = ? AND r.status = 'Выполнен'",
            (user_id,)).fetchall()
        return len(rows), sum(r["price"] * r["rate"] / r["nominal"] for r in rows)

    def rates_date(self):
        row = self.conn.execute("SELECT rate_date FROM currencies WHERE currency_code = 'USD'").fetchone()
        return row["rate_date"] if row else ""

    @staticmethod
    def update_rates_from_cbr(path, timeout=6):
        """Обновляет курсы из XML Центрального банка РФ. Возвращает True при успехе.
        Вызывать можно из фонового потока: создаётся собственное соединение."""
        try:
            with urllib.request.urlopen(CBR_URL, timeout=timeout) as resp:
                root = ET.fromstring(resp.read())
            date = root.attrib.get("Date", "")
            conn = Database._connect(path)
            updated = 0
            for v in root.findall("Valute"):
                code = v.findtext("CharCode")
                nominal = int(v.findtext("Nominal"))
                value = float(v.findtext("Value").replace(",", "."))
                cur = conn.execute("UPDATE currencies SET nominal=?, rate=?, rate_date=? WHERE currency_code=?",
                                   (nominal, value, date, code))
                updated += cur.rowcount
            conn.commit()
            conn.close()
            return updated > 0
        except Exception:
            return False
