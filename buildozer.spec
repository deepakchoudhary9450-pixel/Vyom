[app]
title = Vyom: Your Stargazing Destination
package.name = vyom
package.domain = org.vyom

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json

version = 1.0.0
requirements = python3,kivy==2.3.0,plyer,requests,urllib3,chardet,idna,certifi

# Auto-rotate between Portrait and Landscape
orientation = all

fullscreen = 0
android.permissions = INTERNET,CAMERA,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION
android.api = 34
android.minapi = 21
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
