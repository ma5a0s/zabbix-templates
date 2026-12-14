// aiAccessPointTable / aiRadioTable の walk 結果から、監視対象 AP 1 台分の情報を JSON で返す
// 対象 AP の決め方:
//   {$ARUBA.AP.IP} が設定されていればその IP の AP
//   未設定で、テーブルに AP が 1 台しかなければその AP (スタンドアロン IAP)
var AP_TBL = '1.3.6.1.4.1.14823.2.3.3.1.2.1.1.';
var RADIO_TBL = '1.3.6.1.4.1.14823.2.3.3.1.2.2.1.';

var want = '{$ARUBA.AP.IP}';
if (want.indexOf('{$') === 0) {
    want = '';
}
want = want.replace(/^\s+|\s+$/g, '');

function parseValue(raw) {
    var m = raw.match(/^([A-Za-z0-9\-]+):\s?([\s\S]*)$/);
    if (!m) {
        return raw.replace(/^"([\s\S]*)"$/, '$1');
    }
    var type = m[1], v = m[2].replace(/^\s+|\s+$/g, '');
    switch (type) {
        case 'STRING':
            return v.replace(/^"([\s\S]*)"$/, '$1');
        case 'Hex-STRING':
            return v.split(/\s+/).join(':').toLowerCase();
        case 'Timeticks':
            var t = v.match(/\((\d+)\)/);
            return t ? parseInt(t[1], 10) / 100 : null;
        case 'INTEGER':
        case 'Integer32':
        case 'Counter32':
        case 'Counter64':
        case 'Gauge32':
        case 'Unsigned32':
            var n = v.match(/-?\d+(?=\)?$)/) || v.match(/-?\d+/);
            return n ? parseInt(n[0], 10) : null;
        default:
            return v;
    }
}

var rows = { ap: {}, radio: {} };
var lines = value.split('\n');
var last = null;
for (var i = 0; i < lines.length; i++) {
    var line = lines[i];
    var m = line.match(/^\.?(\d+(?:\.\d+)+)\s+=\s+([\s\S]*)$/);
    if (!m) {
        if (last) {
            last.raw += '\n' + line;
        }
        continue;
    }
    last = { oid: m[1], raw: m[2] };
    var tbl = null, rest = null;
    if (last.oid.indexOf(AP_TBL) === 0) {
        tbl = 'ap';
        rest = last.oid.substr(AP_TBL.length);
    }
    else if (last.oid.indexOf(RADIO_TBL) === 0) {
        tbl = 'radio';
        rest = last.oid.substr(RADIO_TBL.length);
    }
    else {
        continue;
    }
    var dot = rest.indexOf('.');
    var colNo = rest.substr(0, dot), idx = rest.substr(dot + 1);
    if (!rows[tbl][idx]) {
        rows[tbl][idx] = { _raw: {} };
    }
    rows[tbl][idx]._raw[colNo] = last;
}

function col(row, c) {
    var e = row._raw[c];
    return e ? parseValue(e.raw) : null;
}

function macFromIndex(idx) {
    return idx.split('.').slice(0, 6).map(function (o) {
        var h = parseInt(o, 10).toString(16);
        return h.length < 2 ? '0' + h : h;
    }).join(':');
}

var apKeys = Object.keys(rows.ap);
var selected = null;
if (want !== '') {
    for (var k = 0; k < apKeys.length; k++) {
        if (col(rows.ap[apKeys[k]], '3') === want) {
            selected = apKeys[k];
            break;
        }
    }
    if (selected === null) {
        throw 'AP with IP ' + want + ' not found in aiAccessPointTable (' + apKeys.length + ' AP(s) listed).';
    }
}
else if (apKeys.length === 1) {
    selected = apKeys[0];
}
else {
    throw 'aiAccessPointTable lists ' + apKeys.length + ' AP(s). Set user macro ARUBA.AP.IP to the IP of the AP to monitor.';
}

var r = rows.ap[selected];
var memFree = col(r, '8'), memTotal = col(r, '10');
var result = {
    ap_count: apKeys.length,
    ap: {
        mac: macFromIndex(selected),
        name: col(r, '2'),
        ip: col(r, '3'),
        serial: col(r, '4'),
        model: col(r, '6'),
        cpu: col(r, '7'),
        memory_free: memFree,
        memory_total: memTotal,
        memory_util: (memTotal ? Math.round((1 - memFree / memTotal) * 10000) / 100 : null),
        uptime: col(r, '9'),
        status: col(r, '11'),
        clients: 0
    },
    radios: []
};

var radioKeys = Object.keys(rows.radio);
for (var j = 0; j < radioKeys.length; j++) {
    var rk = radioKeys[j];
    var parts = rk.split('.');
    if (parts.slice(0, 6).join('.') !== selected) {
        continue;
    }
    var rr = rows.radio[rk];
    var index = String(col(rr, '2') !== null ? col(rr, '2') : parts[6]);
    // aiRadioChannel は DisplayString (例: "6", "36E")
    var channel = col(rr, '4');
    var primary = parseInt(channel, 10);
    var band;
    if (primary > 0) {
        band = primary <= 14 ? '2.4GHz' : '5GHz';
    }
    else {
        // AP-505: radio 0 = 5GHz, radio 1 = 2.4GHz
        band = index === '0' ? '5GHz' : (index === '1' ? '2.4GHz' : 'radio' + index);
    }
    var clients = col(rr, '21');
    result.ap.clients += (clients || 0);
    result.radios.push({
        index: index,
        band: band,
        mac: col(rr, '3'),
        channel: channel === null ? null : String(channel),
        txpower: col(rr, '5'),
        noise: col(rr, '6'),
        util: col(rr, '7'),
        tx_bytes: col(rr, '12'),
        tx_drops: col(rr, '13'),
        rx_bytes: col(rr, '16'),
        rx_bad: col(rr, '18'),
        status: col(rr, '20'),
        clients: clients
    });
}

return JSON.stringify(result);
