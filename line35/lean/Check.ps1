param([string]$Compiler='lean')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$env:LEAN_PATH=$PSScriptRoot
$version=& $Compiler --version
if($LASTEXITCODE -or $version -notmatch 'version 4\.24\.0,'){throw 'Use Lean 4.24.0'}
Write-Output $version
foreach($name in 'Tape','Theorems','Raw','Challenge','Controls'){
    $result=& $Compiler -j1 -s 65536 -o "$name.olean" "$name.lean" 2>&1
    Write-Output $result
    if($LASTEXITCODE -or ($result -match 'sorryAx|warning:|error:|native_decide')){throw "Failed $name"}
    Write-Output "checked $name"
}
