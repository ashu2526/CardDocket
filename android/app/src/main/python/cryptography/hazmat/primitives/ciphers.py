"""AES in CBC mode without padding, by Android (javax.crypto)."""
from types import SimpleNamespace


class AES:
    def __init__(self, key):
        self.key = bytes(key)


class CBC:
    def __init__(self, iv):
        self.iv = bytes(iv)


algorithms, modes = SimpleNamespace(AES=AES), SimpleNamespace(CBC=CBC)


class Cipher:
    def __init__(self, algorithm, mode, backend=None):
        self.key, self.iv = algorithm.key, mode.iv

    def encryptor(self):
        return Run(1, self.key, self.iv)   # Cipher.ENCRYPT_MODE

    def decryptor(self):
        return Run(2, self.key, self.iv)   # Cipher.DECRYPT_MODE


class Run:
    def __init__(self, way, key, iv):
        from java import jarray, jbyte
        from javax.crypto import Cipher as Java
        from javax.crypto.spec import IvParameterSpec, SecretKeySpec
        self.array = jarray(jbyte)
        self.java = Java.getInstance("AES/CBC/NoPadding")
        self.java.init(way, SecretKeySpec(self.array(key), "AES"), IvParameterSpec(self.array(iv)))

    def update(self, data):
        return bytes(self.java.update(self.array(bytes(data))) or b"")

    def finalize(self):
        return bytes(self.java.doFinal() or b"")
