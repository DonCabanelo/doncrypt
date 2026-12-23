import base64
import ctypes
import json
import os
import sys
from tkinter import filedialog, messagebox

import customtkinter as ctk

from crypto import encrypt, decrypt, gen_password

# цвета
BG = "#050505"
SIDE = "#0b0b0c"
CARD = "#111113"
FIELD = "#19191c"
HOVER = "#242428"
TEXT = "#e8e8ea"
MUTED = "#77777f"
GREEN = "#cbd65f"
RED = "#5a1d1d"

# не в папке проекта, а то залью на гит
VAULT = os.path.join(os.path.expanduser("~"), "doncrypt.vault")
ICON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico")

master = ""
passwords = []
clip_timer = None


# всякое
def say(text):
    status.configure(text=text)


def copy(text):
    global clip_timer
    if not text:
        say("копировать нечего")
        return
    app.clipboard_clear()
    app.clipboard_append(text)
    # чистим буфер через 20 сек
    if clip_timer:
        app.after_cancel(clip_timer)
    clip_timer = app.after(20000, clear_clipboard)
    say("скопировано, буфер очистится через 20 сек")


def clear_clipboard():
    app.clipboard_clear()
    say("буфер очищен")


def button(parent, text, command, main=False, width=150):
    return ctk.CTkButton(parent, text=text, command=command, width=width, height=38,
                         corner_radius=10, fg_color=GREEN if main else FIELD,
                         hover_color="#aab344" if main else HOVER,
                         text_color=BG if main else TEXT)


def field(parent, text, hide=False):
    e = ctk.CTkEntry(parent, placeholder_text=text, height=40, corner_radius=10,
                     fg_color=FIELD, border_width=0, text_color=TEXT,
                     show="•" if hide else "")
    e.pack(fill="x", pady=4)
    return e


def clear(e):
    if e.get():  # а то подсказка пропадает
        e.delete(0, "end")


def show_hide(*entries):
    for e in entries:
        e.configure(show="" if e.cget("show") else "•")


def ru_hotkeys(event):
    # фикс ctrl+c/v на русской раскладке
    actions = {67: "<<Copy>>", 86: "<<Paste>>", 88: "<<Cut>>", 65: "<<SelectAll>>"}
    if os.name == "nt" and event.keycode in actions and event.keysym.lower() not in "cvxa":
        event.widget.event_generate(actions[event.keycode])


# шифратор
def encrypt_text():
    password = cipher_pass.get()
    text = textbox.get("1.0", "end-1c")
    if not password or not text:
        say("введи пароль и текст")
        return
    result = base64.b64encode(encrypt(text.encode(), password)).decode()
    textbox.delete("1.0", "end")
    textbox.insert("1.0", result)
    say("зашифровано")


def decrypt_text():
    try:
        data = base64.b64decode(textbox.get("1.0", "end-1c"))
        result = decrypt(data, cipher_pass.get()).decode()
    except Exception:
        say("неверный пароль или кривой текст")
        return
    textbox.delete("1.0", "end")
    textbox.insert("1.0", result)
    say("расшифровано")


def encrypt_file():
    password = cipher_pass.get()
    if not password:
        say("сначала пароль")
        return
    path = filedialog.askopenfilename()
    if not path:
        return
    if os.path.exists(path + ".don"):
        say("такой .don уже есть")
        return
    with open(path, "rb") as f:
        data = f.read()
    with open(path + ".don", "wb") as f:
        f.write(encrypt(data, password))
    say("файл зашифрован")


def clear_text():
    textbox.delete("1.0", "end")


def decrypt_file():
    path = filedialog.askopenfilename(filetypes=[("DonCrypt", "*.don")])
    if not path:
        return
    new_path = path[:-4]  # убрал .don
    if os.path.exists(new_path):
        say("оригинал уже лежит рядом, не затираю")
        return
    try:
        with open(path, "rb") as f:
            data = decrypt(f.read(), cipher_pass.get())
    except Exception:
        say("неверный пароль или битый файл")
        return
    with open(new_path, "wb") as f:
        f.write(data)
    say("файл расшифрован")


# генератор
def new_password():
    output.delete(0, "end")
    output.insert(0, gen_password(int(slider.get())))
    say("новый пароль готов")


def change_length(value):
    length_label.configure(text=f"Длина: {int(value)}")
    new_password()


# сейф
def save():
    data = json.dumps(passwords).encode()
    # через tmp чтоб сейф не побился
    with open(VAULT + ".tmp", "wb") as f:
        f.write(encrypt(data, master))
    os.replace(VAULT + ".tmp", VAULT)


