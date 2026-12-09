import json
import argostranslate.package
import argostranslate.translate
from de_to_en import translate
from text_to_speech import play
from pynput import keyboard
import tkinter as tk
import time
import keyboard
import tkinter as tk
import os
from piper_tts.voice import PiperVoice
import threading

from_code = "de"
to_code = "en"

DOWNLOAD = False

if DOWNLOAD:
    # Download and install Argos Translate package
    argostranslate.package.update_package_index()
    available_packages = argostranslate.package.get_available_packages()
    package_to_install = next(
        filter(
            lambda x: x.from_code == from_code and x.to_code == to_code,
            available_packages,
        )
    )
    argostranslate.package.install_from_path(package_to_install.download())

# Load languages and translation model
installed_languages = argostranslate.translate.get_installed_languages()
from_lang = next(lang for lang in installed_languages if lang.code == from_code)
to_lang = next(lang for lang in installed_languages if lang.code == to_code)
translation = from_lang.get_translation(to_lang)

model_path = "tts_models/de_DE-mls-medium/de_DE-mls-medium.onnx"

if not os.path.exists(model_path):
    raise FileNotFoundError(f"Model not found: {model_path}")

voice = PiperVoice.load(model_path)

root = tk.Tk()
root.withdraw()  # Hide the empty tkinter window

last_text = ""
pressed_key = ""

# 1. Create ONE persistent root instance when the script starts, and hide it
_root = None


def _get_root():
    global _root
    if _root is None:
        _root = tk.Tk()
        _root.withdraw()  # Keep the main root hidden
    return _root


def on_key_press(event):
    global pressed_key
    pressed_key = event.name


keyboard.on_press(on_key_press)


def open_ui(text, main_trans, alt_transs):
    root = _get_root()

    # 2. Use Toplevel instead of Tk() for repeatable popup windows
    win = tk.Toplevel(root)
    win.title("Definition")
    win.configure(bg="black")
    win.geometry("300x250+0+0")

    def close_win():
        win.destroy()
        root.quit()  # 3. Exit mainloop() cleanly without destroying _root

    # Handle clicking the window's 'X' button the same way
    win.protocol("WM_DELETE_WINDOW", close_win)

    tk.Label(win, text=f"{text}", bg="black", fg="white").pack(pady=10)

    def play_audio():
        threading.Thread(
            target=play, kwargs={"text": text, "voice": voice}, daemon=True
        ).start()

    tk.Button(
        win,
        text="🔊",
        command=lambda: play(text=text, voice=voice),
        bg="black",
        fg="white",
        activebackground="#333333",
        activeforeground="white",
    ).pack()

    tk.Label(win, text=f"Definition: {main_trans}", bg="black", fg="white").pack(
        pady=10
    )

    others = "\n ".join(alt_transs)
    tk.Label(win, text=f"Others: {others}", bg="black", fg="white").pack(pady=10)

    tk.Button(
        win,
        text="Close",
        command=close_win,
        bg="black",
        fg="white",
        activebackground="#333333",
        activeforeground="white",
    ).pack(pady=10)

    # Bring window to front
    win.lift()
    win.focus_force()

    # 4. Run mainloop; it will exit cleanly when root.quit() is called
    root.mainloop()


##-------------------------------------------------------------------------------------


while True and pressed_key != "esc":
    try:
        # Read the PRIMARY selection buffer (mouse highlight)
        current_text = root.selection_get(selection="PRIMARY")

        if current_text and current_text != last_text:

            if pressed_key.lower() == "d":
                pressed_key = ""
                last_text = current_text
                main_trans, alt_transs = translate(
                    text=current_text, translation=translation
                )
                open_ui(current_text, main_trans, alt_transs)

    except tk.TclError:
        # Occurs when nothing is highlighted or selection is non-text
        pass

    time.sleep(0.5)
