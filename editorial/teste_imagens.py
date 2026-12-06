import base64, hashlib, io, json, pathlib, re
import requests
from bs4 import BeautifulSoup
from PIL import Image

root=pathlib.Path(__file__).resolve().parents[1]
out=root/'teste-editorial'
out.mkdir(exist_ok=True)
soup=BeautifulSoup((root/'index.html').read_text(encoding='utf-8'),'html.parser')
lia=soup.select_one('img.lia-face')['src']
assert lia.startswith('data:image/')
raw=base64.b64decode(lia.split(',',1)[1],validate=True)
Image.open(io.BytesIO(raw)).verify()
(out/'lia-original.txt').write_text(lia)
session=requests.Session()
session.headers['User-Agent']='CuriosidadesDoMundo/1.0 (editorial image connectivity test)'
report=[]
for a in soup.select('section.page p.credit a'):
    url=a['href']
    item={'source':url,'ok':False}
    try:
        page=session.get(url,timeout=25)
        page.raise_for_status()
        doc=BeautifulSoup(page.text,'html.parser')
        meta=doc.select_one('meta[property="og:image"], meta[name="twitter:image"]')
        if not meta or not meta.get('content'): raise ValueError('Sem imagem editorial')
        image_url=requests.compat.urljoin(page.url,meta['content'])
        response=session.get(image_url,timeout=25)
        response.raise_for_status()
        if len(response.content)>15000000: raise ValueError('Imagem muito grande')
        im=Image.open(io.BytesIO(response.content))
        im.verify()
        im=Image.open(io.BytesIO(response.content))
        if min(im.size)<200: raise ValueError('Imagem pequena')
        name=hashlib.sha256(response.content).hexdigest()
        im.thumbnail((1200,1200))
        im.convert('RGB').save(out/(name+'.jpg'),quality=85)
        item.update(ok=True,image=image_url,file=name+'.jpg',title=doc.title.get_text(strip=True) if doc.title else '',dimensions=list(im.size))
    except Exception as e:
        item['error']=str(e)
    report.append(item)
(out/'relatorio.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
assert len(report)==8 and all(x['ok'] for x in report), 'Teste de conectividade incompleto'
assert len({x['file'] for x in report})==8, 'Imagens duplicadas'
