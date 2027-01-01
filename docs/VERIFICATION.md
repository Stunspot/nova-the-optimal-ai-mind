# Check Nova Free 7.1.1 before use

Keep the original ZIP. If the distributor supplies a separate SHA-256 digest, compare it with the ZIP before extraction. The bundled `SHA256SUMS.txt` describes the files inside the ZIP. It cannot authenticate the source of the download.

Extract into a new folder, including hidden files. Open [START-HERE.md](../START-HERE.md) there. Check that `plugin.json`, `.codex-plugin/plugin.json` and `.claude-plugin/plugin.json` agree on `nova-the-optimal-ai` and version `7.1.1`. The local marketplace points to `./`. Compare `LOADOUT-MANIFEST.json` with the 28 skill folders.

## Check the extracted files

From that folder, run `sha256sum -c SHA256SUMS.txt` where GNU sha256sum is available. In PowerShell, use the following read-only check on a fresh extraction.

```powershell
$root = (Get-Location).Path
$checked = 0
foreach ($line in Get-Content -LiteralPath 'SHA256SUMS.txt' -Encoding UTF8) {
    if ($line -notmatch '^([0-9a-f]{64})  (.+)$') { throw 'Invalid checksum entry' }
    $expected = $Matches[1]
    $file = [IO.Path]::GetFullPath((Join-Path $root $Matches[2]))
    if (-not $file.StartsWith(($root + [IO.Path]::DirectorySeparatorChar), [StringComparison]::Ordinal)) { throw 'Unexpected path' }
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256 -ErrorAction Stop).Hash -ne $expected) { throw "Mismatch in $file" }
    $checked++
}
if ($checked -eq 0) { throw 'Empty checksum list' }
"Checked $checked files"
```

If anything fails, keep the archive and the exact diagnostic. Stop before installation and ask for a clean copy. The checks above cover listed files. To check the local site too, run `python -B -X utf8 docs/check_site.py`.

## After installation

Start a fresh conversation and confirm that the host enabled the intended version. Try a small real task. If you use an estate, verify its location and find a known item before trusting an upgrade. [Troubleshooting](TROUBLESHOOTING.md) separates file, host and data problems.

Maintainers should also compare the entire extracted inventory with the accepted sources, test the first wake and an additive upgrade on disposable copies, and retain the independent review. Only a live host can demonstrate discovery, permissions and invocation.
