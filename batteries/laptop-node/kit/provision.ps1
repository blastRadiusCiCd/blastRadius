# Laptop provisioning - stage 1: inventory + installers present check.
# Deliberately NON-destructive: installs nothing until the package
# manifest lands in stage 2. Writes a machine inventory the conductor
# reads back over the tailnet / synced folder.
$ErrorActionPreference = 'Continue'
$kit = Join-Path $env:USERPROFILE 'laptop-kit'
New-Item -ItemType Directory -Force -Path $kit | Out-Null
$inv = Join-Path $kit 'inventory.txt'
"=== laptop inventory $(Get-Date -Format o) ===" | Out-File $inv
Get-ComputerInfo -Property CsName, WindowsProductName, WindowsVersion, OsBuildNumber, CsTotalPhysicalMemory, CsProcessors |
  Out-String | Out-File $inv -Append
"--- virtualization ---" | Out-File $inv -Append
(Get-CimInstance Win32_Processor | Select-Object Name, VirtualizationFirmwareEnabled, SecondLevelAddressTranslationExtensions) |
  Out-String | Out-File $inv -Append
"--- features ---" | Out-File $inv -Append
Get-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V-All, Microsoft-Windows-Subsystem-Linux, VirtualMachinePlatform |
  Select-Object FeatureName, State | Out-String | Out-File $inv -Append
"--- gpu ---" | Out-File $inv -Append
Get-CimInstance Win32_VideoController | Select-Object Name, AdapterRAM, DriverVersion | Out-String | Out-File $inv -Append
"--- disks ---" | Out-File $inv -Append
Get-PSDrive -PSProvider FileSystem | Select-Object Name, Used, Free | Out-String | Out-File $inv -Append
"--- tailscale ---" | Out-File $inv -Append
(Get-Command tailscale -ErrorAction SilentlyContinue) | Out-String | Out-File $inv -Append
"inventory written: $inv"
