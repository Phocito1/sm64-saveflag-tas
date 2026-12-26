$env:PATH="C:\data\N64\runs\sp_review\bh\dll;"+$env:PATH
$r='C:\data\N64\runs\xr_review'; $x='C:\data\N64\runs\sp_review\bh\sp_bh.exe'
foreach($q in @('ac2','Interpreter'),@('ac2','Recompiler'),@('ac1','Interpreter'),@('xh1','Interpreter'),@('xh1','Recompiler'),@('ac1','Recompiler')) { & $x "$r\lists\$($q[0]).json" $q[1] "$r\bh\$($q[0]).$($q[1]).log" 5000 | Out-File "$r\bh\$($q[0]).$($q[1]).out" -Encoding ascii }

