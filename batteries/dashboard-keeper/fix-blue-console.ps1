$ErrorActionPreference = 'Continue'
# Force classic console host (conhost) instead of Windows Terminal (black shell)
$startup = 'HKCU:\Console\%%Startup'
if (-not (Test-Path $startup)) { New-Item -Path $startup -Force | Out-Null }
Set-ItemProperty -Path $startup -Name 'DelegationConsole' -Value '{B23D10C0-E52E-411E-9D5B-C09FDF709C7D}'
Set-ItemProperty -Path $startup -Name 'DelegationTerminal' -Value '{B23D10C0-E52E-411E-9D5B-C09FDF709C7D}'
"delegation set: $((Get-ItemProperty $startup).DelegationConsole)"

# Classic PowerShell blue for the powershell.exe console (per-app console defaults)
$psKey = 'HKCU:\Console\%SystemRoot%_System32_WindowsPowerShell_v1.0_powershell.exe'
if (-not (Test-Path $psKey)) { New-Item -Path $psKey -Force | Out-Null }
Set-ItemProperty -Path $psKey -Name 'ColorTable01' -Type DWord -Value 0x00562401
Set-ItemProperty -Path $psKey -Name 'ColorTable05' -Type DWord -Value 0x00F0EDEE
Set-ItemProperty -Path $psKey -Name 'ColorTable07' -Type DWord -Value 0x00C0C0C0
Set-ItemProperty -Path $psKey -Name 'ScreenColors' -Type DWord -Value 0x17
Set-ItemProperty -Path $psKey -Name 'PopupColors' -Type DWord -Value 0xF5
"ps console colors set"
