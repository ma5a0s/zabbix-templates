# Aruba AP-505J by SNMP (Zabbix 7.0+)

[日本語](#aruba-ap-505j-by-snmp-zabbix-70) | [English](#english)

HPE Aruba Networking AP-505 / AP-505J を **AP 1 台 = Zabbix ホスト 1 台** で SNMP 監視するテンプレートです。Instant AOS (IAP) モードの AP が対象です。

- インポートするファイル: `template_aruba_ap505j_snmp.yaml`
- 対応: Zabbix 7.0 以降
- 使用 MIB: AI-AP-MIB (`1.3.6.1.4.1.14823.2.3.3.1`), SNMPv2-MIB, IF-MIB

## 対応する動作モード

| モード | AP 単体の SNMP | このテンプレート |
|---|---|---|
| Instant AOS 8.x (IAP) | ○ AI-AP-MIB | **対象** |
| Campus AP (AOS 8 モビリティコントローラ配下) | × | 対象外（コントローラを WLSX-WLAN-MIB で監視） |
| AOS 10 (Central 管理) | × | 対象外（Central API で監視） |

## 対象 AP の特定方法

AI-AP-MIB の AP テーブルには、クラスタ内の AP が全台並びます。テンプレートは SNMP で取得したテーブルから、監視対象の 1 台分（その AP の情報とラジオ）だけを JavaScript 前処理で抜き出します。

| 構成 | ホストの設定 |
|---|---|
| スタンドアロン IAP（AP が 1 台だけ） | SNMP インターフェースに AP の IP を設定。マクロは不要 |
| クラスタ構成 | SNMP インターフェースに AP の IP（または VC の IP）を設定し、マクロ `{$ARUBA.AP.IP}` に **監視対象 AP の IP** を設定 |

- `{$ARUBA.AP.IP}` は ICMP ping の宛先にも使われます。空の場合はホストインターフェースの IP に ping します。
- 対象 AP が見つからないときは、アイテム「AP data (JSON)」が「サポートされていない」になってエラー内容が表示され、トリガー「AP data is not available」が発報します。
- クラスタのメンバー AP 自身の IP に問い合わせて AI-AP-MIB が返らない場合は、SNMP インターフェースを VC の IP にし、`{$ARUBA.AP.IP}` にメンバー AP の IP を設定してください。この場合、AP 情報・ラジオ・ping は対象 AP のものですが、システム情報（sysName 等）と有線 IF は VC のものになります。

## 監視内容

| 区分 | 項目 | 主なトリガー |
|---|---|---|
| 死活 | ICMP ping / loss / 応答時間、SNMP 可用性 | ICMP 不達、パケットロス、SNMP 無応答、AP データ取得不可 |
| AP | 名前、モデル、シリアル、MAC、状態、CPU、メモリ、稼働時間、接続クライアント数 | AP down、CPU > 90%、メモリ > 90%、再起動、シリアル変更 (機器交換)、接続数 > 100 |
| ラジオ (LLD: 5GHz / 2.4GHz) | 状態、チャネル、送信出力、ノイズフロア、チャネル使用率、クライアント数、送受信 bps、Tx ドロップ、Rx 不良フレーム | ラジオ down、チャネル使用率 > 80% (15分)、チャネル変更 (既定無効) |
| 有線 IF (LLD) | 状態、速度、送受信 bps、エラー | リンクダウン、速度低下 (例: 1G→100M)、エラー率上昇 |
| システム | sysName / sysDescr / sysLocation | |

AP の名前・モデル・シリアル・MAC はホストインベントリにも入ります（インベントリを「自動」にした場合）。

## ダッシュボード

テンプレートに「AP-505J ダッシュボード」が含まれています。**監視データ > ホスト** で対象ホストの「ダッシュボード」を開くと表示されます。

| ページ | 内容 |
|---|---|
| 概要 | 状態、SNMP、稼働時間、接続数、ping、ロスの数値タイル / CPU・メモリのゲージ / チャネル使用率 / 発生中の障害 / 接続数と通信量のグラフ |
| 無線 | ラジオごとの状態・チャネル・接続数 / ノイズフロア、送信出力、送信ドロップ、受信不良フレーム |
| 有線・システム | ポートの状態とリンク速度 / 有線の通信量とエラー / ping、ロス / CPU とメモリの推移 |

- グラフの色は全ページ共通です。5GHz は青、2.4GHz は橙、受信は青緑、送信は紫です。
- タイルやゲージの色が変わる値は固定です（ウィジェットの設定ではマクロを使えません）。トリガーのマクロを変えても連動しないため、必要なら `src/dashboard.py` を編集してください。

## AP 側の設定 (Instant)

WebUI: **System > Admin > SNMP**、または CLI:

```
snmp-server community <community>
```

## Zabbix 側の設定

1. **データ収集 > テンプレート > インポート** で `template_aruba_ap505j_snmp.yaml` を取り込みます。
2. AP ごとにホストを作成し、SNMP インターフェースとコミュニティ (`{$SNMP_COMMUNITY}`) を設定します。
3. テンプレート `Aruba AP-505J by SNMP` をリンクします。
4. クラスタ構成なら、ホストマクロ `{$ARUBA.AP.IP}` に AP の IP を設定します。

## 主なマクロ

| マクロ | 既定値 | 説明 |
|---|---|---|
| `{$ARUBA.AP.IP}` | (空) | 監視対象 AP の IP。クラスタ構成では必須 |
| `{$ARUBA.CPU.UTIL.CRIT}` | 90 | CPU 使用率の閾値 (%) |
| `{$ARUBA.MEMORY.UTIL.MAX}` | 90 | メモリ使用率の閾値 (%) |
| `{$ARUBA.RADIO.UTIL.MAX}` | 80 | チャネル使用率の閾値 (%) |
| `{$ARUBA.CLIENTS.MAX.WARN}` | 100 | 接続クライアント数の閾値 |
| `{$NET.IF.IFNAME.MATCHES}` | `^(eth\|bond)[0-9]+$` | 有線 IF 検出のフィルタ |
| `{$NET.IF.IFCONTROL:"<ifname>"}` | 1 | 0 にすると該当 IF のリンクダウン通知を止める |

## 導入前に確認してほしいこと

列番号は AI-AP-MIB（LibreNMS 収録の 2020-08-14 版）と照合し、実機（AP-505J、AOS 8.13.3.0、1 台構成）の walk 結果でも確認済みです。ほかのバージョンでは差異が出ることがあります。OID を省略した `snmpwalk` は標準 MIB しか取得しないため、必ず OID を指定してください。実機で walk し、下表の列が想定どおりの値を返すか確認してください。

```bash
snmpwalk -v2c -c <community> <ap-ip> 1.3.6.1.4.1.14823.2.3.3.1.2.1.1
```

```bash
snmpwalk -v2c -c <community> <ap-ip> 1.3.6.1.4.1.14823.2.3.3.1.2.2.1
```

| テーブル | 列 |
|---|---|
| aiAccessPointTable `.2.1.1` | .2 名前 / .3 IP / .4 シリアル / .6 モデル名 / .7 CPU% / .8 空きメモリ / .9 稼働時間 / .10 総メモリ / .11 状態 |
| aiRadioTable `.2.2.1` | .2 ラジオ番号 / .3 MAC / .4 チャネル / .5 送信出力 / .6 ノイズ / .7 使用率 / .12 Tx バイト / .13 Tx ドロップ / .16 Rx バイト / .18 Rx 不良 / .20 状態 / .21 クライアント数 |

ずれていた場合は `src/select_ap.js` の列番号を直し、テンプレートを再生成してください。

## テンプレートの編集

テンプレートは `src/` から生成しています。YAML を直接編集せず、次の手順で再生成してください（既存の UUID は引き継がれます）。

- `src/template.in.yaml` — テンプレート本体（`__SELECT_AP_JS__` の位置に JS が埋め込まれる）
- `src/dashboard.py` — ダッシュボードの定義（配置、色、しきい値）
- `src/select_ap.js` — walk 結果から対象 AP を選んで JSON 化する前処理スクリプト

```bash
python3 src/build.py
```

---

## English

A template that monitors an HPE Aruba Networking AP-505 / AP-505J over SNMP, with **one AP per Zabbix host**. It targets APs running Instant AOS (IAP).

- File to import: `template_aruba_ap505j_snmp.yaml`
- Requires: Zabbix 7.0 or later
- MIBs: AI-AP-MIB (`1.3.6.1.4.1.14823.2.3.3.1`), SNMPv2-MIB, IF-MIB

### Supported modes

| Mode | Per-AP SNMP | This template |
|---|---|---|
| Instant AOS 8.x (IAP) | Yes, AI-AP-MIB | **Supported** |
| Campus AP (under an AOS 8 mobility controller) | No | Not supported (monitor the controller with WLSX-WLAN-MIB) |
| AOS 10 (managed by Central) | No | Not supported (use the Central API) |

### How the target AP is selected

The AI-AP-MIB AP table lists every AP in the cluster. A JavaScript preprocessing step picks out the one AP being monitored (its AP entry and its radios) from the walked tables.

| Setup | Host configuration |
|---|---|
| Standalone IAP (a single AP) | Set the AP's IP on the SNMP interface. No macro needed |
| Cluster | Set the AP's IP (or the VC's IP) on the SNMP interface, and set the macro `{$ARUBA.AP.IP}` to **the IP of the AP to monitor** |

