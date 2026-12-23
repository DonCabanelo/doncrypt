# шифрование тут
import os
import secrets
import string

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt


def make_key(password, salt):
    # медленно специально, от перебора
    kdf = Scrypt(salt=salt, length=32, n=2**17, r=8, p=1)
    return kdf.derive(password.encode())


def encrypt(data, password):
    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = make_key(password, salt)
    # salt и nonce не секрет, пихаю в начало
    return salt + nonce + AESGCM(key).encrypt(nonce, data, None)


def decrypt(data, password):
    salt = data[:16]
    nonce = data[16:28]
    key = make_key(password, salt)
    return AESGCM(key).decrypt(nonce, data[28:], None)


def gen_password(length=20):
    chars = string.ascii_letters + string.digits + "!@#$%&*?"
    password = ""
    for i in range(length):
        password += secrets.choice(chars)  # не random!!
    return password
