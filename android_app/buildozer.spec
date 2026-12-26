
[app]

title = PyRP360
package.name = pyrp360
package.domain = org.pyrp360

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,rp360p

version = 0.1

requirements = python3,kivy,pyjnius,usb4a,usbserial4a

android.p4a_whitelist = lib-dynload/termios.so

orientation = portrait
fullscreen = 0

android.api = 35
android.sdk_path = /usr/local/lib/android/sdk
android.skip_update = True
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
p4a.branch = develop

[buildozer]

log_level = 2
warn_on_root = 1
