[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, ParameterSetName = "Install")]
    [ValidatePattern('^100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.(\d{1,3})\.(\d{1,3})$')]
    [string]$ServerIp,
    [Parameter(Mandatory = $true, ParameterSetName = "Rollback")]
    [switch]$Rollback
)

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

Set-Content -LiteralPath $hostsPath -Value $filtered -Encoding ascii
Clear-DnsClientCache
if ($Rollback) { Write-Host "PES2021 hosts override removed." }
else { Write-Host "PES2021 hostnames now point to $ServerIp. Run with -Rollback to undo." }
