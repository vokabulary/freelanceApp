[app]

title = Freelancer
package.name = freelancer
package.domain = org.vokabukary

source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf,json
source.include_patterns = main.py,ui.kv,database.py,requirements.txt

version = 0.1

requirements = python3,kivy==2.3.0,pyjnius

android.permissions = INTERNET

android.sdk_path = /usr/local/lib/android/sdk
android.api = 33
android.minapi = 21
android.ndk = 25b
android.ndk_api = 21
android.build_tools_version = 34.0.0
android.accept_sdk_license = True
android.skip_update = False

orientation = portrait
fullscreen = 0

[buildozer]
log_level = 2
warn_on_root = 1
