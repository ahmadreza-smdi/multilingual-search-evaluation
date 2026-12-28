"""Build the standalone offline tool using the supplied text, fonts and fictional data."""
import base64
import html
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent


def build():
    ui=ROOT/'ui'
    words={}
    for source in ('words.tsv','state.tsv'):
        for line in (ui/source).read_text(encoding='utf-8').splitlines():
            key,en,fa,ar=line.split('\t')
            assert key not in words
            for s in (fa,ar):
                assert sorted(re.findall(r'{\w+}',s))==sorted(re.findall(r'{\w+}',en)),key
                assert re.search('[\u0600-\u06ff]',s),key
            words[key]={'en':en,'fa':fa,'ar':ar}
    payload=json.loads((ui/'demo.json').read_text(encoding='utf-8'))
    payload.update(study=(ROOT/'results/screen.csv').read_text(encoding='utf-8'),words=words)
    page=(ui/'template.in').read_text(encoding='utf-8')
    def encode(name):return base64.b64encode((ui/name).read_bytes()).decode('ascii')
    data=dict(sora=encode('sora-latin-wght.woff2'),vazir=encode('vazirmatn-arabic-wght.woff2'),
              css=(ui/'style.css').read_text(encoding='utf-8'),
              script=(ROOT/'interface.js').read_text(encoding='utf-8'),
              engine=(ROOT/'engine.js').read_text(encoding='utf-8'),
              content=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'),
              license=html.escape((ROOT/'OFL.txt').read_text(encoding='utf-8')))
    for k,v in data.items():
        assert page.count('@@'+k+'@@')==1
        page=page.replace('@@'+k+'@@',v)
    assert not re.search('@@[a-z]+@@',page)
    return page.encode('utf-8')


if __name__=='__main__':
    print('Building Samadi-Search-Judgments.html')
    (ROOT/'Samadi-Search-Judgments.html').write_bytes(build())