- `{$ARUBA.AP.IP}` is also the ICMP ping target. If it is empty, the host interface IP is pinged.
- If the target AP is not found, the item "AP data (JSON)" becomes unsupported with the error message, and the trigger "AP data is not available" fires.
- If a cluster member AP does not return AI-AP-MIB when queried on its own IP, point the SNMP interface at the VC's IP and set `{$ARUBA.AP.IP}` to the member AP's IP. AP data, radios and ping then belong to the target AP, but system information (sysName etc.) and the wired interfaces belong to the VC.

### What is monitored

| Area | Items | Main triggers |
|---|---|---|
| Availability | ICMP ping / loss / response time, SNMP availability | ICMP unreachable, packet loss, no SNMP data, AP data not available |
| AP | Name, model, serial, MAC, status, CPU, memory, uptime, associated clients | AP down, CPU > 90%, memory > 90%, restarted, serial changed (hardware replaced), clients > 100 |
| Radios (LLD: 5 GHz / 2.4 GHz) | Status, channel, tx power, noise floor, channel utilization, clients, tx/rx bps, tx drops, rx bad frames | Radio down, channel utilization > 80% for 15 min, channel changed (disabled by default) |
| Wired interfaces (LLD) | Status, speed, tx/rx bps, errors | Link down, speed degraded (e.g. 1G → 100M), high error rate |
| System | sysName / sysDescr / sysLocation | |

