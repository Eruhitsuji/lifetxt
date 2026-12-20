# Desktop self-signing

Windows Desktop installers and the app use self-signed Authenticode. macOS
apps use ad hoc signing without Apple notarization. SmartScreen and Gatekeeper
warnings may still appear. The standalone distribution and the bundled Windows
Core executable remain outside this signing scope.

## Release operator setup

Configure these GitHub Actions repository secrets.

- `DESKTOP_SIGNING_PFX` contains a Base64-encoded password-protected PFX.
- `DESKTOP_SIGNING_PASSWORD` contains its password.

Create a code-signing certificate on a secure Windows computer and export it.
Reuse the same certificate for subsequent releases. For example, in PowerShell

```powershell
$cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject "CN=lifetxt Desktop" -KeyAlgorithm RSA -KeyLength 3072 -HashAlgorithm SHA256 -KeyExportPolicy Exportable -CertStoreLocation Cert:\CurrentUser\My
$password = Read-Host "PFX password" -AsSecureString
$pfx = Join-Path $env:TEMP "lifetxt-signing.pfx"
Export-PfxCertificate -Cert $cert -FilePath $pfx -Password $password | Out-Null
[Convert]::ToBase64String([IO.File]::ReadAllBytes($pfx)) | gh secret set DESKTOP_SIGNING_PFX --repo Eruhitsuji/lifetxt
([System.Net.NetworkCredential]::new("", $password)).Password | gh secret set DESKTOP_SIGNING_PASSWORD --repo Eruhitsuji/lifetxt
```

Keep an encrypted backup in secure storage and delete the temporary PFX.
Never commit private keys or passwords. Rotate the certificate on expiry or
compromise and communicate the new public fingerprint. Preflight stops if
secrets are missing or verification fails. The disposable runner checks the Authenticode file digest and signer
without adding a trusted root, and removes its imported private key at the end.

## User verification

Use the downloaded installer filename in this command.

```powershell
$sig = Get-AuthenticodeSignature -LiteralPath ".\lifetxt-Desktop-setup.exe"
$sig | Format-List Status, StatusMessage
$sig.SignerCertificate | Format-List Subject, Thumbprint, NotAfter
```

A self-signed certificate may be reported as untrusted. Verify its fingerprint
through a separate trusted channel. A signature alone does not establish safety.
The installer does not automatically add certificates to trust stores. macOS
ad hoc signing does not establish publisher identity.
