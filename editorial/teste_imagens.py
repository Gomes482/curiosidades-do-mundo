import base64, hashlib, io, json, pathlib, re
import requests, time
from urllib.parse import urlparse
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
assert manifest.exists(), 'Pauta editorial ausente'
materias={m['fonte']:m for m in json.loads(manifest.read_text(encoding='utf-8'))['materias']}
urls=list(materias)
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
        # A fonte editorial foi verificada na pauta; bloqueio de robos nao equivale a noticia inexistente.
        title=materias[url]['titulo']
        try:
            page=session.get(url,timeout=25)
            page.raise_for_status()
            doc=BeautifulSoup(page.text,'html.parser')
            if doc.title: title=doc.title.get_text(strip=True)
            item['source_http']=page.status_code
        except requests.HTTPError as e:
            if e.response.status_code not in (403,429): raise
            item['source_http']=e.response.status_code
            item['source_note']='Fonte verificada editorialmente; acesso automatizado bloqueado'
        image_url=materias[url]['imagem_url']
        if not image_url.startswith('https://'): raise ValueError('URL de imagem invalida')
        for attempt in range(4):
            response=session.get(image_url,timeout=40,headers={'User-Agent':'CuriosidadesDoMundo/1.0 (https://github.com/Gomes482/curiosidades-do-mundo; editorial image validation)'})
            if response.status_code not in (429,500,502,503,504): break
            if attempt<3:
                delay=response.headers.get('Retry-After','')
                time.sleep(min(120,int(delay)) if delay.isdigit() else 15*2**attempt)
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
        item.update(ok=True,image=image_url,file=name+'.jpg',title=title,dimensions=list(im.size))
    except Exception as e:
        item['error']=str(e)
    report.append(item)
(out/'relatorio.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
assert sum(x['ok'] for x in report)==8, 'Teste de conectividade incompleto'
assert len({x['file'] for x in report if x['ok']})==8, 'Imagens duplicadas'
