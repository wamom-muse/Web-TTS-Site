# 読み上げ生成サイト（Web-TTS-Site）

テキストから音声を生成して再生・ダウンロードできる読み上げ生成サイト。
自前サーバーの **tts.wamom.f5.si** で公開する前提の単一HTML（`index.html`）です。
仕様書は [`docs/spec.md`](docs/spec.md) を参照してください。

- 文章は文ごとに自動分割（分割後 最大25項目・各項目 最大50文字）して順次生成し、
  同じ文はキャッシュから再利用します（パラメーター／イントネーション微調整はありません）。
- 話者は現在の1話者のみ、表情はAPIの `GET /v1/speakers` から動的取得します。
- サンプル試聴文の既定値は「吾輩は猫である、名前はまだない」です。

## 設定の種類

### 一般ユーザー向け設定（常時表示）

ページ下部の「設定（このブラウザ）」で、誰でも変更できます。

- ブラウザキャッシュ（IndexedDB）の削除と現在の使用量表示
- ブラウザキャッシュ容量上限の変更（MB単位、既定100MB）。
  `localStorage` に保持され、変更時に上限超過分は古い順に削除されます。

### 管理者向け設定（Cloudflare Access ログイン後のみ）

Turnstileサイトキーとサンプル試聴文は、一般ユーザーには表示・変更できません。

- ページ下部の「管理者ログイン」リンクは `/admin` を指します。
  サーバー側では `/admin` にも同じ `index.html` を返し、`/admin` を
  Cloudflare Access で保護してください。ログイン後に戻ると、
  サイトは同一オリジンの `/cdn-cgi/access/get-identity` でログイン状態を判定し、
  取得できた場合のみ管理者パネルを表示します。
- 管理者設定は API の `PUT /v1/admin/config` に保存され、サイト起動時に
  `GET /v1/config` から読み込まれます（どちらもAPI側で実装）。
  エンドポイントが無い場合はHTML内定数の既定値で動作を継続し、
  管理者パネルには保存失敗が表示されます。
- Access未設定のローカル環境では管理者パネルは表示されず、サイト自体は通常通り動きます。

## デプロイ手順（概要）

1. TTS-Bot 側の tts-api をデプロイし、`curl http://127.0.0.1:50033/healthz` を確認する。
   API側の前提: 話者1名固定＋表情は動的取得、Botと共有するサーバーキャッシュ
   （削除はAPI側担当・上限1GB）、Turnstile検証、`GET /v1/config` と
   `PUT /v1/admin/config`。
2. 静的配信は同梱の `tts-site-server.py` を使う
   （`python3 tts-site-server.py <配置先> <ポート> [bindアドレス]`）。
   `/`・`/admin`・`/index.html` で同じ `index.html` を返し、全応答に
   Content-Security-Policy と `X-Content-Type-Options: nosniff` を付ける。
   cloudflared がコンテナ稼働の環境では bind に LAN IP を渡し、
   Tunnel 宛先も LAN IP にする。
3. Cloudflare Tunnel に `tts.wamom.f5.si` を追加し、
   `/v1/*` と `/healthz` → `http://127.0.0.1:50033`（tts-api）、
   それ以外 → 静的ファイル配信へ向ける。
   サイトは tts.wamom.f5.si 上では同一オリジンのAPIを自動で使うためCORSは不要。
   別ドメインでAPIを公開する場合はHTML内 `CONFIG.API_BASE` を変更し、
   API側 `CORS_ORIGINS` に `https://tts.wamom.f5.si` を登録する。
4. Cloudflare Access で次のパスを保護する（管理者本人のみ許可）:
   - `tts.wamom.f5.si/admin`
   - `tts.wamom.f5.si/v1/admin/*`
5. Turnstile のサイトキーは管理者パネルから保存する（またはHTML内
   `CONFIG.TURNSTILE_SITE_KEY` に既定値を設定）。シークレットキーはAPI側環境変数に設定する。
6. Cloudflare側にレート制限ルールを設定する（例: `/v1/synthesize` への
   POST をIPあたり一定数/分で制限）。
7. サンプル文を全表情分ウォームアップし、`X-Cache: HIT` を確認する。

## 注意

- 入力テキストは合成のためサーバーへ送信され、キャッシュ（メタデータ含む）に残ります。
- 公開・デプロイ操作は管理者の承認後に行ってください。
