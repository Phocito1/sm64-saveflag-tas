# Builds the offline tools of the sound sample study into external/smp (untracked).
$env:PATH = "C:\data\N64\external\msys\msys64\ucrt64\bin;" + $env:PATH
$s = "C:\data\N64\scripts\smp"; $o = "C:\data\N64\external\smp"
New-Item -ItemType Directory -Force $o | Out-Null
foreach ($t in $args) {
  if ($t -eq "api") { clang++ -O3 -march=native -std=c++20 -shared -static -o "$o\smp_rsp.dll" "$s\api.cpp" }
  else { clang++ -O3 -march=native -std=c++20 -static -o "$o\$t.exe" "$s\$t.cpp" }
  "built $t $LASTEXITCODE"
}
