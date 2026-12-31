"""Runs inside the app on an emulator: the normal tests, and the parts that only exist on Android."""
import glob, io, json, os, ssl, socket, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))


def aes(way, key, iv, data):
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    c = Cipher(algorithms.AES(key), modes.CBC(iv))
    r = c.encryptor() if way == 1 else c.decryptor()
    return r.update(data) + r.finalize()


def lend_pypdf_aes():
    """The tests make their locked PDFs with pypdf, which has no AES of its own here."""
    import PIL
    PIL.__version__ = "0"   # pypdf asks for it
    import pypdf._encryption as e
    ecb = lambda way: lambda key, data: b"".join(aes(way, key, bytes(16), data[i:i + 16]) for i in range(0, len(data), 16))

    class AES(e.CryptBase):
        def __init__(self, key):
            self.key = key

        def encrypt(self, data):
            iv, n = os.urandom(16), 16 - len(data) % 16
            return iv + aes(1, self.key, iv, data + bytes([n]) * n)

        def decrypt(self, data):
            d = aes(2, self.key, data[:16], data[16:])
            return d[:-d[-1]] if d else d
    e.CryptAES, e.aes_ecb_encrypt, e.aes_ecb_decrypt = AES, ecb(1), ecb(2)
    e.aes_cbc_encrypt = lambda key, iv, data: aes(1, key, iv, data)
    e.aes_cbc_decrypt = lambda key, iv, data: aes(2, key, iv, data)


class OnlyHere(unittest.TestCase):
    def test_aes_known_answer(self):   # NIST SP 800-38A, F.2.1 and F.2.5
        iv, block = bytes(range(16)), bytes.fromhex("6bc1bee22e409f96e93d7e117393172a")
        for key, want in (("2b7e151628aed2a6abf7158809cf4f3c", "7649abac8119b246cee98e9b12e9197d"),
                          ("603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dff4", "f58c4c04d6e5f1ba779eabfb5f7bfbd6")):
            self.assertEqual(aes(1, bytes.fromhex(key), iv, block).hex(), want)
            self.assertEqual(aes(2, bytes.fromhex(key), iv, bytes.fromhex(want)), block)

    def test_locked_pdfs_from_the_real_library(self):
        import pdfplumber
        from pdfminer.pdfdocument import PDFPasswordIncorrect
        want = json.load(open(HERE + "/locked/text.json")).split("\n")
        files = glob.glob(HERE + "/locked/*.pdf")
        self.assertEqual(len(files), 4)
        for f in files:
            with pdfplumber.open(f, password="ASHA0407") as p:
                got = p.pages[0].extract_text().split("\n")
            self.assertEqual(got[:50], want[:50], f)
            with self.assertRaises(Exception):
                pdfplumber.open(f, password="WRONG")

    def test_gmail_answers_over_tls(self):
        with socket.create_connection(("imap.gmail.com", 993), 20) as s, ssl.create_default_context().wrap_socket(s, server_hostname="imap.gmail.com") as t:
            self.assertIn(b"OK", t.recv(200))
        with socket.create_connection(("imap.gmail.com", 993), 20) as s, self.assertRaises(ssl.SSLCertVerificationError):
            ssl.create_default_context().wrap_socket(s, server_hostname="example.com")

    def test_the_app_starts(self):
        import urllib.request, urllib.error
        import phone
        url = phone.demo()
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(url + "api/state")
        self.assertEqual(e.exception.code, 403)
        r = urllib.request.urlopen(urllib.request.Request(url + "api/state", headers={"Cookie": "key=" + phone.KEY}))
        self.assertTrue(json.load(r)["cards"])


def run():
    lend_pypdf_aes()
    suite = unittest.TestSuite([unittest.defaultTestLoader.discover(HERE), unittest.defaultTestLoader.loadTestsFromTestCase(OnlyHere)])
    out = io.StringIO()
    r = unittest.TextTestRunner(out, verbosity=1).run(suite)
    return ("" if r.wasSuccessful() and r.testsRun > 40 else "FAILED\n") + out.getvalue()
