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

    } finally {
        if (Test-Path $pfx) { Remove-Item -Force $pfx }
    }
} elseif ($Mode -eq "Verify") {
    if ($env:DESKTOP_SIGNING_THUMBPRINT -notmatch '^[0-9A-Fa-f]{40}$' -or -not $Paths) {
        throw "Expected signing thumbprint and files."
    }
    if (-not ("LifetxtTrust" -as [type])) {
        Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class LifetxtTrust {
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct FileInfo {
        public uint size;
        [MarshalAs(UnmanagedType.LPWStr)] public string path;
        public IntPtr file;
        public IntPtr subject;
    }
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct TrustData {
        public uint size;
        public IntPtr policy, sip;
        public uint ui, revocation, choice;
        public IntPtr file;
        public uint state;
        public IntPtr stateData, url;
        public uint flags, context;
        public IntPtr signatureSettings;
    }
    [DllImport("wintrust.dll", ExactSpelling = true, CharSet = CharSet.Unicode)]
    static extern int WinVerifyTrust(IntPtr hwnd, ref Guid action, ref TrustData data);
    public static int Verify(string path) {
        var file = new FileInfo { size = (uint)Marshal.SizeOf(typeof(FileInfo)), path = path };
        IntPtr ptr = Marshal.AllocHGlobal(Marshal.SizeOf(typeof(FileInfo)));
        try {
            Marshal.StructureToPtr(file, ptr, false);
            var data = new TrustData {
                size = (uint)Marshal.SizeOf(typeof(TrustData)),
                ui = 2, revocation = 0, choice = 1, file = ptr,
                flags = 0x1000 | 0x10
            };
            var action = new Guid("00AAC56B-CD44-11d0-8CC2-00C04FC295EE");
            return WinVerifyTrust(IntPtr.Zero, ref action, ref data);
        } finally {
            Marshal.DestroyStructure(ptr, typeof(FileInfo));
            Marshal.FreeHGlobal(ptr);
        }
    }
}
'@
    }
    foreach ($path in $Paths) {
        $result = [LifetxtTrust]::Verify($path)
        # An untrusted root is expected for this self-signed certificate.
        # All other trust failures, including bad file digests, are rejected.
        if ($result -ne 0 -and $result -ne -2146762487) {
            throw "Authenticode verification failed for $path (WinVerifyTrust $result)."
        }
        $signature = Get-AuthenticodeSignature -LiteralPath $path
        if (-not $signature.SignerCertificate -or
            $signature.SignerCertificate.Thumbprint -ne $env:DESKTOP_SIGNING_THUMBPRINT) {
            throw "Authenticode signer mismatch for $path."
        }
    }
} else {
    if ($env:DESKTOP_SIGNING_THUMBPRINT -match '^[0-9A-Fa-f]{40}$') {
        $thumb = $env:DESKTOP_SIGNING_THUMBPRINT
        $myPath = "Cert:\CurrentUser\My\$thumb"
        if (Test-Path $myPath) { Remove-Item $myPath -DeleteKey -Force }
    }
}
