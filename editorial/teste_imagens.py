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
manifest=root/'editorial'/'pauta.json'
urls=[m['fonte'] for m in json.loads(manifest.read_text(encoding='utf-8'))['materias']] if manifest.exists() else [a['href'] for a in soup.select('section.page p.credit a')]
import xml.etree.ElementTree as ET
for feed in ([] if manifest.exists() else ['https://www.nasa.gov/feed/','https://www.sciencedaily.com/rss/top/science.xml','https://www.noaa.gov/rss.xml']):
    try:
        resp=session.get(feed,timeout=20)
        resp.raise_for_status()
        for item in ET.fromstring(resp.content).findall('.//item')[:15]:
            candidate=item.findtext('link','').strip()
            if candidate.startswith('https://') and candidate not in urls: urls.append(candidate)
    except Exception as e: print('Feed indisponivel:',feed,str(e))
for url in urls:
    if sum(x['ok'] for x in report)>=8: break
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
        if any(x.get('file')==name+'.jpg' for x in report): raise ValueError('Imagem duplicada')
        item.update(ok=True,image=image_url,file=name+'.jpg',title=doc.title.get_text(strip=True) if doc.title else '',dimensions=list(im.size))
    except Exception as e:
        item['error']=str(e)
    report.append(item)
(out/'relatorio.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
assert sum(x['ok'] for x in report)==8, 'Teste de conectividade incompleto'
assert len({x['file'] for x in report if x['ok']})==8, 'Imagens duplicadas'
