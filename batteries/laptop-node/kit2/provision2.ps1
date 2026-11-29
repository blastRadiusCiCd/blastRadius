# Stage 2 provisioning: virtualization check, core tool installs,
# bus folders, vitals logger. Idempotent; logs to laptop-kit folder.
$ErrorActionPreference = 'Continue'
$kit = Join-Path $env:USERPROFILE 'laptop-kit'
New-Item -ItemType Directory -Force -Path $kit | Out-Null
$log = Join-Path $kit 'stage2-log.txt'
function Log($m) { "$(Get-Date -Format o) $m" | Out-File $log -Append; Write-Host $m }

Log "=== stage 2 start ==="
# NOTE: Win32_Processor.VirtualizationFirmwareEnabled is unreliable on
# this Samsung model (reported False while Task Manager reported
# Enabled). Do not gate on that flag alone. Use multiple sources.
$cpu = Get-CimInstance Win32_Processor
$cs = Get-CimInstance Win32_ComputerSystem
$virtFlags = @(
  [bool]$cpu.VirtualizationFirmwareEnabled,
  [bool]$cpu.VMMonitorModeExtensions,
  [bool]$cs.HypervisorPresent
)
Log "virtualization flags: FirmwareEnabled=$($cpu.VirtualizationFirmwareEnabled) VMMonitor=$($cpu.VMMonitorModeExtensions) HypervisorPresent=$($cs.HypervisorPresent) SLAT=$($cpu.SecondLevelAddressTranslationExtensions)"
if ($virtFlags -notcontains $true) {
  Log "ABORT: no virtualization source reports enabled. Do NOT go to BIOS (this model has no VT-x toggle there). In Windows: enable Virtual Machine Platform, turn OFF Core Isolation / Memory Integrity (Windows Security > Device security > Core isolation), reboot, recheck Task Manager > Performance > CPU > Virtualization, then re-run stage 2."
  exit 1
}
Log "virtualization: ENABLED (at least one reliable source)"

# WSL2 platform features (no distribution yet; distro choice is a later package)
foreach ($f in 'Microsoft-Windows-Subsystem-Linux','VirtualMachinePlatform') {
  $feat = Get-WindowsOptionalFeature -Online -FeatureName $f
  if ($feat.State -ne 'Enabled') {
    Log "enabling feature $f (a reboot may be required before WSL works)"
    Enable-WindowsOptionalFeature -Online -FeatureName $f -All -NoRestart | Out-Null
  } else { Log "feature $f already enabled" }
}

# Core tools via winget (user-scope where possible, silent)
$tools = @(
  @{ id = 'Ollama.Ollama';              name = 'Ollama (local models)' },
  @{ id = 'Rclone.Rclone';              name = 'rclone (parity/transport)' },
  @{ id = 'astral-sh.uv';               name = 'uv (python toolchain)' },
  @{ id = 'LibreHardwareMonitor.LibreHardwareMonitor'; name = 'LibreHardwareMonitor (vitals)' }
)
foreach ($t in $tools) {
  Log "installing $($t.name) [$($t.id)]"
  winget install --id $t.id --exact --silent --accept-package-agreements --accept-source-agreements *>> $log
}

# Bus folders (local, never inside a synced root)
$bus = Join-Path $env:USERPROFILE 'bus'
foreach ($d in 'inbox','doing','outbox','dead') {
  New-Item -ItemType Directory -Force -Path (Join-Path $bus $d) | Out-Null
}
Log "bus folders at $bus"

# Vitals logger: performance counters now; temperature sensors join
# when LibreHardwareMonitor is running (its log is read, never faked).
$vitals = Join-Path $kit 'vitals-log.csv'
if (-not (Test-Path $vitals)) { "time,cpu_pct,ram_used_gb,ram_total_gb" | Out-File $vitals }
Log "vitals log at $vitals (logger loop ships with the claim-loop package)"
Log "=== stage 2 done (reboot if WSL features were just enabled) ==="
