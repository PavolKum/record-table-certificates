$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
g++ -std=c++20 -O3 census.cpp -o census.exe
if($LASTEXITCODE){throw 'build failed'}
$start=1
foreach($stop in 230773,365590,440000,500000){
    ./census.exe $start $stop gate
    if($LASTEXITCODE){throw "Stopped in interval ending $stop"}
    $start=$stop+1
}
python -B audit.py
if($LASTEXITCODE){throw 'Census audit failed'}
python -B replay_limits.py
if($LASTEXITCODE){throw 'Challenge audit failed'}
