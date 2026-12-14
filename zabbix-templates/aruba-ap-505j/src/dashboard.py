"""テンプレートダッシュボード (Zabbix 7.0, 72 カラム) の YAML を生成する。build.py から呼ばれる。

色の役割:
  帯域   5GHz = 青, 2.4GHz = 橙  (全グラフで固定)
  方向   受信 = 青緑, 送信 = 紫
  状態   緑 = 正常, 琥珀 = 注意, 赤 = 異常  (系列の色には使わない)
"""
HOST = 'Aruba AP-505J by SNMP'
UUID = 'b915442826364a7f9d0d9a4dc98169b7'

BAND_5, BAND_24 = '338CED', 'E76624'
RX, TX = '00A888', '9887EF'
GOOD, WARN, CRIT = '0B7F1D', 'A86200', 'C22F30'
TILE, INK = '1E2B3C', 'FFFFFF'
BANDS = (('5GHz', BAND_5), ('2.4GHz', BAND_24))

_ref = 0


def I(name, value):
    return ('INTEGER', name, value)


def S(name, value):
    return ('STRING', name, value)


def item(name, key):
    return ('ITEM', name, key)


def reference():
    global _ref
    _ref += 1
    return S('reference', 'AAA' + chr(65 + _ref // 26) + chr(65 + _ref % 26))


def thresholds(pairs):
    out = []
    for n, (value, color) in enumerate(pairs):
        out += [S(f'thresholds.{n}.color', color), S(f'thresholds.{n}.threshold', value)]
    return out


def widget(kind, name, x, y, w, h, fields, hide_header=False):
    return dict(kind=kind, name=name, x=x, y=y, w=w, h=h, fields=fields, hide=hide_header)


def tile(label, key, x, w, steps=(), decimals=0, size=40):
    """見出しの数値タイル。しきい値を超えると背景色が変わる。"""
    return widget('item', label, x, 0, w, 3, [
        item('itemid.0', key), I('show.0', 1), I('show.1', 2),
        S('description', label), I('desc_v_pos', 0), I('desc_size', 14), S('desc_color', INK),
        I('decimal_places', decimals), I('decimal_size', size), I('value_size', size),
        S('value_color', INK), I('units_size', 24), S('units_color', INK), S('bg_color', TILE),
    ] + thresholds(steps), hide_header=True)


def gauge(label, key, x, y, w, h):
    return widget('gauge', label, x, y, w, h, [
        item('itemid.0', key), S('description', label), I('desc_v_pos', 0), I('desc_size', 12),
        I('decimal_places', 0), I('value_size', 28), I('value_bold', 1), I('value_arc_size', 22),
        I('th_show_arc', 1),
    ] + thresholds([('0', GOOD), ('70', WARN), ('90', CRIT)]), hide_header=True)


def cells(label, pattern, x, y, w, h, steps=(), decimals=0):
    """LLD で見つかったラジオ / ポートを 1 セルずつ表示する。"""
    regex = pattern.replace('*', '(.*)')
    return widget('honeycomb', label, x, y, w, h, [
        S('items.0', pattern), S('primary_label', '{{ITEM.NAME}.regsub("%s","\\1")}' % regex),
        S('primary_label_color', INK), S('secondary_label_color', INK),
        I('secondary_label_decimal_places', decimals), S('bg_color', TILE), reference(),
    ] + thresholds(steps))


def graph(label, series, x, y, w=36, h=5, percent=False, zero=True, step=False, fill=2):
    """series: (アイテム名のパターン, 色) または (('key', アイテムキー), 色)"""
    f = []
    for n, (source, color) in enumerate(series):
        if isinstance(source, tuple):
            f += [I(f'ds.{n}.dataset_type', 0), item(f'ds.{n}.itemids.0', source[1]), S(f'ds.{n}.color.0', color)]
        else:
            f += [S(f'ds.{n}.items.0', source), S(f'ds.{n}.color', color)]
        f += [I(f'ds.{n}.width', 2), I(f'ds.{n}.transparency', 1), I(f'ds.{n}.fill', fill)]
        if step:
            f.append(I(f'ds.{n}.type', 2))
    if zero:
        f.append(S('lefty_min', '0'))
    if percent:
        f.append(S('lefty_max', '100'))
    f += [I('righty', 0), I('legend_statistic', 1), I('legend_lines', len(series)), reference()]
    return widget('svggraph', label, x, y, w, h, f)


def by_band(metric):
    return [(f'Radio {band}: {metric}', color) for band, color in BANDS]


STATE = [('1', GOOD), ('2', CRIT)]


def pages():
    ip = '[{$ARUBA.AP.IP}]'
    return [
        ('概要', [
            tile('AP の状態', 'aruba.ap.status', 0, 12, STATE),
            tile('SNMP', 'zabbix[host,snmp,available]', 12, 12, [('0', CRIT), ('1', GOOD), ('2', WARN)], size=30),
            tile('稼働時間', 'aruba.ap.uptime', 24, 12, size=26),
            tile('接続クライアント', 'aruba.ap.clients', 36, 12, [('100', WARN)]),
            tile('ping 応答時間', 'icmppingsec' + ip, 48, 12, [('0.15', WARN)], decimals=1),
            tile('パケットロス', 'icmppingloss' + ip, 60, 12, [('20', WARN), ('100', CRIT)]),
            gauge('CPU 使用率', 'aruba.ap.cpu.util', 0, 3, 14, 5),
            gauge('メモリ使用率', 'aruba.ap.memory.util', 14, 3, 14, 5),
            cells('チャネル使用率 (現在)', 'Radio *: Channel utilization', 28, 3, 20, 5,
                  [('0', GOOD), ('50', WARN), ('80', CRIT)]),
            widget('problems', '発生中の障害', 48, 3, 24, 5, [I('show', 3), I('show_lines', 10), reference()]),
            graph('接続クライアント数', by_band('Clients'), 0, 8, step=True),
            graph('チャネル使用率', by_band('Channel utilization'), 36, 8, percent=True),
            graph('無線 受信 (端末 → AP)', by_band('Bits received'), 0, 13),
            graph('無線 送信 (AP → 端末)', by_band('Bits sent'), 36, 13),
        ]),
        ('無線', [
            cells('ラジオの状態', 'Radio *: Status', 0, 0, 24, 4, STATE),
            cells('チャネル', 'Radio *: Channel', 24, 0, 24, 4),
            cells('接続クライアント', 'Radio *: Clients', 48, 0, 24, 4),
            graph('ノイズフロア (-dBm、値が大きいほど静か)', by_band('Noise floor'), 0, 4, zero=False, fill=0),
            graph('送信出力', by_band('Transmit power'), 36, 4, step=True, fill=0),
            graph('送信ドロップ', by_band('Transmit drops'), 0, 9),
            graph('受信不良フレーム', by_band('Receive bad frames'), 36, 9),
        ]),
        ('有線・システム', [
            cells('有線ポートの状態', 'Interface *: Operational status', 0, 0, 36, 4, STATE),
            cells('リンク速度', 'Interface *: Speed', 36, 0, 36, 4),
            graph('有線トラフィック', [('Interface *: Bits received', RX), ('Interface *: Bits sent', TX)], 0, 4),
            graph('有線エラー', [('Interface *: Inbound packets with errors', RX),
                            ('Interface *: Outbound packets with errors', TX)], 36, 4),
            graph('ping 応答時間', [(('key', 'icmppingsec' + ip), BAND_5)], 0, 9),
            graph('パケットロス', [(('key', 'icmppingloss' + ip), BAND_5)], 36, 9, percent=True),
            graph('CPU とメモリの使用率', [(('key', 'aruba.ap.cpu.util'), RX),
                                  (('key', 'aruba.ap.memory.util'), TX)], 0, 14, w=72, percent=True),
        ]),
    ]


def q(value):
    return "'" + str(value).replace("'", "''") + "'"


def render():
    out = ['      dashboards:', f'        - uuid: {UUID}', "          name: 'AP-505J ダッシュボード'",
           "          auto_start: 'NO'", '          pages:']
    for page, widgets in pages():
        out += [f'            - name: {q(page)}', '              widgets:']
        for w in widgets:
            p = ' ' * 18
            out += [f"                - type: {w['kind']}", f"{p}name: {q(w['name'])}",
                    f"{p}x: {q(w['x'])}", f"{p}'y': {q(w['y'])}",
                    f"{p}width: {q(w['w'])}", f"{p}height: {q(w['h'])}"]
            if w['hide']:
                out.append(f"{p}hide_header: 'YES'")
            out.append(f'{p}fields:')
            for kind, name, value in w['fields']:
                out += [f'{p}  - type: {kind}', f'{p}    name: {name}']
                if kind == 'ITEM':
                    out += [f'{p}    value:', f'{p}      host: {q(HOST)}', f'{p}      key: {q(value)}']
                else:
                    out.append(f'{p}    value: {q(value)}')
    return '\n'.join(out) + '\n'
