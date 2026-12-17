[app]

# Название и пакет
title = Freelancer
package.name = freelancer
package.domain = org.vokabukary

# Исходники
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf,json
# Явно перечисляем ваши файлы, чтобы они точно попали в APK
source.include_patterns = main.py,ui.kv,database.py,requirements.txt

version = 0.1

# Зависимости (pyjnius нужен для open_mail в main.py)
requirements = python3,kivy==2.3.0,pyjnius

# Разрешения (INTERNET обязателен для загрузки курсов ЦБ РФ)
android.permissions = INTERNET

# --- КЛЮЧЕВЫЕ НАСТРОЙКИ SDK / NDK (используем системный SDK с GitHub runner) ---
android.sdk_path = /usr/local/lib/android/sdk
android.api = 33
android.minapi = 21
android.ndk = 25b
android.ndk_api = 21
android.build_tools_version = 34.0.0
android.accept_sdk_license = True

# Отключаем автоматический апдейт SDK до rc-версий вроде 38.0.0rc1
android.skip_update = True

# Ориентация и режим экрана
orientation = portrait
fullscreen = 0

# Иконка (если нет своей — можно закомментировать)
# icon.filename = %(source.dir)s/icon.png

[buildozer]
log_level = 2
warn_on_root = 1
