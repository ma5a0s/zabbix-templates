# Aruba AP-505J by SNMP (Zabbix 7.0+)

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
- `src/select_ap.js` — walk 結果から対象 AP を選んで JSON 化する前処理スクリプト

```bash
python3 src/build.py
```
