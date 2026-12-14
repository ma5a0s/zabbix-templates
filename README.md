# zabbix-templates

[日本語](#日本語) | [English](#english)

## 日本語

Zabbix 用のテンプレート集です。テンプレートごとにディレクトリを分けており、使い方は各ディレクトリの README にあります。

| テンプレート | 対象 | Zabbix | 説明 |
|---|---|---|---|
| [aruba-ap-505j](zabbix-templates/aruba-ap-505j/) | HPE Aruba Networking AP-505 / AP-505J (Instant AOS) | 7.0 以降 | SNMP で AP 1 台を 1 ホストとして監視。ダッシュボード付き |

### 使い方

各ディレクトリの `template_*.yaml` を、Zabbix の **データ収集 > テンプレート > インポート** で取り込みます。

### ライセンス

[MIT](LICENSE)

## English

A collection of Zabbix templates. Each template has its own directory, with a README that explains how to use it.

| Template | Target | Zabbix | Description |
|---|---|---|---|
| [aruba-ap-505j](zabbix-templates/aruba-ap-505j/) | HPE Aruba Networking AP-505 / AP-505J (Instant AOS) | 7.0+ | Monitors one AP per host over SNMP. Includes a dashboard |

### Usage

Import the `template_*.yaml` file from a template's directory in Zabbix via **Data collection > Templates > Import**.

### License

[MIT](LICENSE)
