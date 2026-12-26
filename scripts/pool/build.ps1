$env:PATH = "C:\data\N64\external\msys\msys64\ucrt64\bin;" + $env:PATH
$s = "C:\data\N64\scripts\pool"; $o = "C:\data\N64\external\pool"
foreach ($t in $args) {
  if ($t -eq "api") { clang++ -O3 -march=native -std=c++20 -shared -static -o "$o\pool_rsp.dll" "$s\api.cpp" }
  else { clang++ -O3 -march=native -std=c++20 -static -o "$o\$t.exe" "$s\$t.cpp" }
  "built $t $LASTEXITCODE"
}
