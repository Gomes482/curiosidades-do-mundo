import base64, json, re
from pathlib import Path
from html.parser import HTMLParser

root = Path(__file__).resolve().parents[1]
pauta = json.loads((root / "editorial/pauta.json").read_text(encoding="utf-8"))
html = (root / "previa/index.html").read_text(encoding="utf-8")
assert pauta["edicao"] == 15 and len(pauta["materias"]) == 8
for materia in pauta["materias"]:
    for campo in ("fonte", "imagem_url", "fonte_direitos", "credito", "direitos"):
        assert materia.get(campo), (materia["titulo"], campo)
class Check(HTMLParser):
    def __init__(self):
        super().__init__()
        self.photos = []
        self.lia = []
        self.pages = 0
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "section" and "page" in a.get("class", "").split():
            self.pages += 1
        if tag == "img":
            src = a.get("src", "")
            if src.startswith("data:image/jpeg;base64,"):
                data = base64.b64decode(src.split(",", 1)[1], validate=True)
                assert data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9")
                if "lia-face" in a.get("class", "").split():
                    self.lia.append(data)
                else:
                    assert a.get("alt"), "Fotografia sem descrição"
                    self.photos.append(data)
            elif src.startswith("data:image/svg+xml,") and "lia-face" in a.get("class", "").split():
                self.lia.append(src)
parser = Check()
parser.feed(html)
assert parser.pages == 10
assert len(parser.photos) == 8 and len(set(parser.photos)) == 8, ("Fotografias", len(parser.photos), len(set(parser.photos)))
assert len(parser.lia) == 8 and len(set(parser.lia)) == 1, ("Lia", len(parser.lia), len(set(parser.lia)))
print("Estrutura, créditos e integridade básica dos oito JPEGs: OK. Validação visual e HTTPS ainda necessárias.")