The AP name, model, serial and MAC also go to host inventory (when inventory mode is Automatic).

### Dashboard

The template includes the dashboard "AP-505J ダッシュボード". Open it from **Monitoring > Hosts** via the host's "Dashboards" link. Page names are in Japanese.

| Page | Contents |
|---|---|
| 概要 (Overview) | Tiles for status, SNMP, uptime, clients, ping and loss / CPU and memory gauges / channel utilization / current problems / graphs of clients and traffic |
| 無線 (Radio) | Status, channel and clients per radio / noise floor, tx power, tx drops, rx bad frames |
| 有線・システム (Wired & system) | Port status and link speed / wired traffic and errors / ping and loss / CPU and memory over time |

- Graph colours are the same on every page: 5 GHz blue, 2.4 GHz orange, receive teal, transmit violet.
- The values at which tiles and gauges change colour are fixed (widget settings cannot use macros), so they do not follow the trigger macros. Edit `src/dashboard.py` if you need different values.

### AP configuration (Instant)

WebUI: **System > Admin > SNMP**, or CLI:

```
snmp-server community <community>
```

### Zabbix configuration

1. Import `template_aruba_ap505j_snmp.yaml` from **Data collection > Templates > Import**.
2. Create one host per AP and set the SNMP interface and community (`{$SNMP_COMMUNITY}`).
3. Link the template `Aruba AP-505J by SNMP`.
4. In a cluster, set the host macro `{$ARUBA.AP.IP}` to the AP's IP.

### Main macros

| Macro | Default | Description |
|---|---|---|
| `{$ARUBA.AP.IP}` | (empty) | IP of the AP to monitor. Required in a cluster |
| `{$ARUBA.CPU.UTIL.CRIT}` | 90 | CPU utilization threshold (%) |
| `{$ARUBA.MEMORY.UTIL.MAX}` | 90 | Memory utilization threshold (%) |
| `{$ARUBA.RADIO.UTIL.MAX}` | 80 | Channel utilization threshold (%) |
| `{$ARUBA.CLIENTS.MAX.WARN}` | 100 | Associated clients threshold |
| `{$NET.IF.IFNAME.MATCHES}` | `^(eth\|bond)[0-9]+$` | Filter for wired interface discovery |
| `{$NET.IF.IFCONTROL:"<ifname>"}` | 1 | Set to 0 to suppress link-down alerts for that interface |

### Check before deploying

The column numbers were checked against AI-AP-MIB (the 2020-08-14 revision shipped with LibreNMS) and against a walk from a real AP-505J (AOS 8.13.3.0, single AP). Other versions may differ. `snmpwalk` without an OID returns only the standard MIBs, so always give the OID. Walk your AP and confirm the columns below return the expected values.

```bash
snmpwalk -v2c -c <community> <ap-ip> 1.3.6.1.4.1.14823.2.3.3.1.2.1.1
```

```bash
snmpwalk -v2c -c <community> <ap-ip> 1.3.6.1.4.1.14823.2.3.3.1.2.2.1
```

| Table | Columns |
|---|---|
| aiAccessPointTable `.2.1.1` | .2 name / .3 IP / .4 serial / .6 model / .7 CPU% / .8 free memory / .9 uptime / .10 total memory / .11 status |
| aiRadioTable `.2.2.1` | .2 radio number / .3 MAC / .4 channel / .5 tx power / .6 noise / .7 utilization / .12 tx bytes / .13 tx drops / .16 rx bytes / .18 rx bad / .20 status / .21 clients |

If they differ, fix the column numbers in `src/select_ap.js` and regenerate the template.

### Editing the template

The template is generated from `src/`. Do not edit the YAML directly; regenerate it as below (existing UUIDs are kept).

- `src/template.in.yaml` — the template body (the JS is embedded at `__SELECT_AP_JS__`)
- `src/dashboard.py` — the dashboard definition (layout, colours, thresholds)
- `src/select_ap.js` — preprocessing script that picks the target AP from the walk and outputs JSON

```bash
python3 src/build.py
```
