import base64, json, pathlib, copy, io
from bs4 import BeautifulSoup
from PIL import Image
root=pathlib.Path(__file__).resolve().parents[1]
out=root/'teste-editorial'
template=BeautifulSoup((root/'index.html').read_text(encoding='utf-8'),'html.parser')
pages=template.select('section.page')
lia=template.select_one('img.lia-face')['src']
manifest=root/'editorial'/'pauta.json'
if manifest.exists():
    data=json.loads(manifest.read_text(encoding='utf-8'))
    assert len(data['materias'])==8
    assert len({m['fonte'] for m in data['materias']})==8
    report={m['source']:m for m in json.loads((out/'relatorio.json').read_text()) if m['ok']}
    for page,m in zip(pages[1:9],data['materias']):
        assert all(m.get(k) for k in ('titulo','texto','lia','tema','fonte','credito','data','direitos','imagem_url','fonte_direitos'))
        assert m['direitos'] in ('dominio publico','licenca aberta','autorizado')
        image=report[m['fonte']]
        raw=(out/image['file']).read_bytes()
        page.select_one('h2').string=m['titulo']
        page.select_one('.tag').string=m['tema']
        page.select_one('.edition').string=f"EDIÇÃO {data['edicao']} · {m['data']}"
        page.select_one('.visual img')['src']='data:image/jpeg;base64,'+base64.b64encode(raw).decode()
        page.select_one('.visual img')['alt']=m['titulo']
        credit=page.select_one('.photo-credit')
        credit.clear()
        credit.append(m['credito']+' · '+m.get('licenca',m['direitos'])+' · '+m.get('imagem_descricao','')+' ')
        rights=template.new_tag('a',href=m['fonte_direitos'])
        rights.string='Fonte e direitos da imagem'
        credit.append(rights)
        page.select_one('.visual img')['style']='object-fit:contain;max-width:100%;height:auto'
        page.select_one('p:not([class])').string=m['texto']
        a=page.select_one('p.credit a'); a['href']=m['fonte']; a.string='Conferir notícia original'
        box=page.select_one('.lia'); box.clear()
        img=template.new_tag('img',attrs={'class':'lia-face','src':lia,'alt':'Lia'})
        box.append(img); box.append('Lia comenta: '+m['lia'])
    pages[0].select_one('.edition').string=f"EDIÇÃO {data['edicao']} · {data['data']} · PRÉVIA PARA APROVAÇÃO"
    pages[0].select_one('.visual').string='O MUNDO EM DESCOBERTAS'
    pages[0].select_one('.credit').string='Prévia editorial — não publicada.'
    pages[-1].select_one('p').string='Até a próxima edição!'
    template.title.string=f"Curiosidades do Mundo — Edição {data['edicao']}"
else:
    # Teste de regressão: manter as fotos e os textos aprovados juntos.
    pages[0].select_one('.edition').string='HOMOLOGAÇÃO — NÃO PUBLICAR'
    template.title.string='Curiosidades do Mundo — teste de montagem'
for page in pages[1:9]:
    for img in page.select('img'):
        assert img['src'].startswith('data:image/')
        Image.open(io.BytesIO(base64.b64decode(img['src'].split(',',1)[1],validate=True))).verify()
assert len(pages)==10
assert len({p.select_one('.visual img')['src'] for p in pages[1:9]})==8
assert all(p.select_one('.lia img')['src']==lia for p in pages[1:9])
(out/'previa.html').write_text(str(template),encoding='utf-8')
print('HTML validado: 10 paginas, 8 fotos distintas, 8 imagens da Lia. Nenhuma publicacao.')
