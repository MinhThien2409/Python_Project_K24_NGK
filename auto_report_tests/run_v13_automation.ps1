# Chay lai bo kiem thu tu dong cua bao cao v13.
# Yeu cau: ung dung Flask dang chay tai http://localhost:5000 va MySQL pobbydb da nap seed.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-NetConnection -ComputerName 127.0.0.1 -Port 5000 -InformationLevel Quiet)) {
    throw "Khong ket noi duoc http://localhost:5000. Hay chay app.py truoc."
}

Write-Host "=== Postman / newman: CN-10 Danh muc (GET/POST/PUT/DELETE) ==="
New-Item -ItemType Directory -Force "auto_report_tests\postman_out" | Out-Null
npx --yes newman run "postman\collections\Pobby_V13_CN10.postman_collection.json" `
    -e "postman\environments\Pobby_V13.postman_environment.json" `
    --reporters cli,json --reporter-json-export "auto_report_tests\postman_out\cn10_result.json"

Write-Host "=== Selenium IDE: CN-15 Gio hang ==="
New-Item -ItemType Directory -Force "auto_report_tests\selenium_out" | Out-Null
npx --yes selenium-side-runner -c "browserName=chrome" `
    --output-directory "auto_report_tests\selenium_out" `
    "tests\selenium\pobby_cn15_gio_hang.side"

Write-Host "=== Xong. Ket qua JSON nam trong auto_report_tests\postman_out va selenium_out ==="
