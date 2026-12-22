$ErrorActionPreference='Stop'
$root=Join-Path $PSScriptRoot '../../Dummy资料/1.Dummy V2任同学整理/2.Firmware'
foreach($size in 35,42){
    $dir=Join-Path $root "dummy-${size}motor-fw/Ctrl/Motor"
    $exe=Join-Path $PSScriptRoot "model$size.exe"
    g++ -std=c++17 -O2 "-I$dir" "$dir/motion_planner.cpp" "$PSScriptRoot/planner_test.cpp" -o $exe
    if($LASTEXITCODE){throw "Compile failed: $size"}
    & $exe | Tee-Object -FilePath "$PSScriptRoot/model$size.csv"
    if($LASTEXITCODE){throw "Review simulation result: $size"}
}
