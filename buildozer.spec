[app]
title= My Capybara
package.name= mycapybara
package.domain= org.opensource.mycapybara
source.dir= .
source.include_exts= py,kv,png,wav
icon.filename = %(source.dir)s/assets/icon.png
source.exclude_dirs= __pycache__,bin,.venv,.git,.github,tests,.buildozer
version= 1.1.0
orientation= portrait

requirements= python3,kivy==2.3.2,pygame==2.6.1,kivymd==2.0.0,pillow,materialyoucolor==3.1.0,materialshapes,pycairo,ffpyplayer,exceptiongroup,asyncgui,asynckivy==0.6.4,android

p4a.branch= develop
android.api=36
android.ndk=29
android.archs= arm64-v8a
android.accept_sdk_license=True
