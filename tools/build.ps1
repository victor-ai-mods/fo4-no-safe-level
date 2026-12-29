# Полная сборка: полосы урона, NoSafeLevel.esp, MCM, скрипты; -Test — ещё тестовый плагин и его скрипты.
#   pwsh -File tools\build.ps1 [-Test]
param([switch]$Test)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$game = if ($env:FO4_PATH) { $env:FO4_PATH } else { 'D:\Games\Fallout 4' }
$f4se = Join-Path (Split-Path $root) 'fo4-explosives-cycler\build\f4se\Source'
$env:PYTHONIOENCODING = 'utf-8'

function Invoke-Step($what, [scriptblock]$action) {
    $out = & $action 2>&1
    if ($LASTEXITCODE -ne 0) { $out | Out-Host; throw "не собрано: $what" }
    "$what — готово"
}

Push-Location $root
try {
    Invoke-Step 'полосы' { python tools\bands.py }
    Invoke-Step 'NoSafeLevel.esp' { python tools\gen_esp.py }
    Invoke-Step 'MCM' { python tools\gen_mcm.py }
    $scripts = @('NSL:Main')
    if ($Test) {
        Invoke-Step 'NoSafeLevel_Test.esp' { python tools\gen_test_esp.py }
        $scripts += 'NSL:EnemyTest'
    }
    $import = "$root\papyrus;$f4se;$game\Data\Scripts\Source\User;$game\Data\Scripts\Source\Base"
    foreach ($s in $scripts) {
        Invoke-Step $s { & "$game\Papyrus Compiler\PapyrusCompiler.exe" $s "-i=$import" "-o=$root\build\scripts" '-f=Institute_Papyrus_Flags.flg' }
    }
}
finally { Pop-Location }
