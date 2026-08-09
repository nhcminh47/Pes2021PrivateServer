[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, ParameterSetName = "Install")]
    [ValidatePattern('^100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.(\d{1,3})\.(\d{1,3})$')]
    [string]$ServerIp,
    [Parameter(Mandatory = $true, ParameterSetName = "Rollback")]
    [switch]$Rollback
)

$ErrorActionPreference = "Stop"
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Run PowerShell as Administrator before changing the hosts file."
}

$hostsPath = Join-Path $env:SystemRoot "System32\drivers\etc\hosts"
$begin = "# BEGIN PES2021-TAILSCALE"
$end = "# END PES2021-TAILSCALE"
$hostnames = @(
    "pes21-x64-gate.cs.konami.net",
    "pes21-x64-stun.cs.konami.net",
    "pes21-pc.konamionline.com"
)

$current = Get-Content -LiteralPath $hostsPath
$filtered = [System.Collections.Generic.List[string]]::new()
$inside = $false
foreach ($line in $current) {
    if ($line -eq $begin) { $inside = $true; continue }
    if ($line -eq $end) { $inside = $false; continue }
    if (-not $inside) { $filtered.Add($line) }
}

if (-not $Rollback) {
    $filtered.Add($begin)
    foreach ($hostname in $hostnames) { $filtered.Add("$ServerIp`t$hostname") }
    $filtered.Add($end)
}

$written = $false
for ($attempt = 1; $attempt -le 5; $attempt++) {
    try {
        [System.IO.File]::WriteAllLines($hostsPath, $filtered, [System.Text.Encoding]::ASCII)
        $written = $true
        break
    }
    catch [System.IO.IOException] {
        if ($attempt -eq 5) { throw }
        Write-Warning "The hosts file is locked; retrying ($attempt/5)..."
        Start-Sleep -Milliseconds 750
    }
}

if (-not $written) { throw "The hosts file could not be written." }

$saved = Get-Content -LiteralPath $hostsPath
if ($Rollback) {
    if ($saved -contains $begin -or $saved -contains $end) {
        throw "Rollback verification failed: the managed hosts block is still present."
    }
}
else {
    foreach ($hostname in $hostnames) {
        if ($saved -notcontains "$ServerIp`t$hostname") {
            throw "Write verification failed for $hostname."
        }
    }
}

Clear-DnsClientCache
if ($Rollback) { Write-Host "PES2021 hosts override removed and verified." }
else { Write-Host "PES2021 hostnames now point to $ServerIp (verified). Run with -Rollback to undo." }
