# Приложение для фрилансеров (Kivy)

Запуск:
    pip install kivy
    python main.py

Файлы: main.py (интерфейс), ui.kv (разметка экранов), database.py (SQLite, бизнес-логика).
База freelancer.db создаётся при первом запуске в папке данных приложения и сразу содержит 23 задания.
Курсы валют загружаются с сайта ЦБ РФ; без интернета используются сохранённые (условные при первом запуске).

Сборка под Android (buildozer.spec):
    requirements = python3,kivy
    android.permissions = INTERNET