def open_vault():
    global master, passwords
    password = master_entry.get()
    if os.path.exists(VAULT):
        try:
            with open(VAULT, "rb") as f:
                passwords = json.loads(decrypt(f.read(), password))
        except Exception:
            say("неверный мастер-пароль")
            return
        master = password
    else:
        if len(password) < 12:
            say("придумай мастер-пароль от 12 символов")
            return
        if password != repeat_entry.get():
            say("пароли не совпали")
            return
        master = password
        save()
    clear(master_entry)
    clear(repeat_entry)
    app.focus()
    lock_frame.pack_forget()
    vault_frame.pack(fill="both", expand=True)
    show_list()
    say("сейф открыт")


def close_vault():
    global master, passwords
    master = ""
    passwords = []
    clear(search_entry)
    show_list()
    vault_frame.pack_forget()
    repeat_entry.pack_forget()
    lock_frame.pack(fill="x", padx=110, pady=60)
    lock_title.configure(text="Сейф закрыт")
    say("сейф закрыт")


def add_password():
    if not site_entry.get():
        say("напиши сервис")
        return
    passwords.append({
        "site": site_entry.get(),
        "login": login_entry.get(),
        "password": pass_entry.get() or gen_password(),
    })
    save()
    for e in (site_entry, login_entry, pass_entry):
        if e.get():  # а то подсказка пропадает
            e.delete(0, "end")
    show_list()
    say("сохранил")


def delete_password(item):
    if not messagebox.askyesno("DonCrypt", f"Удалить {item['site']}?"):
        return
    passwords.remove(item)
    save()
    show_list()
    say("удалил")


def show_list():
    for widget in list_frame.winfo_children():
        widget.destroy()

    query = search_entry.get().lower()
    found = [p for p in passwords if query in (p["site"] + " " + p["login"]).lower()]

    if not found:
        ctk.CTkLabel(list_frame, text="пока пусто", text_color=MUTED).pack(pady=20)

    for item in found:
        row = ctk.CTkFrame(list_frame, fg_color=FIELD, corner_radius=10)
        row.pack(fill="x", pady=3)
        # без item=item не работает
        button(row, "✕", lambda item=item: delete_password(item), width=34).pack(side="right", padx=6, pady=6)
        button(row, "пароль", lambda item=item: copy(item["password"]), True, 80).pack(side="right")
        button(row, "логин", lambda item=item: copy(item["login"]), width=70).pack(side="right", padx=6)
        name = f"{item['site']}  ·  {item['login']}"
        ctk.CTkLabel(row, text=name[:30], text_color=TEXT).pack(side="left", padx=12)


# страницы
def open_page(name):
    for key, page in pages.items():
        page.pack_forget()
        menu[key].configure(fg_color="transparent", text_color=MUTED)
    pages[name].pack(fill="both", expand=True, padx=20, pady=18)
    menu[name].configure(fg_color=FIELD, text_color=GREEN)
    title.configure(text=name)
    say("")


# окно
if sys.platform == "win32":
    # иконка в панели задач
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("doncabanelo.doncrypt")

ctk.set_appearance_mode("dark")
app = ctk.CTk(fg_color=BG)
app.title("DonCrypt")
app.geometry("820x600")
app.minsize(820, 600)
if sys.platform == "win32":
    app.iconbitmap(ICON)
app.bind_all("<Control-KeyPress>", ru_hotkeys)

# меню слева
side = ctk.CTkFrame(app, width=180, corner_radius=0, fg_color=SIDE)
side.pack(side="left", fill="y")
side.pack_propagate(False)
ctk.CTkLabel(side, text="DonCrypt", text_color=GREEN, font=("Consolas", 24, "bold")).pack(pady=(24, 26))

content = ctk.CTkFrame(app, fg_color=BG)
content.pack(side="left", fill="both", expand=True, padx=20, pady=14)
title = ctk.CTkLabel(content, text="", text_color=TEXT, font=("Segoe UI", 22, "bold"), anchor="w")
title.pack(fill="x", pady=(4, 10))
status = ctk.CTkLabel(content, text="", text_color=MUTED, anchor="w")
status.pack(side="bottom", fill="x")
card = ctk.CTkFrame(content, fg_color=CARD, corner_radius=16)
card.pack(fill="both", expand=True)

pages = {}
menu = {}
for name in ("Шифратор", "Генератор", "Сейф"):
    pages[name] = ctk.CTkFrame(card, fg_color="transparent")
    menu[name] = ctk.CTkButton(side, text=name, anchor="w", height=42, corner_radius=10,
                               hover_color=HOVER, command=lambda n=name: open_page(n))
    menu[name].pack(fill="x", padx=12, pady=3)

