param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("Initialize", "Verify", "Cleanup")]
    [string]$Mode,
    [string[]]$Paths
)
$ErrorActionPreference = "Stop"
if ($Mode -eq "Initialize") {
    if (-not $env:DESKTOP_SIGNING_PFX -or -not $env:DESKTOP_SIGNING_PASSWORD) {
        throw "Desktop signing PFX and password secrets are required."
    }
    $pfx = Join-Path $env:RUNNER_TEMP ("lifetxt-" + [guid]::NewGuid() + ".pfx")
    try {
        [IO.File]::WriteAllBytes($pfx, [Convert]::FromBase64String($env:DESKTOP_SIGNING_PFX))
        $password = ConvertTo-SecureString $env:DESKTOP_SIGNING_PASSWORD -AsPlainText -Force
        Write-Host "Importing signing certificate"
        $cert = Import-PfxCertificate -FilePath $pfx -CertStoreLocation Cert:\CurrentUser\My -Password $password
        if (@($cert).Count -eq 1) {
            "DESKTOP_SIGNING_THUMBPRINT=$($cert.Thumbprint)" >> $env:GITHUB_ENV
        }
        if (@($cert).Count -ne 1 -or -not $cert.HasPrivateKey) {
            throw "PFX must contain exactly one signing certificate with a private key."
        }
        Write-Host "Validating code signing certificate"
        $extension = $cert.Extensions | Where-Object { $_.Oid.Value -eq "2.5.29.37" }
        $eku = @()
        if ($extension) {
            $usage = [Security.Cryptography.X509Certificates.X509EnhancedKeyUsageExtension]::new($extension, $extension.Critical)
            $eku = @($usage.EnhancedKeyUsages | ForEach-Object { $_.Value })
        }
        if ($eku -notcontains "1.3.6.1.5.5.7.3.3" -or
            $cert.NotBefore -gt (Get-Date) -or $cert.NotAfter -le (Get-Date)) {
            throw "PFX must contain a currently valid code signing certificate."
        }
        if ($cert.Subject -ne $cert.Issuer) { throw "Expected a self-signed certificate." }
        # Use certutil's force option to avoid the interactive root trust prompt.
        # This store exists only on the disposable GitHub-hosted runner.
        $publicCert = Join-Path $env:RUNNER_TEMP ("lifetxt-" + [guid]::NewGuid() + ".cer")
        try {
            [IO.File]::WriteAllBytes($publicCert, $cert.RawData)
            Write-Host "Adding temporary runner trust"
            & certutil.exe -f -user -addstore Root $publicCert | Out-Null
            if ($LASTEXITCODE -ne 0) { throw "Could not trust test certificate on runner." }
            Write-Host "Temporary runner trust configured"
        } finally {
            if (Test-Path $publicCert) { Remove-Item -Force $publicCert }
        }
    } finally {
        if (Test-Path $pfx) { Remove-Item -Force $pfx }
    }
} elseif ($Mode -eq "Verify") {
    if ($env:DESKTOP_SIGNING_THUMBPRINT -notmatch '^[0-9A-Fa-f]{40}$' -or -not $Paths) {
        throw "Expected signing thumbprint and files."
    }
    foreach ($path in $Paths) {
        $signature = Get-AuthenticodeSignature -LiteralPath $path
        if ($signature.Status -ne "Valid" -or
            $signature.SignerCertificate.Thumbprint -ne $env:DESKTOP_SIGNING_THUMBPRINT) {
            throw "Authenticode verification failed for $path ($($signature.Status))."
        }
    }
} else {
    if ($env:DESKTOP_SIGNING_THUMBPRINT -match '^[0-9A-Fa-f]{40}$') {
        $thumb = $env:DESKTOP_SIGNING_THUMBPRINT
        $rootPath = "Cert:\CurrentUser\Root\$thumb"
        $myPath = "Cert:\CurrentUser\My\$thumb"
        if (Test-Path $rootPath) { Remove-Item $rootPath -Force }
        if (Test-Path $myPath) { Remove-Item $myPath -DeleteKey -Force }
    }
}
