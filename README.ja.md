# agent-headed-browser：画面付きブラウザー＋住宅回線出口

[简体中文](README.md) | [English](README.en.md) | [日本語](README.ja.md)

**実際のブラウザーウィンドウと住宅 IP で、エージェントにサイトを操作させます。** ヘッドレスブラウザーは認証チャレンジに、データセンター IP はリスク判定に遭遇することがあります。本スキルは画面付きブラウザー、永続プロファイル、住宅回線出口を組み合わせて、こうした中断を減らします。どのサイトでも通過できる保証はありません。住宅出口を提供する [vpngate-auto-sub](https://github.com/erick-hj010/vpngate-auto-sub) と併用し、先に住宅出口を導入してください。

```bash
npx skills add erick-hj010/agent-headed-browser
```

Muse / Claude Code / Codex / Cursor / Gemini CLI などのスキル対応エージェントに導入し、住宅出口付き画面付きブラウザーの設定を依頼します。Playwright の導入、プロキシ接続、プロファイル作成、自動診断を行い、ログイン時の認証情報入力は本人が行います。

## ヘッドレスブラウザーが拒否される理由

ヘッドレス環境には実ウィンドウがなく、自動化の特徴が検出されることがあります。通信元がデータセンター IP の場合もあり、使い捨てセッションではログイン状態が保持されません。認証チャレンジ、追加確認、拒否が発生することがあります。

本スキルは次の要素を組み合わせます。

- **実際のウィンドウ：** Chromium で通常どおり描画します。ディスプレイのない環境では Xvfb を使います。Chromium 組み込みの自動化スイッチ（`--enable-automation`/`AutomationControlled`）を切り、`navigator.webdriver` が true にならないようにします。指紋偽装の stealth プラグインは使いません。これは目立つマーカーを一つ消すだけで、自動化が検出されなくなる保証や、サイトのチェック通過の保証ではありません。
- **永続プロファイル：** ログイン状態を保存し、再起動後も利用します。
- **住宅回線出口：** 家庭用ブロードバンド IP を使用します。言語、タイムゾーン、IP の国を揃えます。

操作間に間隔を置き、出口を固定し、チャレンジが表示されたら停止してください。アカウント保護を優先し、一括自動化には使いません。

## 住宅出口スキルとの併用

```bash
npx skills add erick-hj010/vpngate-auto-sub   # 先装：日韩家宽住宅出口
npx skills add erick-hj010/agent-headed-browser  # 再装：有头浏览器走这个出口
```

住宅出口スキルはボランティア家庭回線ノードをサブスクリプションまたは固定入口にし、mihomo/sing-box でローカル SOCKS ポートとして公開します。既存の住宅プロキシがあれば、そのアドレスを直接指定でき、併用スキルは必須ではありません。

## 手動で試す

```bash
python3 -m venv ~/.agent-headed-browser/venv
~/.agent-headed-browser/venv/bin/pip install playwright
~/.agent-headed-browser/venv/bin/playwright install chromium

# 自检：出口 IP、语言、时区、webdriver 标记一次看清
xvfb-run -a ~/.agent-headed-browser/venv/bin/python3 scripts/launch.py \
  --profile ~/.agent-headed-browser/profiles/demo \
  --proxy socks5://127.0.0.1:1080 --locale ja-JP --timezone Asia/Tokyo \
  --url https://example.com --check-ip --screenshot check.png
```

`hosting=false`、`proxy=false`、国が正しく、言語とタイムゾーンが一致すればログイン用に使えます。出力例（情報を一部省略）：

```
== 浏览器自检 ==
{ "language": "ja-JP", "timezone": "Asia/Tokyo", "webdriver": false, ... }
== 出口 IP ==
{ "country": "Japan", "hosting": false, "proxy": false, ... }
```

完全な導入手順、人間らしい操作のルール、トラブルシューティングは、エージェント向けの [SKILL.md](SKILL.md) を参照してください。

機械可読な出力が必要なら `--json` を付けます。stdout には JSON オブジェクト
1 つだけ（`ok`/`exit_code`/`browser`/`ip`/`ip_ok`/`screenshot`/`errors`、
プロキシの認証情報は伏せ字）が出力され、人向けの案内は stderr に回ります。
終了コードは変わりません。`--locale`（BCP 47 形式）と `--timezone`
（IANA 名）は起動前に検証され、間違いは終了コード 2 で止まります。

## 類似方式との違い

| 方式 | 内容 | 違い |
|---|---|---|
| stealth プラグイン | JS 層で webdriver / Canvas などを修正 | 描画との不整合が生じることがあり、データセンター IP やログイン状態の問題は解決しません |
| 商用フィンガープリントブラウザー | 複数環境を分離し、多数アカウントを管理 | 席数課金で、多数アカウント運用向け。個人エージェントには過剰です |
| 本スキル | 実際のウィンドウ＋永続プロファイル＋ローカル住宅プロキシ＋人間らしい操作 | オープンソースでソフトウェア料金なし。本人の少数アカウントを低頻度で扱い、一括操作はしません |

## 範囲とセキュリティ

本人のアカウントだけを操作してください。一括登録、複数アカウントの切替、数値の水増しは禁止です。決済、メインメール、資産など重要アカウントにはボランティア住宅ノードを使わず、自分のネットワークを使ってください。可能な限り本人がパスワードを入力してください。明示的に代入力を許可した場合、パスワードはその会話の文脈に含まれますが、ディスクに保存せず、再掲もしません。プロファイルには認証 Cookie があり、認証情報と同等です。スクリプトは権限を 700 に制限します。公開リポジトリに入れたり、他人に渡したりしないでください。このリポジトリにノード情報、アカウント、テレメトリーは含まれません。

skills CLI を使わず、`git clone` で取得して `SKILL.md` に従うこともできます。

## More Agent Skills

- [vpngate-auto-sub](https://github.com/erick-hj010/vpngate-auto-sub) — 本スキル向けの日本／韓国住宅回線出口
- [agent-temp-mail](https://github.com/erick-hj010/agent-temp-mail) — テスト受信箱の作成とコード抽出
- [muse-self-guide](https://github.com/erick-hj010/muse-self-guide) — Muse ガイド。オプションのスキル集に本スキルを含みます

MIT ライセンス。
