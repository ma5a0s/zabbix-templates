#!/usr/bin/env python3
"""template.in.yaml に select_ap.js とダッシュボード (dashboard.py) を組み込み、UUID を採番して
template_aruba_ap505j_snmp.yaml を生成する。

既存の出力ファイルがあれば、同じ位置の UUID を引き継ぐ (再インポート時に別物扱いされないように)。
"""
import os
import re
import uuid

import dashboard

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'template_aruba_ap505j_snmp.yaml')

src = open(os.path.join(HERE, 'template.in.yaml'), encoding='utf-8').read()
js = open(os.path.join(HERE, 'select_ap.js'), encoding='utf-8').read().rstrip('\n')

indent = ' ' * 18
js_block = '\n'.join((indent + line) if line.strip() else '' for line in js.split('\n'))
src = src.replace('__SELECT_AP_JS__', js_block)

old = []
if os.path.exists(OUT):
    old = re.findall(r'uuid: ([0-9a-f]{32})', open(OUT, encoding='utf-8').read())
it = iter(old)
src = re.sub(r'uuid: NEW', lambda m: 'uuid: ' + next(it, uuid.uuid4().hex), src)

# ダッシュボードは末尾に付ける (UUID の引き継ぎが位置ベースのため順序を変えない)
src = src.rstrip('\n') + '\n' + dashboard.render()

open(OUT, 'w', encoding='utf-8').write(src)
print('wrote', os.path.normpath(OUT))
