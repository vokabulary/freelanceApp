[app]
title = Freelancer
package.name = freelancer
package.domain = org.example

source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf
source.include_patterns = main.py, ui.kv, database.py, requirements.txt

version = 0.1

requirements = python3,kivy==2.3.0,pyjnius

android.permissions = INTERNET

android.api = 33
android.minapi = 21
android.ndk = 25b
android.sdk = 24
android.buildtools = 30.0.3
android.build_tools_version = 34.0.0
android.skip_update = True
android.accept_sdk_license = True

orientation = portrait
fullscreen = 0

[buildozer]
log_level = 2
warn_on_root = 1
