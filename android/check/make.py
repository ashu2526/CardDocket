"""Packs what the emulator test needs: the normal tests, pypdf, and locked PDFs made here by the real cryptography library."""
import json, os, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import pypdf

out = os.path.join(ROOT, "android/app/build/check/check.zip")
os.makedirs(os.path.dirname(out), exist_ok=True)
import io
from pypdf import PdfReader, PdfWriter
import fake

text = "\n".join(f"Made-up line {n} for a locked statement" for n in range(60))
plain, locked = fake.pdf(text, None), {}
for way in "RC4-128", "AES-128", "AES-256-R5", "AES-256":
    w, f = PdfWriter(clone_from=PdfReader(io.BytesIO(plain))), io.BytesIO()
    w.encrypt("ASHA0407", algorithm=way)
    w.write(f)
    locked[way] = f.getvalue()
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for folder, to in ((os.path.join(ROOT, "tests"), "tests"), (os.path.dirname(pypdf.__file__), "tests/pypdf")):
        for p, _, names in os.walk(folder):
            for n in names:
                if n.endswith((".py", ".typed")):
                    z.write(os.path.join(p, n), os.path.join(to, os.path.relpath(os.path.join(p, n), folder)))
    z.write(os.path.join(os.path.dirname(os.path.abspath(__file__)), "on_phone.py"), "tests/on_phone.py")
    for way, data in locked.items():
        z.writestr(f"tests/locked/{way}.pdf", data)
    z.writestr("tests/locked/text.json", json.dumps(text))
print(out)
