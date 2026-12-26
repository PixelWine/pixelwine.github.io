# 一键生成并发布索引页（自动读取本机已保存的 GitHub 凭据，不输出 token）
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

Write-Output '[1/3] 校验配置并生成中英文索引页...'
python (Join-Path $root 'build_index.py')
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Output '[2/3] 提交改动...'
git -C $root add site-config.json build_index.py index.html zh/index.html README.md
$diff = git -C $root diff --cached --name-only
if ($diff) {
  git -C $root -c user.name=pixelwine -c user.email=nothing567@pixelwine.com.cn commit -q -m "index: update from site-config.json"
} else {
  Write-Output '  没有需要提交的变化。'
}

Write-Output '[3/3] 推送到 GitHub Pages...'
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class CredManSite {
  [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode, EntryPoint = "CredReadW")]
  public static extern bool CredRead(string target, int type, int flags, out IntPtr cred);
  [DllImport("advapi32.dll", SetLastError = true)]
  public static extern void CredFree(IntPtr cred);
}
"@
$ptr = [IntPtr]::Zero
if (-not [CredManSite]::CredRead('git:https://github.com', 1, 0, [ref]$ptr)) {
  Write-Output 'CREDREAD FAILED'
  exit 1
}
try {
  $blobSize = [System.Runtime.InteropServices.Marshal]::ReadInt32($ptr, 32)
  $blobPtr  = [System.Runtime.InteropServices.Marshal]::ReadIntPtr($ptr, 40)
  $userPtr  = [System.Runtime.InteropServices.Marshal]::ReadIntPtr($ptr, 72)
  $user = [System.Runtime.InteropServices.Marshal]::PtrToStringUni($userPtr)
  $token = ''
  if ($blobSize -gt 0 -and $blobPtr -ne [IntPtr]::Zero) {
    $bytes = New-Object byte[] $blobSize
    [System.Runtime.InteropServices.Marshal]::Copy($blobPtr, $bytes, 0, $blobSize)
    $token = [System.Text.Encoding]::Unicode.GetString($bytes).TrimEnd([char]0)
    if (-not $token -or $token -match '[^\u0020-\u007E]') {
      $token = [System.Text.Encoding]::UTF8.GetString($bytes).TrimEnd([char]0)
    }
  }
} finally { [CredManSite]::CredFree($ptr) }
if (-not $token) { Write-Output 'NO TOKEN'; exit 1 }
if ($token.Contains(':')) { $token = $token.Split(':', 2)[1] }

$pushUrl = "https://${user}:${token}@github.com/PixelWine/pixelwine.github.io.git"
$ok = $false
for ($i = 1; $i -le 6 -and -not $ok; $i++) {
  Write-Output "  push attempt $i"
  cmd /c "git -C `"$root`" -c http.sslBackend=openssl -c http.proxy=http://127.0.0.1:7890 push `"$pushUrl`" master 2>&1" | Out-Null
  if ($LASTEXITCODE -eq 0) { $ok = $true } else { Start-Sleep -Seconds 3 }
}
if (-not $ok) { Write-Output 'PUSH FAILED'; exit 1 }
Write-Output 'DONE · 1–2 分钟后刷新 https://pixelwine.github.io/ 与 /zh/ 生效'
