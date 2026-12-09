import keyboard
from time import sleep

pressed_key = ""


def on_key_press(event):
    global pressed_key
    pressed_key = event.name


keyboard.on_press(on_key_press)

while True and pressed_key != "esc":
    print("in")
    sleep(0.5)

keyboard.wait("esc")

print("ended")
