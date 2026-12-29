param(
    [string]$DataDir = "",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$PromptsSrc = Join-Path $Root "prompts"
$SwitchesFile = Join-Path $Root "settings.prompt-overrides.json"

function Find-DataDir {
    if ($DataDir -ne "") {
        $resolved = [System.IO.Path]::GetFullPath($DataDir)
        if (-not (Test-Path -LiteralPath $resolved -PathType Container)) {
            throw "Data directory does not exist: $resolved"
        }
        return $resolved
    }

    $candidates = New-Object System.Collections.Generic.List[string]
    if ($env:LH_DATA_DIR) { $candidates.Add($env:LH_DATA_DIR) }
    $candidates.Add((Join-Path $HOME "Applications/LearnHarness/shared/data"))
    if ($env:APPDATA) { $candidates.Add((Join-Path $env:APPDATA "LearnHarness/data")) }
    $candidates.Add((Join-Path $HOME "Library/Application Support/LearnHarness/data"))
    $candidates.Add((Join-Path $HOME ".config/LearnHarness/data"))
    $candidates.Add((Join-Path (Get-Location) "data"))

    $existing = @()
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate -PathType Container) {
            $existing += (Resolve-Path -LiteralPath $candidate).Path
        }
    }
    if ($existing.Count -eq 0) {
        $searched = ($candidates | ForEach-Object { "  - $_" }) -join "`n"
        throw "Could not find a LearnHarness data directory. Launch LearnHarness once or pass -DataDir PATH.`nSearched:`n$searched"
    }
    foreach ($path in $existing) {
        if (Test-Path -LiteralPath (Join-Path $path "settings.json") -PathType Leaf) {
            return $path
        }
    }
    return $existing[0]
}

$resolvedDataDir = Find-DataDir
$switches = Get-Content -LiteralPath $SwitchesFile -Raw | ConvertFrom-Json
$promptSwitches = $switches.agent.prompts
$promptFiles = Get-ChildItem -LiteralPath $PromptsSrc -Recurse -File -Filter "*.md"
$settingsPath = Join-Path $resolvedDataDir "settings.json"
$promptsDest = Join-Path $resolvedDataDir "prompts"

Write-Host "LearnHarness data directory: $resolvedDataDir"
Write-Host "Prompt files to install:     $($promptFiles.Count)"
Write-Host "Prompt switches to enable:   $(@($promptSwitches.PSObject.Properties).Count)"

if ($DryRun) {
    Write-Host "`nDry run: no files were changed."
    exit 0
}

$stamp = [DateTime]::UtcNow.ToString("yyyyMMddTHHmmssZ")
if (Test-Path -LiteralPath $promptsDest -PathType Container) {
    $promptsBackup = "$promptsDest.before-prompt-overrides-$stamp.backup"
    Copy-Item -LiteralPath $promptsDest -Destination $promptsBackup -Recurse
    Write-Host "Backed up existing prompts:  $promptsBackup"
}

New-Item -ItemType Directory -Path $promptsDest -Force | Out-Null
Get-ChildItem -LiteralPath $PromptsSrc -Recurse -File | ForEach-Object {
    $relative = $_.FullName.Substring($PromptsSrc.Length).TrimStart('\', '/')
    $destination = Join-Path $promptsDest $relative
    $parent = Split-Path -Parent $destination
    if (-not (Test-Path -LiteralPath $parent -PathType Container)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    Copy-Item -LiteralPath $_.FullName -Destination $destination -Force
}
Write-Host "Copied prompt files to:      $promptsDest"

if (Test-Path -LiteralPath $settingsPath -PathType Leaf) {
    $settingsBackup = "$settingsPath.before-prompt-overrides-$stamp.bak"
    Copy-Item -LiteralPath $settingsPath -Destination $settingsBackup -Force
    Write-Host "Backed up settings.json:     $settingsBackup"
    $settings = Get-Content -LiteralPath $settingsPath -Raw | ConvertFrom-Json
} else {
    $settings = [pscustomobject]@{ version = 1 }
}

if (-not $settings.PSObject.Properties["agent"]) {
    $settings | Add-Member -NotePropertyName "agent" -NotePropertyValue ([pscustomobject]@{})
}
if (-not $settings.agent.PSObject.Properties["prompts"]) {
    $settings.agent | Add-Member -NotePropertyName "prompts" -NotePropertyValue ([pscustomobject]@{})
}

foreach ($property in $promptSwitches.PSObject.Properties) {
    if ($settings.agent.prompts.PSObject.Properties[$property.Name]) {
        $settings.agent.prompts.($property.Name) = $property.Value
    } else {
        $settings.agent.prompts | Add-Member -NotePropertyName $property.Name -NotePropertyValue $property.Value
    }
}

$json = $settings | ConvertTo-Json -Depth 100
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($settingsPath, $json, $utf8NoBom)
Write-Host "Updated settings switches:   $settingsPath"
Write-Host "`nDone. Restart LearnHarness if it is currently running."
