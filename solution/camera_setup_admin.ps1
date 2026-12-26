$ErrorActionPreference = 'Continue'
$log = Join-Path $PSScriptRoot "camera_setup_log.txt"
"=== camera setup $(Get-Date) ===" | Out-File -FilePath $log -Append -Encoding UTF8
try {
    Get-NetAdapter -Name '以太网' | Out-File -FilePath $log -Append -Encoding UTF8
    $alias = '以太网'
    $want = '192.168.1.250'
    $existing = Get-NetIPAddress -InterfaceAlias $alias -AddressFamily IPv4 -ErrorAction SilentlyContinue
    "existing before:" | Out-File -FilePath $log -Append -Encoding UTF8
    $existing | Select-Object IPAddress,PrefixLength,AddressState | Out-File -FilePath $log -Append -Encoding UTF8
    if (-not ($existing | Where-Object { $_.IPAddress -eq $want })) {
        # 关闭 DHCP 并移除 APIPA，配置与相机同网段的静态地址（无网关）
        Set-NetIPInterface -InterfaceAlias $alias -AddressFamily IPv4 -Dhcp Disabled -ErrorAction SilentlyContinue | Out-Null
        Get-NetIPAddress -InterfaceAlias $alias -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -ne $want } | Remove-NetIPAddress -Confirm:$false -ErrorAction SilentlyContinue
        New-NetIPAddress -InterfaceAlias $alias -IPAddress $want -PrefixLength 24 -ErrorAction Stop | Out-File -FilePath $log -Append -Encoding UTF8
        "ADDED $want/24" | Out-File -FilePath $log -Append -Encoding UTF8
    } else {
        "IP $want already present" | Out-File -FilePath $log -Append -Encoding UTF8
    }
    try { Set-NetConnectionProfile -InterfaceAlias $alias -NetworkCategory Private -ErrorAction SilentlyContinue } catch {}
    "after:" | Out-File -FilePath $log -Append -Encoding UTF8
    Get-NetIPAddress -InterfaceAlias $alias -AddressFamily IPv4 -ErrorAction SilentlyContinue | Select-Object IPAddress,PrefixLength,AddressState | Out-File -FilePath $log -Append -Encoding UTF8
    $ping = Test-Connection -ComputerName 192.168.1.253 -Count 2 -ErrorAction SilentlyContinue
    $ping | Select-Object Address,ResponseTime,Status | Out-File -FilePath $log -Append -Encoding UTF8
    "=== DONE OK ===" | Out-File -FilePath $log -Append -Encoding UTF8
} catch {
    "ERROR: $($_.Exception.Message)" | Out-File -FilePath $log -Append -Encoding UTF8
    "=== DONE WITH ERROR ===" | Out-File -FilePath $log -Append -Encoding UTF8
}
