# CardDocket for Android

The same Python app as on a computer, inside one Android app. Nothing else is needed on the phone, and there is no server.

- `../carddocket` is packed unchanged, with Python 3.13 from [Chaquopy](https://chaquo.com/chaquopy/).
- `app/src/main/python/ui` is the page for phones: one HTML file and the Anek Latin font (SIL Open Font License).
- `app/src/main/python/phone.py` starts the local server. Other apps on a phone can reach a local port, so it uses a new port and a new key on every start, and answers only the window that has the key.
- `PIL`, `pypdfium2.py` and `cryptography` in the same folder stand in for libraries that have no Android build. The first two are only for drawing PDF pages, which CardDocket never does. The third unlocks PDFs with Android's own AES.
- `MainActivity.java` is the window: the screen lock, UPI links, and the edges of the screen.

It asks for internet access and the screen lock, nothing else. Bills and the Gmail key stay in the app's private folder. They are left out of backups and of transfers to a new phone, and are deleted when you uninstall the app.

## Build and test

GitHub does both on every push that changes the app (`.github/workflows/android.yml`). The normal tests run inside the app on emulators with Android 16 and 17, together with real taps, locked PDFs, the connection to Gmail and the lock. Only made-up cards are used. If all of it passes, `CardDocket` is at the foot of the run's page: a zip with the app in it, because Chrome on Android can hang at 100% on a plain `.apk`.

On a computer with the Android SDK and Gradle 8.14:

    pip install -r requirements.txt -r tests/requirements.txt
    python android/check/make.py
    gradle -p android assembleRelease

## Signing

Android installs an update over the old app only if both have the same signature. The app from GitHub is signed with a key that is made new for each build, so for now remove the old one before you install a new one. Never commit a signing key while the repository is public.
