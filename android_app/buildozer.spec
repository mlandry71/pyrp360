[app]

title = PyRP360
package.name = pyrp360
package.domain = org.pyrp360

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json

version = 0.1

requirements = python3,kivy

orientation = portrait
fullscreen = 0

[buildozer]

log_level = 2
warn_on_root = 1

[android]

android.api = 35
android.build_tools_version = 35.0.0
android.minapi = 23
android.archs = arm64-v8a
android.accept_sdk_license = True
