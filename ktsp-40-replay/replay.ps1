param([Parameter(Mandatory=$true)][string]$Networks)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath $Networks).Path
Push-Location $PSScriptRoot
try {
    dotnet build -c Release -m:1 --disable-build-servers
    if($LASTEXITCODE -ne 0){throw 'build failed'}
    foreach($n in 81,161) {
        $raw=Join-Path $root "asteroids_40_$n.ektsp"
        foreach($mode in 'prove','plant') {
            dotnet bin/Release/net8.0/Audit.dll $n $raw "inputs/$n.sol" "inputs/$n.bin" $mode
            if($LASTEXITCODE -ne 0){throw "$n $mode failed"}
        }
    }
    dotnet build -c Tiny -m:1 --disable-build-servers -p:DefineConstants=TINY -p:StartupObject=Tiny
    if($LASTEXITCODE -ne 0){throw 'test build failed'}
    dotnet bin/Tiny/net8.0/Audit.dll
    if($LASTEXITCODE -ne 0){throw 'test failed'}
} finally { Pop-Location }
