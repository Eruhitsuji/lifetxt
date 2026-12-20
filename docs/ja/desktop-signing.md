# Desktop の自己署名

Windows の Desktop インストーラーとアプリは自己署名 Authenticode、
macOS のアプリは ad hoc 署名を使用します。署名済みでも Windows の
SmartScreen や macOS の Gatekeeper の警告が表示される場合があります。
Apple の公証は実施しません。standalone 版や同梱 Core の Windows
バイナリは今回の署名対象外です。

## Windows リリース担当者の設定

GitHub リポジトリの Actions secrets に以下を登録します。

- `DESKTOP_SIGNING_PFX` にはパスワード保護された PFX の Base64 を設定します。
- `DESKTOP_SIGNING_PASSWORD` には PFX のパスワードを設定します。

コード署名用途の自己署名証明書を安全な端末で作成し、PFX をエクスポートします。
PowerShell の例を以下に示します。既存の証明書がある場合は再利用してください。

```powershell
$cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject "CN=lifetxt Desktop" -KeyAlgorithm RSA -KeyLength 3072 -HashAlgorithm SHA256 -KeyExportPolicy Exportable -CertStoreLocation Cert:\CurrentUser\My
$password = Read-Host "PFX password" -AsSecureString
$pfx = Join-Path $env:TEMP "lifetxt-signing.pfx"
Export-PfxCertificate -Cert $cert -FilePath $pfx -Password $password | Out-Null
[Convert]::ToBase64String([IO.File]::ReadAllBytes($pfx)) | gh secret set DESKTOP_SIGNING_PFX --repo Eruhitsuji/lifetxt
([System.Net.NetworkCredential]::new("", $password)).Password | gh secret set DESKTOP_SIGNING_PASSWORD --repo Eruhitsuji/lifetxt
```

PFX の暗号化バックアップを安全に保管し、一時 PFX を削除してください。
秘密鍵やパスワードを Git に追加しないでください。証明書の期限切れや漏えい時は
新しい証明書に交換し、公開指紋の変更を周知します。

リリース preflight は秘密情報がない場合や署名検証に失敗した場合に停止します。
CI は信頼されたルートを追加せずにファイルの署名と発行元を検証し、
終了時にランナーへ取り込んだ秘密鍵を削除します。

## 利用者の確認

公式 Releases から取得したインストーラーで以下を実行できます。

```powershell
$sig = Get-AuthenticodeSignature -LiteralPath ".\lifetxt-Desktop-setup.exe"
$sig | Format-List Status, StatusMessage
$sig.SignerCertificate | Format-List Subject, Thumbprint, NotAfter
```

ファイル名は取得したものに置き換えてください。自己署名のため信頼されていない
ルートとして表示される場合があります。指紋は別の信頼できる経路で確認してください。
署名だけで安全性は証明できません。証明書を自動で信頼ストアに追加する処理はありません。
macOS の ad hoc 署名は発行元の本人確認を提供しません。
