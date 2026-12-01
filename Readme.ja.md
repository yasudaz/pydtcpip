<!-- omit in toc -->
# pydtcpip - DLNA/UPnP に対応した DTCP-IP の非公式 Python 実装

[English](Readme.md) | [日本語](Readme.ja.md)

[![PyPI](https://img.shields.io/pypi/v/pydtcpip?color=blue)](https://pypi.org/project/pydtcpip/)
[![Python](https://img.shields.io/pypi/pyversions/pydtcpip)](https://pypi.org/project/pydtcpip/)
[![ci](https://github.com/tsukumijima/pydtcpip/actions/workflows/ci.yml/badge.svg)](https://github.com/tsukumijima/pydtcpip/actions/workflows/ci.yml)

**pydtcpip は、日本の家庭用テレビや BD / HDD レコーダーに保存された放送録画番組を、DLNA / UPnP / DTCP-IP を使用して PC に転送できるオープンソースのクロスプラットフォーム Python ライブラリです。**

機器の検出や録画一覧の取得から、相互認証、復号、Move（ムーブ）転送、送り出しダビング転送の待ち受け受信、ストリーミング受信までの一連の処理に対応しています。  
転送品質はデフォルトで可逆（ロスレス）に設定されており、DR（ダイレクトレコーディング）モードの録画であれば放送波の MPEG-2 形式を維持したまま、レコーダーに保存されている品質のまま再エンコードなしで受信できます。  
ライブラリ本体はアプリケーションへの組み込みを想定した非同期（asyncio）ライブラリとして設計されており、動作確認や研究用のリファレンス CLI 実装（`pydtcpip`）も同梱されています。

一般に公開されている DTCP-IP の一部仕様書（Informational Version）では、実装に必要な暗号化パラメータや一部の機能の詳細が省略されており、**仕様策定から 20 年以上にわたり、DLNA / UPnP による検出、相互認証、復号、Move までを統合したオープンソース実装は存在しませんでした。**

pydtcpip は、業界全体の衰退に伴い老朽化していく録画機器から放送録画を救出し、将来にわたってアーカイブし続けるための基盤ライブラリであると同時に、日本の録画機器や DTCP-IP 対応リモート視聴アプリにおける DLNA / DTCP-IP 実装の技術的実態を解明する研究資料でもあります。

> [!NOTE]  
> **本プロジェクトは、機器メーカー公式のソフトウェアとは無関係の、独立した非公式実装です。**  
> ライセンス管理団体（DTLA）やその他の標準化団体、機器メーカーとの提携、推薦、認証関係は一切ありません。  
> ソースコードのライセンスは、DTCP-IP やその他の技術に関連する第三者の特許または商標のライセンスを許諾するものではなく、非侵害の保証を提供するものでもありません。

- [主な機能](#主な機能)
- [対応機器](#対応機器)
  - [機種別の注意点](#機種別の注意点)
  - [ファミリープロファイル](#ファミリープロファイル)
- [インストール](#インストール)
- [リファレンス CLI 実装の使い方](#リファレンス-cli-実装の使い方)
  - [1. 認証情報の準備](#1-認証情報の準備)
  - [2. レコーダーと番組情報の確認](#2-レコーダーと番組情報の確認)
  - [3. PC からの Move 転送による録画番組の保存](#3-pc-からの-move-転送による録画番組の保存)
  - [4. インタラクティブなレコーダーのブラウズと Move 転送](#4-インタラクティブなレコーダーのブラウズと-move-転送)
  - [5. ストリーミング再生](#5-ストリーミング再生)
  - [6. ダビング先としての録画番組の受信](#6-ダビング先としての録画番組の受信)
  - [7. 対話なしでの実行](#7-対話なしでの実行)
  - [8. ファイアウォールとネットワーク設定](#8-ファイアウォールとネットワーク設定)
- [pydtcpip を Python ライブラリとして使う](#pydtcpip-を-python-ライブラリとして使う)
- [受信データ形式とメタデータ](#受信データ形式とメタデータ)
- [機器固有の挙動と互換性への貢献](#機器固有の挙動と互換性への貢献)
- [研究資料](#研究資料)
  - [なぜ今、機器から録画を救出する必要があるのか](#なぜ今機器から録画を救出する必要があるのか)
  - [DTCP-IP とは何か？](#dtcp-ip-とは何か)
    - [UPnP / DLNA と DTCP-IP の関係、そして mTLS と共有する構造](#upnp--dlna-と-dtcp-ip-の関係そして-mtls-と共有する構造)
    - [B-CAS / ARIB STD-B25 スクランブル解除との構造的な対応関係](#b-cas--arib-std-b25-スクランブル解除との構造的な対応関係)
  - [実装仕様と設計方針](#実装仕様と設計方針)
  - [研究により明らかになった保護モデルの構造的課題](#研究により明らかになった保護モデルの構造的課題)
    - [相互認証が証明するものと復号後の境界](#相互認証が証明するものと復号後の境界)
    - [汎用 OS 向けクライアントとオンライン鍵配信の形態](#汎用-os-向けクライアントとオンライン鍵配信の形態)
    - [失効リスト（SRM）は実効的に運用できるのか？](#失効リストsrmは実効的に運用できるのか)
    - [LLM エージェントの普及と「秘匿による保護」の限界](#llm-エージェントの普及と秘匿による保護の限界)
  - [まとめ](#まとめ)
- [ライセンス](#ライセンス)

## 主な機能

- **非同期 Python ライブラリ（`DLNAClient`、`DTCPClient`、`DubbingReceiver`）**: Pydantic モデルと型安全なイベントを通じて、任意の Python アプリケーションに DTCP-IP 受信機能を統合可能
- **家庭内機器の検出とメタデータ取得**: SSDP による録画機器（DLNA メディアサーバー）の検出、およびディレクトリのブラウズによる番組情報やコピー制御情報の取得（リファレンス CLI 実装: `discover` / `info`）
- **クライアント主導の Move 転送（ダビング10 に基づくコピー・ムーブ）**: 相互認証、復号、転送先データの永続化完了後のファイナライズ（`FINALIZE`）、および完了通知（`COMPLETE`）を実装。切断時でもデータを再受信することなくファイナライズのみを再開できるレジューム機能に対応（`move` / `resume`）
- **検出・番組情報確認・Move 転送を統合したインタラクティブ UI**: `discover`、`info`、`move`、`resume` の機能を1画面に統合し、レコーダー、フォルダ、番組情報、画質、サイズ、コピー可能回数を並べて表示しながら、選択した複数の録画番組を順次 Move 転送（`tui`）
- **コピー可能回数を消費しないストリーミング受信**: 非同期コールバックによるバックプレッシャー制御を伴うデータ受信、および標準出力を通じた FFplay 等へのパイプ渡し（`stream`）
- **DTCP-IP 対応 NAS としてのダビング待ち受け受信**: ストリーミング機能を持たず、機器本体のメニューから開始する「送り出しダビング」のみに対応したテレビやレコーダーからの録画データおよび番組情報の受信（`receive`）
- **診断データのエクスポート**: トラブルシューティングやプルリクエスト作成のために、非対応機種のプロトコルレスポンスから識別情報や番組名をマスキングした上でエクスポート（`dump --mask-private`）
- **Wake-on-LAN による機器起動**: サーバーリスト（`server.json`）等を用いてホームネットワーク上のレコーダーやサーバーにマジックパケットを送信しリモート起動（`wakeup`）

転送時は、`DLNA.ORG_CI` やファミリー固有のメタデータを用いて変換版やモバイル版を識別し、保存時の画質のメイン録画が選択されます。AVC 録画や nasne の 3倍モード録画は、その録画フォーマットのまま転送されます。オリジナル品質の転送に DR モードである必要はありません。ダビング専用の Move リソースは Move 転送で優先され、`--resource` による明示的な指定を含め、ストリーミングの選択対象からは除外されます。

`info` コマンドは、機器が広報した順序でリソースに番号を割り振り、デフォルトのストリーミングおよび Move 対象を識別し、メイン録画と変換版・モバイル版を区別して表示します。機器から提供されている場合は、`1280x720 (AVC / 3 Mbps)` のように報告された解像度、コーデック、ビットレートと併せて録画モード名を表示します。機器から十分な情報が提供されていない場合、CLI は選択されたリソースの画質が不明である旨を警告します。

リソースを明示的に選択するには、同じ録画に対して `info` で表示された番号を `stream` または `move` に `--resource N` として渡します。あるいは、URL を `stream URL` または `move recording.m2ts --url URL` のように渡すこともできます。リソース番号と直接 URL は排他であり、`--resource` と URL を同時に指定することはできません。

## 対応機器

**下表では、機器検出やメタデータ取得の成否と、実際のメディア転送の成否を区別して記載しています。**  
「検証済み」はメンテナによる実機テスト、「報告あり」は機種名からリンクされているコミュニティによるテスト結果を示します。「未検証」は非互換を意味するものではなく、その操作の成功テストがまだ記録されていないことを示します。

機種は機器ファミリーごとにグループ化されており、各グループ内では古いモデルから順に並んでいます。ソニー製およびバッファロー製の nasne は1つのシリーズとしてまとめています。

| 機種 / レポート | 機器検出 | 録画一覧 | ストリーミング（非Move） | Move | 送り出しダビング受信 |
| --- | --- | --- | --- | --- | --- |
| [ソニー nasne CECH-ZNR1J](https://github.com/tsukumijima/pydtcpip/issues/21) | 報告あり | 報告あり | 報告あり | [報告あり](https://github.com/tsukumijima/pydtcpip/pull/25) | 非対応 |
| [ソニー nasne（型番未指定）](https://github.com/tsukumijima/pydtcpip/issues/16) | 報告あり（API） | 報告あり（API） | 報告あり（DR・3倍、API） | [報告あり](https://github.com/tsukumijima/pydtcpip/issues/16#issuecomment-6994279457) | 未検証 |
| [バッファロー nasne NS-N100](https://github.com/tsukumijima/pydtcpip/issues/4) | 報告あり（[注記参照](#機種別の注意点)） | 報告あり | 未検証 | 未検証 | 非対応 |
| [東芝 REGZA 42ZG1](https://github.com/tsukumijima/pydtcpip/issues/22) | 検出されず | 未検証 | 未検証 | 未検証 | 報告あり |
| 東芝 REGZA 43Z570L | 検証済み | 検証済み | 検証済み | 開始拒絶 | 検証済み |
| [東芝 REGZA 43M550M](https://github.com/tsukumijima/pydtcpip/issues/8) | 報告あり | 報告あり | 未検証 | 未検証 | 未検証 |
| [東芝 RD-BR600](https://github.com/tsukumijima/pydtcpip/issues/31) | 未検証（直接URL使用） | 報告あり | 報告あり（全編、API） | 未検証 | 未検証 |
| 東芝 DBR-Z620 | 検証済み | 検証済み | 検証済み | 検証済み | 検証済み |
| [東芝 REGZA DBR-4KZ200](https://github.com/tsukumijima/pydtcpip/issues/19) | 報告あり | 報告あり（タイムシフト含む） | 未検証 | 未検証 | 未検証 |
| [パナソニック VIERA TH-65LX950](https://github.com/tsukumijima/pydtcpip/issues/14#issuecomment-7005316755) | 報告あり | 報告あり | 報告あり | 開始拒絶 | 報告あり |
| [パナソニック DMR-BXT3000](https://github.com/tsukumijima/pydtcpip/issues/7) | 報告あり | 報告あり | 未検証 | 未検証 | 未検証 |
| [パナソニック DMR-BRX/BCX2060](https://github.com/tsukumijima/pydtcpip/issues/6) | 報告あり | 報告あり | [全編保存成功](https://github.com/tsukumijima/pydtcpip/issues/11) | 未検証 | 未検証 |
| [パナソニック DMR-BRW1060 / BCW1060](https://github.com/tsukumijima/pydtcpip/issues/20) | 報告あり | 保護フォルダ拒絶（[注記参照](#機種別の注意点)） | 未検証 | 未検証 | 未検証 |
| [パナソニック DMR-2W101](https://github.com/tsukumijima/pydtcpip/issues/11) | 外部スクリプトのみ | 報告あり（API） | 全編保存成功 | 未検証 | 未検証 |
| [パナソニック DIGA DMR-4SE102](https://github.com/tsukumijima/pydtcpip/issues/26) | 報告あり | 報告あり | 未検証（4KはDTCP2を広報） | 未検証 | 未検証 |
| [パナソニック DIGA DMR-4TS204](https://github.com/tsukumijima/pydtcpip/issues/27) | 報告あり | 報告あり | 報告あり | 報告あり（最後のMove含む） | 未検証 |
| [パナソニック DIGA DMR-4TS204S](https://github.com/tsukumijima/pydtcpip/issues/15) | 報告あり | 報告あり | 報告あり | 報告あり | 未検証 |
| [ソニー BDZ-ZW1500](https://github.com/tsukumijima/pydtcpip/issues/2) | 報告あり | 報告あり | 報告あり（10秒） | 未検証 | 未検証 |
| [ソニー BDZ-FBT2200](https://github.com/tsukumijima/pydtcpip/issues/12) | 未検証 | 報告あり（API） | 報告あり | 未検証 | 未検証 |
| [ソニー PC TV Plus](https://github.com/tsukumijima/pydtcpip/issues/13) | 未検証 | 報告あり（新規接続時） | 報告あり（全編、API） | 未検証 | 未検証 |
| [シャープ AQUOS BD-W2700](https://github.com/tsukumijima/pydtcpip/issues/1) | 報告あり | 報告あり | 未検証 | 未検証 | 未検証 |
| [Synology DS1520+ / sMedio DTCP Move](https://github.com/tsukumijima/pydtcpip/issues/28) | 報告あり | 報告あり | [報告あり](https://github.com/tsukumijima/pydtcpip/pull/29)（メタデータ利用時は番組を選択） | 未検証 | 未検証 |

Windows で機器検出に失敗する場合は、`--interface` で PC の LAN アドレスを指定してください。

### 機種別の注意点

- **ソニーおよびバッファロー nasne**
  - 転送は PC 側から開始してください。  
    [nasne の「お引越しダビング」機能](https://www.buffalo.jp/s3/guide/ns-n100/04/ja/recorder/dubbing.html)は、転送先の nasne から転送を開始する仕様になっています。
  - ソニー製 nasne からの GET Move では、機器リストからレコーダーを選択するか、`--server` で機器記述 URL を指定してください。  
    Python アプリケーションから `DTCPClient.move()` を直接呼び出す場合は、このソースに対して `reconnect_without_authentication=True` を渡してください。
- **バッファロー nasne NS-N100**
  - nasne が機器検出リクエストに応答しなくなった場合は、`pydtcpip discover --timeout 35` を実行して、nasne からの定期アナウンスが届くまで待機してください。  
    TUI はバックグラウンドでこれらのアナウンスをリッスンし、最初の検索結果が揃い次第すぐに一覧表示します。
  - 正しい `--interface` を指定しても nasne が検出されない場合でも、機器記述 URL に直接アクセスすれば到達できる場合があります。  
    その URL を `info --server` に渡してください。  
    TUI では `+` キーを押して URL を入力します。  
    [Windows](https://github.com/tsukumijima/pydtcpip/issues/4#issuecomment-6960981018) および [macOS](https://github.com/tsukumijima/pydtcpip/issues/17) のレポートを参照してください。
  - nasne の「お引越しダビング」で受信したコピー制限付き録画番組は、最後の1回の Move のみが可能です。  
    残存コピー可能回数はその最後の Move を除外してカウントされるため、pydtcpip はこれらの録画に対して「残りコピー回数: 0」と表示します。  
    最後の Move が成功すると、転送元の nasne から録画番組が削除されます。
- **REGZA テレビ**
  - 43Z570L では、PC 側で `receive` を実行し、テレビ側からダビングを開始してください。  
    テスト時、テレビ側は PC 主導で開始された Move を拒絶しました。
  - 他の REGZA テレビモデルも、テレビ側から開始するダビングのみに対応している可能性があります。
- **パナソニック DMR-BRW1060 / BCW1060**
  - フォルダ構造、写真、音楽、チューナーチャンネルの一覧表示は可能です。ただし、「お部屋ジャンプリンク」を有効にし、レコーダー側で PC を許可している場合でも、`AV_ALL` などの保護された録画フォルダは UPnP エラー 720 を返しました。
  - `dump` はこの拒絶を記録し、他のフォルダの処理を続行します。pydtcpip における DTCP-IP 認証は、録画番組を選択した後の転送処理中に行われます。
- **パナソニック DIGA DMR-4TS204S**
  - `info` で録画番組に対して変換版のリソースのみが一覧表示される場合は、その一覧からリソース番号を選択してください。  
    同じ録画に対して、`stream` または `move` に `--resource N` として渡します。
- **ソニー PC TV Plus**
  - `DLNAClient()` は各 SOAP リクエストごとに新規の TCP 接続を確立します。  
    呼び出し側から提供された `aiohttp.ClientSession` は、独自のリネクタ設定を維持します。  
    PC TV Plus に対してはそのセッションで `aiohttp.TCPConnector(force_close=True)` を設定してください。

### ファミリープロファイル

実装されている仕様範囲や設計方針の詳細は、後述の [実装仕様と設計方針](#実装仕様と設計方針) にまとめられています。

**ファミリープロファイルは以下のメタデータ対応を提供します。転送結果については上表に別途記録されています。**  
CLI で未検証と表示されるプロファイルは、実機でのファミリー固有のパース処理やオプショナルなクエリの検証がまだ必要です。あるモデルでの基本的な転送の成功は、そのプロファイルのすべての機能が検証されたことを意味するものではありません。

すべてのプロファイルで、標準の録画メタデータ、メディアリソース属性、および機器が提供する拡張フィールドが保持されます。下表には追加の解釈やクエリを記載しています。フィールドやサービスは、機器から提供されている場合のみ利用可能です。

| ファミリー | プロファイル | メタデータの対応状況 |
| --- | --- | --- |
| ソニー / バッファロー nasne | `nasne` | コピー可能回数、拡張録画詳細、サムネイル、推定チャプター位置、DR / 3倍 / モバイル版および Move リソースの識別 |
| 東芝 / TVS REGZA テレビ | `toshiba_regza_tv` | 下記の東芝メタデータ対応に加え、録画一覧でのみ利用可能な放送ネットワーク・サービス ID |
| 東芝 / REGZA レコーダー | `toshiba` | コピー可能回数、フレームレート、チャプタークエリ、録画フォルダからの USB ドライブ名取得 |
| パナソニック DIGA / VIERA | `panasonic` | リソース単位のコピー可能回数、チャプター、録画モード名、URL・HD/VGA 参照・代替リソース要素からの変換版リソース識別 |
| ソニー BDZ | `sony_bdz` | コピー可能回数、チャプター、録画詳細、実録画開始日時、ストレージ情報、メイン版およびモバイル版録画の識別 |
| ソニー PC TV Plus | `sony_pctv` | ソニーメタデータからのコピー可能回数 |
| シャープ AQUOS | `sharp` | コピー可能回数とチャプター。録画モードやその他のシャープ固有フィールドを拡張メタデータとして保持 |
| アイ・オー・データ REC-ON | `recon` | リソース単位のコピー可能回数、広報されたタグアクションによるチャプター取得、対応サービスからの録画詳細取得 |
| アイ・オー・データ RECBOX | `recbox` | ソニー、東芝、シャープ、パナソニック形式のコピー可能回数、およびサーバーが保持するソニー、シャープ、パナソニック形式のチャプター |
| バッファロー LinkStation | `linkstation` | ソニー、東芝、シャープ、パナソニック形式のコピー可能回数、およびサーバーが保持するソニー、シャープ、パナソニック形式のチャプター |
| ケーブル / 衛星セットトップボックス | `stb` | リソース単位のコピー可能回数、広報されたチャプタータグ、対応する録画詳細サービス |
| 対応ひかりTVチューナー | `stb_hikaritv` | セットトップボックスのメタデータおよび専用録画コンテナ |
| STW2000 | `stb_stw2000` | セットトップボックスのメタデータおよび STW2000 専用録画コンテナ |
| AM900 | `stb_am900` | セットトップボックスのメタデータおよび AM900 専用録画コンテナ |
| 標準 DLNA サーバー | `generic` | 標準の録画およびリソースメタデータ。機器固有の拡張フィールドはファミリー固有の解釈を行わずにそのまま保持 |

> [!IMPORTANT]  
> **DTCP-IP 自体は相互認証と暗号化転送を規定する規格であり、録画番組の一覧や保護情報のやり取りはその前段階である DLNA / UPnP で行われます。**  
> しかし、**この前段階の仕様はメーカーや機種ごとの独自拡張に大きく依存しており、たとえばダビング10 の残りダビング回数を示すフィールド名すらメーカー間で統一されていません。** 市販のレコーダー同士ですら相互接続性の問題が頻発するのはこのためです。  
> そのため、上記の一覧にない機種でもそのまま動作する場合もあれば、追加の対応が必要な場合もあります。
> 
> pydtcpip では、こうした機器依存の挙動を「プロファイル」と呼ばれるライブラリモジュールに隔離し、他の録画機器に影響を与えることなく特定の録画機器固有の問題に対処できるように設計されています。  
> **もしお使いのテレビやレコーダーで pydtcpip がうまく動作しない場合は、後述の [機器固有の挙動と互換性への貢献](#機器固有の挙動と互換性への貢献) を参照し、お手元の実機で機器対応を修正してプルリクエストをお送りください。**

## インストール

Python 3.13 以降が必要です。  
[uv](https://docs.astral.sh/uv/) または pip を使ってインストールしてください。

```bash
# CLI ツールとしてインストールする場合
$ uv tool install pydtcpip

# または pip でインストールする場合
$ pip install pydtcpip
```

他のプロジェクトにライブラリとして組み込む場合は、`uv add pydtcpip` で追加できます（uv を使用しているプロジェクトの場合）。  
ソースから開発または実行する場合は、リポジトリ内で `uv sync` を実行し、`uv run pydtcpip --help` で起動してください。

## リファレンス CLI 実装の使い方

pydtcpip 自体はアプリケーションへの組み込みを想定した非同期 Python ライブラリです。  
同梱の `pydtcpip` コマンドは、実機との接続確認やプロトコルの検証を目的として、動作確認および研究用のリファレンス実装として開発されました。  
機器検出、番組情報確認、Move 転送を統合したインタラクティブ UI、転送の進行状況を示すプログレスバー、中断した転送のレジューム機能など、録画データの転送に必要な機能を備えています。

### 1. 認証情報の準備

> [!IMPORTANT]  
> **録画番組の受信には、DTCP デバイス証明書（88 バイト）とそれに対応する個別秘密鍵（20 バイト）が必要です。**  
> 本パッケージはプロトコル実装のみを提供するものであり、デバイス証明書や個別秘密鍵は同梱されていません。ご自身で認証情報をご用意ください。

CLI を使用する場合、お使いの OS に応じたデフォルトのデータディレクトリに `credentials.env` を一度配置しておくと便利です。  
起動時に自動的に読み込まれるため、コマンドを実行するたびにファイルを指定する必要がなくなります。

| OS | デフォルトのデータディレクトリ |
| --- | --- |
| Linux その他 | `$XDG_DATA_HOME/pydtcpip/`（未設定の場合は `~/.local/share/pydtcpip/`） |
| macOS | `~/Library/Application Support/pydtcpip/` |
| Windows | `%APPDATA%\pydtcpip\`（`C:\Users\<ユーザー名>\AppData\Roaming\pydtcpip`） |

`credentials.env` に以下の2項目を16進数文字列（Hex）として記入します。

```dotenv
PYDTCPIP_CERTIFICATE=16進数文字列で表したデバイス証明書
PYDTCPIP_PRIVATE_KEY=16進数文字列で表した個別秘密鍵
```

同名の環境変数（`PYDTCPIP_CERTIFICATE`, `PYDTCPIP_PRIVATE_KEY`）で指定することも可能で、**ファイルよりも環境変数の値が優先されます**。  
秘密鍵が含まれるため、ファイルの読み取り・書き込み権限はご自身のアカウントのみに制限してください（Linux / macOS の場合は `chmod 600`）。

別のファイルを指定する場合は `--credentials`（`-c`）オプションを使用し、保存先ディレクトリ全体を変更する場合はサブコマンドの前に `--data-dir` を指定します。

```bash
$ pydtcpip move recording.m2ts --credentials /path/to/credentials.env
$ pydtcpip --data-dir /path/to/device-data move recording.m2ts
```

> [!TIP]  
> **SRM（System Renewability Message）** は、DTLA によって署名されたデバイス証明書の失効リストです。  
> 初回は SRM バージョン 0 で認証を行った後、接続した録画機器からより新しい SRM を受信すると、pydtcpip は自動的にデフォルトのデータディレクトリまたは `--data-dir` で指定されたディレクトリに `srm.bin` として保存します。  
> 以降の接続では、保存された `srm.bin` を使用して録画機器との相互認証を行います。  
> そのため、pydtcpip を使用するにあたって事前に SRM を用意する必要はありません。

### 2. レコーダーと番組情報の確認

PC を録画機器と同じホームネットワークに接続し、機器検出を実行します。  
機器 URL や録画 ID を省略すると、ターミナル上に一覧表が表示され、番号で選択できます。

```bash
# ホームネットワーク上の録画機器とその機器記述 URL を一覧表示
$ pydtcpip discover
                                                  Recorders
┏━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Name          ┃ Manufacturer      ┃ Model   ┃ Profile          ┃ Device description URL                    ┃
┡━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ REGZA-43Z570L │ TOSHIBA TVS REGZA │ 43Z570L │ toshiba_regza_tv │ http://192.168.1.73:20003/description.xml │
│ DBR-Z620      │ TOSHIBA           │ DBRZ6   │ toshiba          │ http://192.168.1.44:55247/dms/            │
└───────────────┴───────────────────┴─────────┴──────────────────┴───────────────────────────────────────────┘
```

`pydtcpip info` を実行してレコーダーと録画番組をインタラクティブに選択するか、以下のように両方を直接指定します。この例では合成されたダミーの録画メタデータを使用しています。利用可能なフィールドや画質の選択肢は機器によって異なります。

```text
$ pydtcpip info --server http://192.0.2.20:5000/description.xml --id V_42 --basic
Profile: generic
                                  Example recording
┌───────────────────────────────────────────────┬─────────────────────────────────┐
│ ID                                            │ V_42                            │
│ Date                                          │ 2026-01-01T20:00:00+09:00       │
│ Duration                                      │ 0:30:00.000                     │
│ Channel                                       │ Example channel                 │
│ Copies remaining (recording metadata)         │ Unsupported format              │
│ Selected resource Move support (protocolInfo) │ Yes                             │
│ Transfer copy control                         │ Available after transfer starts │
│ Resource 1                                    │ 1920x1080 (MPEG-2 / 18 Mbps)    │
│ Resource 1: Recording version                 │ Original recording              │
│ Resource 1: DLNA.ORG_PN                       │ DTCP_MPEG_TS_JP_T               │
│ Resource 1: Default selection                 │ Streaming, Move                 │
│ Resource 1: Duration                          │ 0:30:00.000                     │
│ Resource 2                                    │ 1280x720 (AVC / 3 Mbps)         │
│ Resource 2: Recording version                 │ Converted or mobile version     │
│ Resource 2: DLNA.ORG_PN                       │ DTCP_AVC_TS_JP_AAC_T            │
│ Resource 2: Duration                          │ 0:30:00.000                     │
└───────────────────────────────────────────────┴─────────────────────────────────┘
```

`info` は予定されていた放送日時、映像/音声情報、元のコピー回数値、利用可能なチャプターも表示します。ソニー互換のサービスや nasne では、追加の録画詳細を取得できます。  
オプショナルなクエリはデフォルトで実行されます。クエリが失敗した場合でも、その旨が報告されつつ取得済みの番組情報は引き続き表示されます。通常の録画一覧のみを読み取る場合は `--basic` を、収集したメタデータ、ソースレスポンス、およびクエリステータスをエクスポートする場合は `--json` を使用します。

```bash
pydtcpip info --basic
pydtcpip info --json --server http://192.0.2.20:5000/description.xml --id RECORDING_ID
```

有限のコピー可能回数は、最後の Move を除外した値として表示されます。機器のカウントが 10 の場合は「9回」と表示され、カウントが 1 の場合は「最後の Move のみ可能」を意味します。  
元のフィールド名と値も保持されます。欠落している値は「不明」のまま保持され、無制限コピーのマーカーは有限のカウントとは区別されます。

### 3. PC からの Move 転送による録画番組の保存

**`move` サブコマンドは、クライアントとして録画機器に接続し、GET Move 操作によって録画番組全体を保存します。**  
この方式は、録画機器側のリモコン操作を必要とせず、PC（クライアント）側の操作のみですべて完結します。

```bash
$ pydtcpip move recording.m2ts
```

別の画質を選択したい場合は、`info` で同じ録画を確認し、そのリソース番号を渡します。たとえば、インタラクティブに録画を選択した後にリソース 2 を使用する場合は、`pydtcpip move recording.m2ts --resource 2` と指定します。デフォルトの保存済み録画を使用する場合は `--resource` を省略します。

機器側で保護設定されている録画（`upnp:writeStatus` が `PROTECTED`）は Move できません。あらかじめ録画機器側でプロテクトを解除してください。  
録画中などの理由で機器が Move の開始を拒絶した場合、`move` はデータが転送される前に失敗し、コピー回数は消費されません。後ほど再試行してください。

> [!NOTE]  
> **一部の録画機器モデルでは、MPEG2-TS 録画（部分 TS / Partial TS）の SIT（Selection Information Table）に番組情報や日時情報を記録しないものがあります。**  
> REGZA テレビ等で録画された番組には、通常これらの情報が記録されている傾向にあります。
> 
> **CLI は、録画データを転送する前に、番組情報を XML および JSON のサイドカーファイルとして保存します。**  
> `recording.m2ts` の場合、同じディレクトリに `recording.xml` および `recording.metadata.json` として保存されます。JSON には利用可能なチャプター、追加の録画詳細、およびそれらの取得ステータスも含まれます。  
> 利用可能な情報は機器に依存します。各ファイルの内容については後述の [受信データ形式とメタデータ](#受信データ形式とメタデータ) を参照してください。

> [!WARNING]  
> **Move 操作は、転送元のコピー可能回数を1回分消費します。**  
> Move 操作が実行される前に、録画タイトルと残りコピー回数を確認する画面が表示されます。  
> 残りコピー回数がなく最後の Move のみが可能な録画や、ダビングが禁止され Move のみ許可されているコピーワンス録画の場合、この操作により転送元の録画番組は削除され、元に戻すことはできません。十分にご注意ください。

受信中、データは一時ファイル（`.recording.m2ts.part`）に書き込まれ、ディスクへの永続化が完了した後にのみ転送元へファイナライズ（`FINALIZE`）が要求されます。  
ファイナライズ要求前に転送が中断された場合、Move はキャンセルされて一時ファイルは削除されるため、転送元のコピー回数は減少しません。

> [!TIP]  
> **ファイナライズ要求を送信した後に切断等によりレスポンスを受信できなかった場合、受信データとレジューム情報（`recording.m2ts.pydtcpip-resume.json`）が保存されます。**  
> 通信が復旧したら、以下のコマンドを使用して、データを再受信することなくファイナライズのみを再開できます。
> 
> ```bash
> $ pydtcpip resume recording.m2ts
> ```
> 
> 転送元の機種によっては、ファイナライズ中に接続が失われるとレジューム情報を即座に破棄して再送を拒否する場合があります（DBR-Z620 で確認されています）。  
> その場合、pydtcpip はレジューム情報を削除し、受信した動画を `.recording.m2ts.part` として保存します。  
> 転送元の残りコピー回数が減少しているか、録画が削除されている場合、転送元ではすでに Move が正常に完了しています。

### 4. インタラクティブなレコーダーのブラウズと Move 転送

<img width="100%" alt="pydtcpip tui screenshot" src="https://github.com/user-attachments/assets/170f6577-f90b-4c82-828d-963b9159afff" /><br>

**`tui` サブコマンドは、`discover`、`info`、`move`、`resume` の機能を1つの対話型インターフェースとして提供します。**  
画面左側にネットワーク上で見つかったレコーダー、中央に選択されたレコーダーのフォルダと録画番組、右側にフォーカス中の録画の詳細が表示されます。  
プレイヤーへのストリーミング、送り出しダビングの受信、または診断データのエクスポートを行う場合は、それぞれ `stream`、`receive`、`dump` を直接使用してください。

```bash
# カレントディレクトリに Move した録画を保存
$ pydtcpip tui
# 別のディレクトリに保存
$ pydtcpip tui ~/Videos
```

録画一覧テーブルには、各録画の録画日時、長さ、画質、サイズ、残りコピー回数が、Move で転送されるリソースに基づいて表示されます。  
`~` が付いたサイズは広報されたビットレートと再生時間から推計されたもので、`*` が付いたサイズは機器が保存サイズを報告しなかったため暗号化転送サイズを示しています。  
カーソルが録画に合っている場合、詳細ペインには機器から広報されたすべての画質、チャプター、および追加の番組情報が表示されます。

| キー | 動作 |
| --- | --- |
| `Enter` / `Backspace` | 選択中のレコーダーやフォルダを開く / 親フォルダに戻る |
| `Space` / `a` | 選択中の録画を選択・解除 / フォルダ内の全録画を選択・解除 |
| `v` | 選択中の録画の画質を変更（デフォルトでは保存時の録画を使用） |
| `m` | 選択した録画を確認して Move 転送を開始 |
| `/` / `s` | フォルダ内のタイトルを絞り込み / ソート順を変更 |
| `c` | ファイナライズ前の実行中の転送をキャンセル |
| `+` | 機器検出で見つからないレコーダーを機器記述 URL で追加 |
| `l` / `q` | ログを表示 / 終了 |

選択された録画には `■` 印が付きます（別の画質が選択されている場合は黄色）。同じカラムに、セッション中にキューイングされた録画の状態が表示されます: `Q` キュー追加済み、`M` Move 実行中、`D` 完了、`R` ファイナライズのレジュームが必要、`C` 転送元がファイナライズを拒絶、`F` 失敗、`S` 停止。  
日本語入力システムのかな入力モードでも、`・` や `／` キーでタイトル絞り込みを開くことができます。

マウス操作も htop のように動作します: クリックでカーソル移動、ダブルクリックで行を開く/選択、ホイールでスクロール、カラムヘッダークリックでそのカラムによるソートが行えます。

`m` キーを押すと確認画面が開き、各録画のコピー回数、サイズ、保存先ファイルが一覧表示されます。最後の Move のみが残っている録画、コピー回数不明の録画、保存時以外のバージョンに対する警告もあわせて表示されます。  
録画は `tui` に指定したディレクトリに `<タイトル>-<識別子>.m2ts` として保存され（保存先は確認画面でも変更可能）、`move` サブコマンドと同じ XML および JSON メタデータファイルとともに1件ずつ順番に転送されます。  
保存先ファイルが既に存在する録画や、機器側で保護されている録画は除外され、複数のフォルダにリストされている同一録画は1回のみ Move されます。

> [!WARNING]  
> **Move は転送元から1回分のコピーを消費し、最後の Move のみが残っている録画やダビング禁止の録画は転送元から削除されます。**  
> 開始前に確認画面の警告を必ずご確認ください。

Move が完了しなかった場合、キューは一時停止し、転送元でコピーが消費された可能性があるかどうかの説明が表示されます。

転送元が Move の開始を拒絶し、オリジナル品質のストリーミングを提供している場合は、**Save in original quality**（オリジナル品質で保存）を選択できます。転送元の録画とそのコピー回数は変化しません。キューではその結果が **Saved via stream** と表示されます。  
同じ機器の以降の録画で Move が拒絶された場合にも再度確認せずに自動で保存するには、保存前にチェックボックスを選択してください。この選択は現在のキューにのみ適用されます。

ファイナライズ要求後に中断された Move は、転送リスト上でレジュームが必要な状態として表示されます。その項目で `Enter` を押すと、録画を再受信することなくファイナライズを行えます。  
DBR-Z620 のように、ファイナライズ中の切断後にレジューム情報を破棄する転送元はこの再開を拒絶します。保持される内容や Move が完了したかどうかの確認方法については、[3. PC からの Move 転送による録画番組の保存](#3-pc-からの-move-転送による録画番組の保存) の注記を参照してください。  
ファイナライズ中の終了操作は完了するまで待機し、受信中の終了操作は転送をキャンセルするかどうかを確認します（キャンセルした場合は転送元にコピーが残ります）。

本インターフェースにはターミナルが必要です。スクリプトやその他の非対話的な用途には、各種サブコマンドを使用してください。

### 5. ストリーミング再生

**`stream` サブコマンドは、DTCP-IP 対応リモート視聴アプリにおける録画番組ストリーミング再生と同等の機能を提供します。録画機器から送られてくる MPEG-2 TS ストリームを順次復号しながら標準出力へ書き出します。**  
ログ、プログレスバー、選択画面などはすべて標準エラー出力に出力されるため、ストリームを FFplay などの外部 MPEG2-TS 対応プレイヤーへパイプで渡すことでストリーミング再生が可能です。

以下のコマンドは、レコーダー上でインタラクティブに選択した番組をストリーミング再生する例です。FFplay でインターレース解除を行い、libaribcaption を使用して [ARIB STD-B24](https://www.arib.or.jp/kikaku/kikaku_hoso/desc/std-b24.html) 形式の字幕（ARIB 字幕）を表示させています。

```bash
$ pydtcpip stream | ffplay -loglevel panic -nostats -autoexit \
  -vf 'yadif=mode=send_field:parity=auto:deint=interlaced' \
  -scodec libaribcaption -sub_type bitmap \
  -i pipe:0
```

> [!NOTE]  
> Linux ディストリビューション提供の FFmpeg / FFplay パッケージには、ARIB 字幕の表示に必要な [libaribcaption](https://github.com/xqq/libaribcaption) が組み込まれていない場合があります。  
> [FFmpeg-Builds](https://github.com/FFmpeg-Builds/FFmpeg-Builds) では libaribcaption を含む FFmpeg ビルドが配布されているため、そちらの利用を推奨します。

> [!TIP]  
> `--start-ms` および `--end-ms` オプションを使用すると、受信する時間範囲をミリ秒単位で指定できます。  
> この機能は主にライブラリ利用時のシーク実装向けに提供されていますが、CLI からも利用可能です。  
> 機器から返される範囲は指定した位置の前後に及ぶ場合があり、デコーダーが先頭や末尾のフレーム境界で警告を出力することがあります。

### 6. ダビング先としての録画番組の受信

**本体メニューからの「送り出しダビング」のみに対応した録画機器の場合、`receive` サブコマンドを使って PC を DTCP-IP 対応 NAS（DTCP-IP 対応 DLNA サーバー）として待ち受けさせることで、録画データを受信できます。**

保存先ディレクトリを指定して起動すると、すべての IPv4 ネットワークアダプタで待ち受けを開始します。  
録画機器に通知される保存先 IP アドレスは自動的に設定されるため、通常は IP アドレスの指定や機器選択は不要です。

```bash
$ pydtcpip receive recordings
```

Wi-Fi など特定のネットワークアダプタでのみ待ち受けたい場合は、そのアダプタに割り当てられた PC の IPv4 アドレスを `--interface` で指定します。  
特定の録画機器からのみ受信を許可したい場合は、その IPv4 アドレスを `--source` で指定します（複数指定可能）。いずれのオプションも必要に応じて指定してください。

```bash
$ pydtcpip receive recordings --interface 192.0.2.10
$ pydtcpip receive recordings --source 192.0.2.20
```

サーバーが起動したら、録画機器のリモコンを操作して画面上でダビング対象の録画番組を選択し、ダビング先として「pydtcpip」を選択してダビングを開始してください。

> [!NOTE]  
> **受信した録画は指定ディレクトリに `.m2ts` として保存され、番組メタデータはサイドカーの `.xml` および `.metadata.json` に保存されます。**  
> 送信側から渡されたメタデータ（元の XML を含む）はそのまま保持されます。追加のソースクエリは検出されたメディアサーバーを必要とするため、`info` やクライアント主導の `move` で利用可能です。  
> DLNA 経由で提供された番組名が通常ファイル名として使用されます。  
> サーバーの待ち受けを停止するには、Ctrl+C を押してください。

> [!WARNING]  
> **`move` サブコマンドと同様に、ダビングは転送元のコピー回数を1回分消費します。**  
> 残りコピー回数がなく最後の Move のみが可能な録画や、ダビングが禁止され Move のみ許可されているコピーワンス録画の場合、この操作により転送元の録画番組は削除され、元に戻すことはできません。十分にご注意ください。

### 7. 対話なしでの実行

バッチ処理などの用途では、録画機器の DTCP-IP 対応 DLNA サーバーの URL を `--server`（`-s`）で、録画 ID を `--id` で指定することで、対話的な選択をスキップできます。

標準入力がターミナルでない場合も対話処理はスキップされますが、意図しない機器の選択を防ぐため、自動実行時は `--server` を明示的に指定することを推奨します。  
`move` サブコマンド実行前の確認もスキップする場合は、`--yes`（`-y`）を追加します。

```bash
$ pydtcpip info --server http://192.0.2.20:5000/description.xml --id RECORDING_ID
$ pydtcpip move recording.m2ts --server http://192.0.2.20:5000/description.xml --id RECORDING_ID --yes
$ pydtcpip stream --server http://192.0.2.20:5000/description.xml --id RECORDING_ID | ffplay -loglevel panic -nostats -autoexit \
  -vf 'yadif=mode=send_field:parity=auto:deint=interlaced' \
  -scodec libaribcaption -sub_type bitmap \
  -i pipe:0
```

スクリプト内で特定の画質を選択するには、その録画に対して `info` で表示された番号を使用します。以下の例では各操作でリソース 2 を選択しています。`Move only` とマークされたリソースは `move` で利用可能ですが、`stream` では利用できません。

```bash
$ pydtcpip move recording.m2ts --server http://192.0.2.20:5000/description.xml --id RECORDING_ID --resource 2 --yes
$ pydtcpip stream --server http://192.0.2.20:5000/description.xml --id RECORDING_ID --resource 2 | ffplay -loglevel panic -nostats -autoexit \
  -vf 'yadif=mode=send_field:parity=auto:deint=interlaced' \
  -scodec libaribcaption -sub_type bitmap \
  -i pipe:0
```

> [!NOTE]  
> 配信されているリソースの URL が分かっている場合は、`stream URL` や `move recording.m2ts --url URL --yes` のように直接指定することもできます。  
> 録画に対する `--resource N` と直接 URL の指定は排他です。これらを同時に指定するとエラーになります。  
> URL を直接指定した場合、DLNA の録画一覧は取得されないため、番組メタデータのサイドカーファイルやメタデータ由来の残りコピー回数は利用できなくなります。

### 8. ファイアウォールとネットワーク設定

ユニキャスト機器検出応答には UDP ポート 57000 が使用されます。  
機器のアナウンスおよび送り出しダビング検出には UDP ポート 1900 が使用されます。  
送り出しダビング転送には TCP ポート 57000 が使用されます。  
ファイアウォールが有効な場合は、ホームネットワークからの着信トラフィックを許可してください（ご家庭のネットワーク環境に合わせてアドレス範囲を調整してください）。

以下は、UFW が有効な環境でポート 57000 の受信を許可するコマンド例です。

```bash
$ sudo ufw allow from 192.0.2.0/24 to any port 57000
```

> [!NOTE]  
> UFW はデフォルトで UDP ポート 1900 のマルチキャスト着信を許可していますが、カスタムルールを使用している場合はそちらも許可してください。

> [!TIP]  
> 有線 LAN と Wi-Fi の双方が有効な場合でも、機器検出はデフォルトで各 IPv4 ネットワークに対して同時に実行されます。特定のネットワークに限定したい場合は、以下のように `--interface` オプションで PC の IPv4 アドレスを指定できます。  
> サブコマンドの前に `--search-port` を指定すると、検出ポートを変更できます（`0` を指定すると OS が自動的にポートを割り当てます）。  
> `discover` コマンドでアナウンスも受信したい場合は、UDP 1900 以外の応答ポートを使用してください。
> 
> ```bash
> $ pydtcpip --interface 192.0.2.10 discover
> ```

## pydtcpip を Python ライブラリとして使う

公開 API はすべて asyncio（非同期 I/O）を前提としています。

CLI と同じ形式で認証情報や SRM を管理したい場合は、明示的に `DeviceStore` を作成して使用します。  
`DeviceStore()` は OS ごとのデフォルトディレクトリを使用し、`DeviceStore(data_dir=Path('/path/to/device-data'))` を指定すると任意のディレクトリを使用できます。

以下のコード例は、`http://192.0.2.20:5000` で待ち受けている録画機器から指定した録画 ID の録画データを受信し、`.m2ts` ファイルとして保存する例です。

```python
import asyncio
from pathlib import Path

from pydtcpip import DeviceStore, DLNAClient, DTCPClient, FileSink, MoveResumeState, Recording


async def main() -> None:
    store = DeviceStore()
    output = Path('recording.m2ts')
    resume_path = output.with_name(f'{output.name}.pydtcpip-resume.json')

    def save_resume_state(state: MoveResumeState | None) -> None:
        if state is None:
            resume_path.unlink(missing_ok=True)
            return
        with resume_path.open('wb') as file:
            resume_path.chmod(0o600)
            file.write(state.model_dump_json().encode('utf-8'))

    async with (
        DLNAClient() as dlna,
        DTCPClient(
            store.load_credentials(),
            srm=store.load_srm(),
            on_srm_update=store.save_srm,
        ) as client,
    ):
        server = await dlna.get_server('http://192.0.2.20:5000/description.xml')
        recording = await server.get_metadata('RECORDING_ID')
        if not isinstance(recording, Recording) or recording.original_move_resource is None:
            raise ValueError('The recording has no original-quality resource for Move.')
        await client.move(
            recording.original_move_resource,
            FileSink(output),
            on_resume_state=save_resume_state,
        )


asyncio.run(main())
```

> [!WARNING]  
> **Python API の `client.move()` は、確認プロンプトを表示せずに転送元のコピー回数を消費します。**  
> 対象の録画番組および残りコピー回数の確認は、呼び出し元のアプリケーション側で行ってください。

メタデータの取得については、`await server.collect_metadata(recording)` が録画一覧、オプショナルなチャプター、追加詳細、クエリステータスを含む `RecordingMetadata` アーカイブを返します。余計なネットワークリクエストを行わずに録画一覧のみをパッケージ化する場合は `additional=False` を指定します。  
`await server.get_chapters(recording)` はチャプターを個別に取得し、`server.extension` は `SonyExtension.get_title_info()` や `NasneExtension.get_title_list()` などのファミリー固有の操作を公開します。これらの操作はメディアサーバーの HTTP セッションを共有します。  
`server.iter_recordings()` はそのファミリーの録画コンテナをトラバースし、`server.get_service_description(service)` は UPnP サービスによって広報されたアクションと順序付けられた引数を公開します。通常の `browse()` や `get_metadata()` の呼び出しでは、通常のリスト取得リクエストのみが実行されます。

> [!TIP]  
> OS のキーチェーンなど独自の保存場所を使用する場合は、`DeviceStore` を使わずに `DeviceCredentials(certificate=..., private_key=...)` に直接 bytes を渡すことができます。  
> その場合でも、`on_srm_update` コールバックを通じて SRM の更新を管理できます（`DubbingReceiver` も同様です）。

> [!NOTE]  
> ストリーミングメソッドの `client.stream(resource, on_data)` は、非同期コールバックの完了を待ってから次のデータを受信するため、呼び出し側の処理速度に合わせて受信レートが自動的に調整されます。  
> Move の場合、ファイナライズ要求は `Sink.persist()` が完了した後にのみ送信されます。  
> ログは標準の `logging`（ロガー名: `pydtcpip`）を通じて記録されます。

> [!IMPORTANT]  
> **受信データの保存、再生、出力、およびそれに付随するコンテンツ保護の適切な取り扱いは、本ライブラリを組み込むアプリケーション側の責任となります。**  
> 録画機器から取得したコピー制御情報や、受信ストリーム内のデジタルコピー制御記述子、コンテンツ利用記述子、DTCP 記述子などを参照し、用途に応じた適切な保存・出力制御を実装してください。  
> 記述子や取得経路によって情報の意味が異なるため、受信後の利用条件を残存コピー可能回数のみから判断しないようにしてください。  
> リファレンス CLI を使用する際も、受信データの保存場所や取り扱いはご自身で適切に管理してください。

## 受信データ形式とメタデータ

`DTCPClient`、`DubbingReceiver`、またはリファレンス CLI 実装（`move`、`receive`、`stream`）から得られる録画データは、**Blu-ray の BDAV 形式と同様、パケットサイズが 192 バイトの MPEG-2 TS（MPEG-2 Transport Stream: M2TS）です。**  
通常の TS パケット（188 バイト）の前に、後続の TS パケットをデコーダーへ入力すべきタイミングを示す 4 バイトのタイムスタンプヘッダが付与された「タイムスタンプ付き TS」として伝送されます（[ARIB STD-B21](https://www.arib.or.jp/kikaku/kikaku_hoso/desc/std-b21.html) のインターフェース仕様に準拠）。  
映像の再生だけであれば、一般的なメディアプレイヤーや動画処理ツールで基本的にそのまま取り扱いが可能です（字幕表示には FFplay や TvtPlay などの対応プレイヤーが必要です）。

その内容は、1つの物理チャンネルに含まれるすべての番組を収めた放送波 TS そのものではなく、**対象の番組（1つのサービス）のみを抽出して保持した部分 TS（Partial Transport Stream）です。**  
通常の放送波 TS に含まれる NIT、SDT、EIT、TOT といった番組情報テーブルは含まれず、部分 TS 向けの **PAT**、**PMT**、**DIT**（Discontinuity Information Table）、**SIT**（Selection Information Table）が含まれます。  
映像データは、DR（ダイレクトレコーディング）モードの録画では MPEG-2（通常 1080i）、いわゆる「3倍モード」など AVC（H.264）で圧縮された録画では H.264 で格納されます（解像度や画質は録画予約時の画質設定に依存します）。

PMT や SIT の詳細な構造は [ARIB STD-B10](https://www.arib.or.jp/kikaku/kikaku_hoso/desc/std-b10.html) や [ARIB TR-B14](https://www.arib.or.jp/kikaku/kikaku_hoso/desc/tr-b14.html) / [TR-B15](https://www.arib.or.jp/kikaku/kikaku_hoso/desc/tr-b15.html) などの技術資料で定義されており、コピー制御情報、DTCP 保護情報（`DTCP_descriptor`）、ネットワーク識別子などが格納されています。  
一部の機器では、SIT 内に番組名や放送日時を記述する場合もあります。  
また、映像や音声のほかに **ARIB STD-B24 字幕ストリームやデータ放送（データカルーセル）が多重化されている場合があります。**  
ただし、字幕やデータ放送が含まれるか、映像と音声のみが出力されるかは、録画機器の実装や録画モードによって異なります。

> [!NOTE]  
> 実際の傾向として、放送波を無変換で記録する DR モードを主体とするテレビ等の機器では、字幕や完全な番組メタデータが TS 内にそのまま残されているケースが多く見られます。この傾向は実機の REGZA テレビでも確認されています。  
> 一方、AVC（H.264）等で再圧縮された録画では、レコーダーによって SIT 内に番組タイトルや放送日時の記述子が含まれない場合があります（前述の通り）。
> 
> そのため、**リファレンス CLI 実装の `move` や `receive` では、`.m2ts` ファイルと並んで XML および JSON のメタデータサイドカーを保存します。**  
> DIDL-Lite には番組名、詳細な番組説明、放送日時、チャンネル名、ジャンル、残りコピー回数などの放送メタデータが格納されており、メーカーや機種固有の拡張要素も含まれます。  
> **TS 内に存在しない情報を含め、後から番組を特定できるように、アーカイブの際は `.m2ts`、`.xml`、`.metadata.json` をセットで保管してください。**

XML は標準的な DIDL-Lite の item 形式を保持し、ARIB の放送外字記号は読みやすい Unicode に変換されます。JSON にはその変換前の元 XML 値とともにパース済みフィールド、リソース属性、生のコピー回数、その解釈、および観測日時が記録されます。  
クライアント主導の Move では、機器記述、オプショナルなクエリで使用されたサービス記述、チャプター、および追加レスポンスも含まれます。ソースアイテムの XML は再シリアライズされるため、名前空間接頭辞や空白文字は元のレスポンスと異なる場合があります。送り出しダビング受信では、送信元の完全な `CreateObject` XML が変更されずにそのまま保持されます。  
JSON の `responses` フィールドには、メタデータ形式をパースできなかった場合でも、完全な HTTP および SOAP のレスポンスボディ、ヘッダー、ステータスコード、および観測日時が保持されます。

機器全体の機能宣言と録画固有の Move 権限は区別して管理され、HEAD および GET のレスポンスメタデータは個別に記録されます。パナソニックの HTTP エラーには、利用可能な場合に機器の `error-info` および `Error.pxn.panasonic.com` フィールドが含まれます。パナソニックのコピー回数について、CLI は十分な情報がある場合は個々の録画メタデータを使用し、選択されたリソースのカウントが欠落している場合は親の一覧をクエリします。

nasne のチャプター時刻はサムネイル位置から推定されます。時刻に変換できないエントリを含め、元の位置が保持されます。

JSON には、各オプショナルクエリが成功したか、省略されたか、非対応か、要求されなかったか、失敗したかが記録されます。転送ヘッダー、コピー制御の観測値、および受信、永続化、Move ライフサイクルの各イベントは個別に追加されます。転送が失敗した場合でも収集されたメタデータは保持され、`resume` は既存のアーカイブを更新します。  
イベント更新に失敗した場合、CLI は警告をログに出力し、録画の保存とファイナライズを継続します。以降のイベントでは蓄積された履歴を用いてメタデータの更新を再試行しますが、ストレージエラーが解消されない場合は保存された履歴が不完全なままになる可能性があります。  
メタデータサイドカーには、認証鍵や Move レジューム用の秘密情報は含まれません。ただし番組名や機器アドレスは含まれるため、ファイルを共有する際は個人アーカイブとして適切に取り扱ってください。

## 機器固有の挙動と互換性への貢献

前述の通り、**DLNA / UPnP レイヤーにおいては、ダビング10 の残りダビング回数の表現方法にとどまらず、独自の SOAP アクション、拡張ヘッダー、名前空間宣言の配置場所、さらにはクライアントが登録されていない場合の HTTP ステータスコードの意味に至るまで、メーカーや世代によって慣例が大きく異なります。**

**そのため、あらゆるテレビやレコーダーで確実に動作させるには、実機のレスポンスに基づく検証と機器プロファイルの拡充が不可欠です。**  
未検証の機種をお使いの場合、トラブルシューティングやプロファイルの修正を行う際には、`dump` コマンドを使用して機器のレスポンスをキャプチャしてください。  
以下のコマンドを実行すると、認証情報を必要とせず、コピー回数も消費せずに、機器記述、サービス定義、録画一覧、動画の HEAD レスポンスをエクスポートできます。

```bash
$ pydtcpip dump dump-output --mask-private

                                 Recorders
┏━━━━━━━━┳━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┓
┃ Number ┃ Name          ┃ Manufacturer      ┃ Model   ┃ Profile          ┃
┡━━━━━━━━╇━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━━━━━━━━┩
│      1 │ REGZA-43Z570L │ TOSHIBA TVS REGZA │ 43Z570L │ toshiba_regza_tv │
│      2 │ DBR-Z620      │ TOSHIBA           │ DBRZ6   │ toshiba          │
└────────┴───────────────┴───────────────────┴─────────┴──────────────────┘
Recorder number [1/2]: 1
dump-output/description.xml (Device description)
dump-output/scpd-ConnectionManager.xml (ConnectionManager service description (HTTP 200))
dump-output/scpd-ContentDirectory.xml (ContentDirectory service description (HTTP 200))
dump-output/browse-01.xml (Folder 1 listing)
dump-output/browse-02.xml (Folder 2 listing)
dump-output/recording-01.xml (Recording 1 metadata)
dump-output/recording-01-head.txt (Recording 1 media HEAD response)
dump-output/recording-02.xml (Recording 2 metadata)
dump-output/recording-02-head.txt (Recording 2 media HEAD response)
dump-output/recording-03.xml (Recording 3 metadata)
dump-output/recording-03-head.txt (Recording 3 media HEAD response)
dump-output/recording-04.xml (Recording 4 metadata)
dump-output/recording-04-head.txt (Recording 4 media HEAD response)
dump-output/recording-05.xml (Recording 5 metadata)
dump-output/recording-05-head.txt (Recording 5 media HEAD response)
Check the output for unmasked information before sharing it.
```

> [!NOTE]  
> エクスポートした機器レスポンスを公開共有する場合（プルリクエストや動作ログに添付する場合など）は、必ず `--mask-private` を付けてエクスポートしてください。  
> `--mask-private` オプションは、既知の技術属性および 0 から 999 までの未知の整数（先頭のゼロなし）を保持します。これにより、未ドキュメントのカウンターやステータス値の特定に役立ちます。識別子、認証情報、個人情報、日付と名付けられたフィールドはこの整数例外から除外されます。番組名、放送日時、ユーザー設定の機器名はマスキングされます。録画 ID やリソース URL の参照には一貫したエイリアスが付与され、UDN、IP アドレス、MAC アドレスはドキュメント用のダミー値に置き換えられます。  
> 未知の小さな整数を残すのは診断上の妥協策であり、完全な匿名性を保証するものではありません。  
> 公開する前に、念のためマスクされていない情報が含まれていないか内容をご確認ください。

> [!IMPORTANT]  
> **単に Issue を立てるだけでなく、非対応の機器はご自身で修正してプルリクエストをお送りください。**  
> 想定していたよりもはるかに多くの互換性レポートや「手元のレコーダーで動かない」という Issue が寄せられています。  
> 私自身がこれ以上このプロジェクトに多くの時間を割くことは困難です。  
> 正直なところ、自分が所有していないハードウェアについて、レポートだけから原因を推測するのは機器固有の癖が絡むため困難です（どうせご自身でテストしてもらわないと修正の確認もできません）。  
> 動作ログ自体はある程度有用ではありますが、Issue が予想以上のペースで積み上がりノイズになってしまったため、Issue の通知はオフにしています。
> 
> 互換性レポートの多くは、すでにユーザーご自身の LLM エージェントを使って書かれているようにお見受けしますし、それ自体はまったく問題ありません。  
> **互換性の問題を報告されるのであれば、ご自身の LLM エージェントを使ってお手元の機器で動くところまで修正し、最初からプルリクエストを送ってください。**  
> そうしていただければ、Issue が際限なく増え続けるのを防げますし、私にとっても追加の手間をかけずに実機で検証済みのコードを受け取ることができます。
> 
> これを見越して、**pydtcpip では機器固有の挙動をメーカー・モデルごとの独立したプロファイルに分離しており、コードベース全体のコア動作を変更しない限り、変更を迅速にマージできるように設計されています。**  
> 特定のモデルのためにコア動作の調整が必要な場合でも、機器固有のフックとして実装することが可能です。  
> 他のモデルを破壊せず、お手元の実機で動作する変更であれば迅速にマージしますので、**単に Issue を投げるのではなく、ご自身のエージェントを活用して PR を送ってください。**
> 
> このプロジェクトは元々バイブコーディングで作られたものであり（もちろん堅牢に作ろうとはしていますが）、何よりも多様な環境で動作することが重要ですので、PR は積極的に歓迎しています。  
> 要するに、**自分が持っていないハードウェアのために LLM を使ってこれ以上自分でコードを書くのは大変すぎるので、自分のモデルは各自でローカルで修正して成果を持ち寄ってください、ということです。**

## 研究資料

本セクションでは、ユーザー自身が所有する録画機器との相互運用の観点から、DTCP-IP 仕様とクライアント実装の関係について考察します。  
以下の分析手法は、これらの実装を理解し検証するための技術的背景を提供するものです。

### なぜ今、機器から録画を救出する必要があるのか

日本の地上波および衛星デジタル放送では、無料の放送波であってもほぼすべての番組にコピー制御（ダビング10 およびコピーワンス）が適用されています。  
DTCP-IP 自体は国際標準規格（[IEC 62481-3](https://webstore.iec.ch/en/publication/31411)）に含まれており、米国での衛星放送 DVR など日本国外でも採用例は存在します。  
しかし、日常的な家庭用テレビの録画がこれほど強力な機器制限に縛られている環境は、事実上日本特有のものです。

家庭用録画テレビやレコーダーは、内蔵または外付け HDD に録画する際、個別の機器固有の鍵で映像を暗号化して保存します。  
そのため、機器を買い替えたりメイン基板が故障したりすると、同じ HDD を別のテレビや PC に繋ぎ替えても内容を再生することはできなくなります。

これまで既存の録画番組を移行する公式な手段として提示されてきたのは、Blu-ray ディスクへの書き出し、SeeQVault 対応 HDD の利用、メーカー公式の視聴・持ち出しアプリ、そしてネットワークダビングでした。  
しかし現在、これらの選択肢は一斉に衰退の途を辿っています。

- **光学メディア・レコーダーからの撤退とドライブ故障**: パナソニックに続き、ソニーも[録画用 Blu-ray メディアの生産終了](https://www.sony.jp/rec-media/info2/20250123.html)および[すべての Blu-ray レコーダーの出荷完了](https://www.sony.jp/bd/info2/20260209.html)を発表し、TVS REGZA もレコーダーの生産を終了しました。
  - 機械的な駆動部を持つ光学ドライブはレコーダー内部で最も故障しやすい部品の1つであり（開発者自身の所有機でも HDD より先にドライブが故障しました）、ドライブが故障すればディスクへの退避すら不可能になります。
- **SeeQVault の衰退**: 機器買い替え後の引き継ぎを謳っていた SeeQVault も対応機器が減少し、[PC 用の SeeQVault Player Plus もサービス終了およびライセンス認証終了](https://www.sony.jp/software/store/products/seeqvault-player/info/)を迎えるなど、長期的な保存手段としては破綻しつつあります。
- **公式アプリの提供終了とメーカーの廃業**: ソニーの [Video & TV SideView](https://www.sony.jp/support/software/videotvsideview/2025/09/20250902.html) や TVS REGZA の [スマホ de レグザ](https://www.regza.com/news/2026-news/20260109) など公式アプリのサービス終了発表が相次いでおり、終了後は端末内にダウンロード済みの番組すら再生不能になるケースもあります。
  - さらに、船井電機の破産に伴う [Funai Connect および全レコーダーのソフトウェアアップデート終了](https://funai.jp/news/detail/1733403221.html) に見られるように、メーカー自体も永遠ではありません。
  - 現時点で動作しているサードパーティ製アプリや機器のネットワークダビング機能であっても、ブラックボックスであるファームウェアや認証サーバーがいつまで維持されるかは不透明です。

これから放送される番組であれば、PC チューナー、B-CAS カード、および [ARIB STD-B25](https://www.arib.or.jp/kikaku/kikaku_hoso/desc/std-b25.html) スクランブル解除ライブラリ（[libaribb25](https://github.com/tsukumijima/libaribb25) など）を組み合わせた手法（いわゆる「TS 抜き」環境）が確立されています。  
これは特定の機器やアプリの寿命に縛られることなく、通常の MPEG-TS ファイルとして私的バックアップを残せる実用的な手段ですが、**家庭用テレビやレコーダーの中に既に保存されている過去の録画番組には一切適用できません。**

各家庭には、再放送や配信のないローカル番組や、家族が偶然ニュースに映った記録など、テレビの買い替えを躊躇わせるほど大切な録画が存在します。  
今後数年で HDD や基板が寿命を迎える中、機器と一緒にそれらの録画を諦めるしか道はないのでしょうか。  
ハードウェアもソフトウェアも永久には維持されない以上、これは業界側としても本来無視できない問いのはずです。

pydtcpip は、機器がまだ動作しているうちに、録画機器自身が持つネットワーク転送機能を利用して、大切な録画番組を劣化なく PC に救出するために開発されました。  
同時に、20 年以上にわたり公開実装が存在しなかった DTCP-IP の実態を、動作するコードと技術的分析を通じて明らかにするための研究資料でもあります。

### DTCP-IP とは何か？

#### UPnP / DLNA と DTCP-IP の関係、そして mTLS と共有する構造

ホームネットワーク上での録画転送は、単一のプロトコルだけで動作しているわけではありません。  
機器間の連携指針を定めた **DLNA** の枠組みの中で、機器検出や一覧取得を **UPnP / UPnP AV** が、実際の映像転送を **HTTP** が、そして保護コンテンツに対する認証と暗号化を **DTCP-IP** が担当しています。

つまり、pydtcpip は単なる DTCP-IP の暗号・認証ライブラリではなく、録画番組を検索して取得するための **DLNA / UPnP クライアント** と、ダビング先として待ち受ける **DLNA サーバー（受信サーバー）** の双方を実装しています。  
このレイヤー分離があるため、DTCP-IP に対応していない一般的な DLNA クライアントであっても録画一覧の取得までは可能であり、再生を開始しようとした段階で初めて拒絶されることになります。

```mermaid
flowchart TB
    subgraph ClientSide["pydtcpip（受信機 / クライアントおよびダビング待ち受けサーバー）"]
        direction LR
        DLNA["DLNAClient / MediaServer<br/>SSDP 検出 / ContentDirectory ブラウズ<br/>機器ファミリープロファイルによる差異吸収"]
        DTCP["DTCPClient<br/>AKE 相互認証 / PCP 復号<br/>GET Move 制御"]
        RECV["DubbingReceiver<br/>MediaServer 広報 / CreateObject<br/>HTTP POST 受信 / 100 Continue 制御"]
    end

    subgraph Layers["関連規格とその役割"]
        direction TB
        UPNP["UPnP / UPnP AV<br/>機器検出（SSDP） / 録画メタデータ（DIDL-Lite）"]
        DLNARULE["DLNA ガイドライン + 機器独自拡張<br/>protocolInfo / 転送モード / 残りコピー回数フィールド"]
        DTCPIP["DTCP-IP (DTCP V1 / V1SE)<br/>AKE 相互認証 / 鍵交換 / AES-128-CBC 暗号化転送 / Move"]
    end

    DLNA --> UPNP
    DLNA --> DLNARULE
    RECV --> UPNP
    RECV --> DLNARULE
    RECV --> DTCPIP
    DTCP --> DLNARULE
    DTCP --> DTCPIP
```

DTCP-IP は IEEE 1394（i.LINK）時代の DTCP を IP 向けに拡張した歴史的経緯から、TLS ではなく独自の TCP ハンドシェイク（AKE: Authentication and Key Exchange）と暗号化パケット形式（PCP）を採用しています。  
**しかし、通信プロトコルとしての本質的な構造は、クライアント証明書を用いた相互 TLS（mTLS）に、コピー制御情報と Move の状態管理を組み合わせたものと同等です。**

送信側と受信側は互いに DTLA 署名入りのデバイス証明書を提示し合い、対応する個別秘密鍵を用いた楕円曲線署名と鍵共有によって交換鍵を確立します。  
その後の映像データ自体の暗号化には、一般的な標準規格である **AES-128-CBC** が使用されます。  
自己署名の鍵ペアでは認証を通過できず、DTLA の公開鍵で検証可能な正規の証明書と秘密鍵のペアを持つ相手とのみ通信が成立します。

**したがって、pydtcpip の処理構造は、記録メディア上の暗号化データを解除する BD リッピングや、スマホアプリが端末内に保存したオフライン視聴用ファイルの独自暗号を復号する行為のいずれとも異なります。**  
録画機器自身が外部に公開しているネットワーク転送機能に対して受信機（Sink）として接続し、正規の認証情報で相互認証を完了した上で映像を受信します。

認証から永続化、ファイナライズ、完了に至る GET Move のシーケンスは以下の通りです。

```mermaid
sequenceDiagram
    participant R as 録画機器
    participant C as pydtcpip

    C->>R: HTTP HEAD（認証先 DTCP1HOST / DTCP1PORT の取得）
    R-->>C: 200 OK (application/x-dtcp1)
    Note over C,R: TCP 制御接続上での Move 開始および相互認証（IP TTL = 3）
    C->>R: MV_INITIATE + AKE CHALLENGE / RESPONSE (ECDSA / ECDH)
    R->>C: RTT 近傍確認 (RTT_SETUP / RTT_TEST / RTT_VERIFY)
    R->>C: MV_EXCHANGE_KEY（Move 交換鍵） + SRM 更新
    C->>R: HTTP GET (BLKMove.dtcp.com ヘッダー付き)
    loop 転送中のストリーム
        R-->>C: PCP 暗号化パケット (AES-128-CBC)
        C->>C: 復号して Sink.write() を呼び出し
    end
    C->>C: Sink.persist() で録画全体をディスクに永続化
    C->>R: MV_FINALIZE（ファイナライズ要求）
    R-->>C: MV_FINALIZE ACCEPTED (MAC 検証)
    C->>C: Sink.commit() で録画ファイルを確定
    C->>R: MV_COMPLETE（完了通知）
```

通常のストリーミング（`stream`）では、`MV_INITIATE` やファイナライズ・完了処理を行わず、通常の交換鍵でデータを受信・復号します。  
ダビング待ち受け（`receive`、POST Move）では、録画機器から `CreateObject` および HTTP POST（`Expect: 100-continue`）を受信した後、ボディ送信前の `expect_handler` 内で上記と同様に Move 相互認証を完了します。  
その後、鍵ラベルを付与した `100 Continue` を返してからボディを受信し、`Sink.persist()` 完了後に最終的な HTTP `200 OK` を返してから、`MV_FINALIZE`、`Sink.commit()`、`MV_COMPLETE` へと進みます。

#### B-CAS / ARIB STD-B25 スクランブル解除との構造的な対応関係

PC 上での日本のデジタル放送の取り扱い（B-CAS カードと libaribb25 を使った ARIB STD-B25 スクランブル解除）に詳しい方であれば、両者を比較するとその構造が明快に理解できます。  
B25 スクランブル解除が B-CAS カードとの通信を通じて放送のスクランブル解除鍵を取得するのに対し、DTCP-IP ではデバイス証明書と個別秘密鍵を用いて録画機器との間で相互認証および鍵交換を行います。  
すなわち、DTCP-IP の認証情報は、コンテンツを受信する資格を示す素材として、B-CAS カード（近年の機器では ACAS チップ）に直接対応する役割を果たしています。

B-CAS カードも元々は正規のテレビやレコーダー、PC チューナーに付属しているものであり、libaribb25 は独立した受信機実装からそれらのカードを利用して規格に沿って放送波をスクランブル解除します。  
**DTCP-IP の認証情報も同じ位置づけであり、正規の製品向けに提供された素材を独立した受信機実装から利用し、規格に沿って復号してストリームを取得した上で、その後の保存や再生は上位のアプリケーションやユーザーに委ねられます。**  
認証素材が物理カードの形を取るか、計 108 バイトのソフトウェアデータ（デバイス証明書と個別秘密鍵）の形を取るかという媒体の違いはあっても、受信機実装の立ち位置は libaribb25 と同一です。  
DTCP-IP という名称やその詳細の非公開性から近づきがたく見えがちですが、行われている技術的処理は既存のデジタル放送受信環境と同じ系譜に属しています。

### 実装仕様と設計方針

UPnP / DLNA / DTCP-IP プロトコルの全体像のうち、pydtcpip は家庭内の録画番組を劣化なく受信・保存・移行するために必要な機能群（サブセット）のみを実装しています。  
対応範囲と除外・未実装の機能は以下の通りです。

| 分類 | 実装済み機能 | 除外・未実装の機能 |
| --- | --- | --- |
| UPnP / DLNA | SSDP による検出および広報 / ContentDirectory ブラウズ / CreateObject / DestroyObject / GENA イベント通知（ダビング受信側） / `protocolInfo` / `TimeSeekRange` / `X_GetDLNAUploadProfiles` | 録画予約 / 電子番組表（EPG） / 機器向けのメーカー独自変換準備 / 汎用メディアプレイヤーの再生制御 |
| DTCP-IP 認証・暗号化 | Full Authentication（ECDSA / ECDH） / IP TTL = 3 制限 / RTT 近傍確認 / PCP（AES-128-CBC 復号および E-EMI 取得） / SRM 署名検証・失効確認・相互更新 | Enhanced Full Authentication / PCP2 / 宅外リモートアクセス / DTCP+ |
| Move / 転送 / ストリーミング | 通常ストリーミング（`on_data` バックプレッシャー制御） / GET Move（`FINALIZE` / `COMPLETE` / `CANCEL` / レジューム） / POST Move 受信（`DubbingReceiver`） | DTCP Source としての再生ストリーミングサーバー提供 |
| 機器互換性 | レコーダー、NAS、STB のメタデータに対応した継承可能なプロファイルツリー、および分離されたオプショナル通信拡張 | 「対応機器」に記載された追加ファミリーおよびクエリの実機ハードウェア検証 |

実装にあたっては、公開されている DTCP V1 / V1SE、DLNA、ARIB の各仕様書、および実機の挙動に可能な限り忠実であることを目指しています。

- **Move の安全性と永続化保証**: `Sink.persist()` によるディスクへのデータ永続化が完了した後にのみ `FINALIZE` を送信し、検証済みのファイナライズ応答を受信してから `Sink.commit()` および `COMPLETE` を行います。ファイナライズ応答が途絶した場合は、交換鍵と乱数値を `MoveResumeState` として保持し、データの再受信なしにファイナライズを再開可能
- **保護情報の厳密な分離**: 録画一覧メタデータの残りコピー回数、`protocolInfo` の保護フラグ、受信 PCP の E-EMI を明確に区別し、それぞれ情報源と4つの取得ステータス（`known`, `not_observed`, `omitted`, `unsupported`）を保持。省略された値を恣意的に 0 や非対応として再解釈しない
- **機器固有ロジックの隔離**: メーカーや世代による慣例の差異は `pydtcpip/dlna/profiles/` 以下のプロファイルに閉じ込め、テスト（`tests/test_profiles.py`）により AST レベルでインポート境界を検証してコア層への混入を防止
- **暗号演算と MAC の実機検証**: 自動テストには、実機での受信および Move を通じて検証された既知の鍵導出およびファイナライズ MAC のテストベクトルを含め、プロトコル処理の整合性を担保

ただし、DTCP-IP 仕様書には一般公開されていない詳細が含まれるため、**本実装はあくまで非公式の互換実装にとどまります。**  
可能な限り仕様に忠実に設計・テストされていますが、完全な規格適合やあらゆるメーカー・型番のレコーダーでの動作を保証するものではありません。

### 研究により明らかになった保護モデルの構造的課題

#### 相互認証が証明するものと復号後の境界

いかに複雑な保護方式であっても、映像が最終的に人間の目に見える形で画面に表示される以上、受信側のどこかで平文のストリームに復号される必要があります。  
DTCP-IP の相互認証が暗号学的に検証できるのは、「相手が有効なデバイス証明書に対応する秘密鍵を行使できること」までに限られます。  
接続先の PC やスマートフォン上でメーカー公式のアプリが動作しているか、復号後にアプリ独自の暗号化で再度保護されているかといった点までは、送信側の録画機器からは検証できません。  
**そのため、DTLA 署名入りのデバイス証明書とそれに対応する個別秘密鍵を持つ受信機実装であれば、通常の機器と全く同一の手順で相互認証と受信を完了できる構造になっています。**

#### 汎用 OS 向けクライアントとオンライン鍵配信の形態

製造時に専用チップや保護領域に鍵を書き込める専用のハードウェアレコーダーとは異なり、スマートフォンや PC などの汎用 OS には DTCP-IP を OS レベルで扱う標準的な仕組みが存在しません。  
そのため、後からインストールされる視聴アプリケーションは、ソフトウェアの形でデバイス認証情報を受け取って利用する構成を取らざるを得ません。

一般に、汎用 OS 向けのクライアントアプリでは、Android の APK などのアプリパッケージ内に固定の機器鍵を直接埋め込むのを避けるため、初回起動時にオンラインのアクティベーションサーバー（鍵配信 API）からデバイス証明書と秘密鍵を取得する設計が採られることがあります。  
しかし、配信 API のクライアント認証がハードウェアによる鍵保護や実行環境の完全性検証（Google Play Integrity など）と結びついていない構成も珍しくありません。

通信用の認証素材からレスポンスのペイロード復号に至るまでがアプリのコードおよびネイティブ共有ライブラリ（JNI ライブラリ等）の中で完結している場合、サーバー側の発行方式によって以下の2つの類型が考えられます。

- **共有固定鍵の配信（全端末で同一のデバイス認証情報を共有する構成）**  
  - アプリ内のエンドポイント設定と共通の認証素材を用いてサーバーに配信リクエストを送ると暗号化された認証データが返され、ネイティブライブラリの初期化・復号処理を通じてデバイス証明書と個別秘密鍵が復元される構成です。  
  - 異なるデバイス識別子を持つリクエストに対しても同一のデバイス証明書（88 バイト）と秘密鍵（20 バイト）が返されるため、複数の端末が同一のデバイス ID を共有します。
- **リクエストごとの個別鍵発行（リクエストごとに異なるデバイス認証情報を発行する構成）**  
  - パッケージのアセットやリソース内に通信用認証情報が同梱されており、ネイティブ関数によって構築された端末識別パラメータとともにサーバーへ認証リクエストを送信し、レスポンスペイロードがプレイヤー側のネイティブ復号関数によってデコードされる構成です。  
  - 異なるベンダーのクライアントアプリであっても同一の鍵配信 SaaS / 基盤が利用されている場合があり、リクエストごとに異なる個別のデバイス証明書（88 バイト）、個別秘密鍵（20 バイト）、および初期 SRM が発行されます。

外部から見ると難読化された独自処理によって保護された仕組みに見えますが、分析上の重要な性質として、**人間も LLM も復号アルゴリズム自体を一から解読して再実装する必要がない**という点が挙げられます。  
実機やエミュレータ上でアプリ全体を起動しなくても、パッケージに含まれるネイティブバイナリ（ARM64 共有ライブラリなど）のセグメントと動的再配置を [Unicorn](https://www.unicorn-engine.org/) などの CPU エミュレータ上に配置し、最小限のフックによって標準 C ライブラリの呼び出し（`malloc`、`memcpy`、時刻取得など）を充足させ、該当する関数のアドレスを呼び出すというアプローチを取れば、バイナリ自身の復号ルーチンをそのまま実行して出力を得ることが可能になります。

**得られたデータの正当性も、実機に接続する前に pydtcpip の `DeviceCredentials` に渡すことでオフラインで判定できます。**  
証明書の先頭 48 バイトに対する末尾 40 バイトの DTLA ECDSA-SHA1 署名検証、および 20 バイトの秘密鍵から導出される楕円曲線公開鍵の一致確認の双方が通過すれば、暗号学的に有効なペアであるかどうかが確定します。  
**静的解析対策としてオンライン配信が導入されていたとしても、通信素材とネイティブ処理がアプリ内に完結している限り、実機環境なしで単独検証が可能な構造に変わりはありません。**

#### 失効リスト（SRM）は実効的に運用できるのか？

流出した機器鍵や非公式実装の利用を排除しようと、単調増加するバージョン番号を持つ署名付き失効リストである **SRM（System Renewability Message）** を用いて失効させようとしても、上記の2つの類型それぞれにおいて運用のジレンマが生じます。

- **共有固定鍵の配信の場合:** そのデバイス ID を失効させると、同一の鍵を使用している公式アプリの一般ユーザー全体にも影響が及ぶため、事前にすべてのユーザーへ鍵の更新が行き渡らない限り失効に踏み切ることが困難になります。  
- **リクエストごとの個別鍵発行の場合:** 逆に、公式アプリと同じ通信認証情報と自己申告のデバイス識別子によって認証情報を取得できるため、サーバー側の発行ログから非公式の利用のみを遡及して特定し、特定の ID を失効させること自体が困難です。

**それ以前に、更新された SRM が各家庭の機器に実際に届くのかという問題もあります。**  
BD の AACS などのメディアベース DRM では、新作の市販ディスクを通じてネットワークに接続されていないプレイヤーに対しても最新リストを強制的に配信できますが、**DTCP 仕様にはブラウザの CRLSet のような、すべての機器が定期的に SRM を取得する共通のオンラインエンドポイントが存在しません。**  
コンテンツ、メディア、外部通信機器、または対応機器同士の接続を通じて、より新しいバージョンを受け渡していく設計にとどまっています。

**実際、実機のレコーダーと相互認証を行ってみると、登録機器数が十数個程度しか載っていない古いバージョン 2 の SRM が現在も保持されている事例が確認されています。**  
また、クライアント側の通常の利用経路においても、**外部サーバーから定期的に最新の SRM を取得する処理が存在しない場合や、失効後に新しい鍵を取得するリカバリ経路が存在しない場合、あるいは外部サーバーから最新の SRM 自体が配信されていない場合**があります。  
さらに、各家庭のレコーダーに対しても新しいリストが継続的に供給されない環境においては、仕様上失効の仕組みが存在することと、運用上有効な失効が可能であることとの間に大きな乖離が存在しています。

#### LLM エージェントの普及と「秘匿による保護」の限界

DTLA の公開仕様書（Informational Version）では楕円曲線のパラメータや DTLA 公開鍵、コンテンツ鍵導出関数（J-AES）の内部演算や定数などが伏せられており、仕様書を読むだけでは実装を完成させることができません。  
**しかし現在では、[ChatGPT](https://chatgpt.com/)（[Codex](https://openai.com/codex/)）や [Muse](https://dev.meta.ai/products/muse-code) をはじめとする高度な LLM やコーディングエージェントが広く一般に普及し、プロトコル解析やバイナリ解析の手法を根本から変えつつあります。**

現代の LLM エージェントは、Android アプリの Java / Kotlin レイヤーを復元する [jadx](https://github.com/skylot/jadx) や、オープンソースのデコンパイラ [Ghidra](https://github.com/NationalSecurityAgency/ghidra) を操作するだけに留まりません。  
近年では、**Ghidra のデコンパイラ基盤を Rust に移植し、angr などの制御フロー構造化手法を取り入れたエージェント向けオープンソースデコンパイラ [Kuna](https://github.com/Noelo-Lab/kuna)** も登場しています。  
Kuna はプロセッサ仕様（SLEIGH）を内蔵した単一バイナリとして CLI から即座に実行でき、巨大なプロジェクトを作成することなく、[商用デコンパイラに匹敵する構造化精度](https://noelo.org/blog/kuna-release/)の C 擬似コードを高速に出力できるため、LLM が関数単位でオフセットや呼び出し規約を特定するタスクに適しています。

前述の構造を踏まえると、クライアントの仕組みを調査・検証する技術的アプローチとして、**以下のような3段階の閉ループ**が考えられます。

1. jadx や Kuna / Ghidra による配信 API の呼び出し経路および該当ネイティブ関数の位置特定
2. Unicorn などの CPU エミュレータによる、難読化された復号処理そのものを書き換えない共有ライブラリの一部分の実行
3. `DeviceCredentials` の署名・公開鍵検証による、出力結果の最終的な数学的正当性の判定

暗号ロジックを完全に再実装したり実機環境を構築したりすることなく、ローカルで成否を白黒判定できるタスクは、自律的に試行錯誤を繰り返す現代の LLM エージェントが最も得意とする領域です。

### まとめ

DTCP-IP を含む家電向けの保護技術は、四半世紀以上にわたり「仕様の詳細を非公開とし、実装を難読化されたバイナリに閉じ込めることで、解析のコストに見合わなくさせる」という前提に長く依存してきました。  
**しかし、誰もが LLM エージェントを利用できる 2026 年現在、汎用 OS 上でソフトウェアのみによって秘密を完全に守り通すという前提はすでに崩壊しています。**

かといって、後からハードウェア鍵保護や実行環境の検証を義務付けようとすれば、クライアントの改修と再配布が必要となり、更新が途絶えたアプリや既存の視聴環境を切り捨てることになります。  
Play Integrity などのモバイル固有の仕組みも存在しますが、PC クライアントや非対応機器には適用できません。

複雑さと秘匿による保護がもはや通用しない一方で、後方互換性の制約から再設計もできないというジレンマは、長年続いてきたクローズドな標準規格の現在地を示しています。

## ライセンス

[MIT License](License.txt)
