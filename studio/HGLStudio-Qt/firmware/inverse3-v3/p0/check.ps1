# Offline only. Run from any directory after installing the documented tools.
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$oldPath = $env:Path
try {
    $env:Path = "$PWD\build\tools\arm\bin;$PWD\build\tools\cmake\data\bin;$PWD\build\tools\bin;$oldPath"
    $python = '..\..\.venv\Scripts\python.exe'
    foreach ($tool in @('g++', 'arm-none-eabi-g++', 'cmake', 'ninja', $python)) {
        Get-Command $tool -ErrorAction Stop | Out-Null
    }
    function Invoke-OfflineStep {
        param([string]$Program, [string[]]$Arguments)
        & $Program @Arguments
        if ($LASTEXITCODE -ne 0) { throw "$Program exited with $LASTEXITCODE" }
    }

    foreach ($name in @('original', 'p0')) {
        $flag = if ($name -eq 'original') { 'OFF' } else { 'ON' }
        Invoke-OfflineStep cmake @('-S', 'firmware', '-B', "build/$name", '-G', 'Ninja',
            '-DCMAKE_BUILD_TYPE=Release', "-DDUMMY_P0_OFFLINE=$flag")
        Invoke-OfflineStep cmake @('--build', "build/$name", '--parallel', '8')
    }
    Invoke-OfflineStep $python @('-E', '-s', '-X', 'utf8', 'p0/reference_probe.py',
        'build/original/Core-STM32F4-fw.bin')
    Invoke-OfflineStep 'g++' @('-std=c++17', '-O2', '-Wall', '-Wextra', '-Werror',
        '-pedantic', '-static', 'p0/test_motion.cpp', '-o', 'build/test-p0.exe')
    Invoke-OfflineStep '.\build\test-p0.exe' @()
    Invoke-OfflineStep $python @('-E', '-s', '-X', 'utf8', 'p0/elf_probe.py',
        'build/p0/Dummy-P0-offline.elf')
} finally {
    $env:Path = $oldPath
    Pop-Location
}