# шифратор
page = pages["Шифратор"]
cipher_pass = field(page, "Пароль для шифрования", hide=True)
ctk.CTkSwitch(page, text="показать пароль", progress_color=GREEN, text_color=MUTED,
              command=lambda: show_hide(cipher_pass)).pack(anchor="w", pady=4)

# низ первым, а то кнопки уезжают
files = ctk.CTkFrame(page, fg_color="transparent")
files.pack(side="bottom", pady=(6, 0))
button(files, "Зашифровать файл", encrypt_file, width=190).pack(side="left", padx=4)
button(files, "Расшифровать файл", decrypt_file, width=190).pack(side="left", padx=4)
row = ctk.CTkFrame(page, fg_color="transparent")
row.pack(side="bottom", pady=4)
button(row, "Зашифровать", encrypt_text, True, 135).pack(side="left", padx=4)
button(row, "Расшифровать", decrypt_text, True, 135).pack(side="left", padx=4)
button(row, "Копировать", lambda: copy(textbox.get("1.0", "end-1c")), width=110).pack(side="left", padx=4)
button(row, "Очистить", clear_text, width=90).pack(side="left", padx=4)
textbox = ctk.CTkTextbox(page, fg_color=FIELD, text_color=TEXT, corner_radius=10,
                         font=("Consolas", 13), height=100)
textbox.pack(fill="both", expand=True, pady=6)

# генератор
page = pages["Генератор"]
output = field(page, "тут будет пароль")
output.configure(height=60, font=("Consolas", 20), justify="center")
length_label = ctk.CTkLabel(page, text="Длина: 20", text_color=TEXT)
length_label.pack(pady=(24, 4))
slider = ctk.CTkSlider(page, from_=8, to=48, number_of_steps=40, fg_color=HOVER,
                       button_color=GREEN, button_hover_color="#aab344",
                       progress_color=GREEN, command=change_length)
slider.set(20)
slider.pack(fill="x", padx=30)
row = ctk.CTkFrame(page, fg_color="transparent")
row.pack(pady=30)
button(row, "Сгенерить", new_password, True).pack(side="left", padx=5)
button(row, "Копировать", lambda: copy(output.get())).pack(side="left", padx=5)

# сейф: экран с замком
page = pages["Сейф"]
lock_frame = ctk.CTkFrame(page, fg_color="transparent")
lock_frame.pack(fill="x", padx=110, pady=60)
first_time = not os.path.exists(VAULT)
lock_title = ctk.CTkLabel(lock_frame, text="Придумай мастер-пароль" if first_time else "Сейф закрыт",
                          text_color=TEXT, font=("Segoe UI", 16))
lock_title.pack(pady=10)
master_entry = field(lock_frame, "мастер-пароль", hide=True)
repeat_entry = field(lock_frame, "повтори пароль", hide=True)
if not first_time:
    repeat_entry.pack_forget()  # повтор только 1 раз
master_entry.bind("<Return>", lambda event: open_vault())
repeat_entry.bind("<Return>", lambda event: open_vault())
button(lock_frame, "Открыть", open_vault, True).pack(fill="x", pady=10)

# сейф: внутри
vault_frame = ctk.CTkFrame(page, fg_color="transparent")
top = ctk.CTkFrame(vault_frame, fg_color="transparent")
top.pack(fill="x")
top.grid_columnconfigure((0, 1, 2), weight=1, uniform="a")
entries = []
for i, (hint, hide) in enumerate([("сервис", False), ("логин", False), ("пароль / пусто = авто", True)]):
    e = ctk.CTkEntry(top, placeholder_text=hint, height=40, corner_radius=10, fg_color=FIELD,
                     border_width=0, text_color=TEXT, show="•" if hide else "")
    e.grid(row=0, column=i, padx=3, sticky="ew")
    e.bind("<Return>", lambda event: add_password())
    entries.append(e)
site_entry, login_entry, pass_entry = entries
row = ctk.CTkFrame(vault_frame, fg_color="transparent")
row.pack(fill="x", pady=8)
button(row, "+ Добавить", add_password, True, 130).pack(side="left", padx=3)
button(row, "Закрыть сейф", close_vault, width=130).pack(side="right", padx=3)
search_entry = field(vault_frame, "поиск по сервису или логину")
search_entry.bind("<KeyRelease>", lambda event: show_list())
list_frame = ctk.CTkScrollableFrame(vault_frame, fg_color="transparent")
list_frame.pack(fill="both", expand=True)

open_page("Шифратор")
app.mainloop()
