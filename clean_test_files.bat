@echo off
REM 清理测试文件脚本
echo 正在清理测试文件...

REM 删除根目录下的测试脚本
if exist test_*.py (
    del /f /q test_*.py
    echo 已删除测试脚本文件
)

REM 删除测试图片
if exist test_*.png (
    del /f /q test_*.png
    echo 已删除测试图片文件
)

REM 清理output目录中的旧测试文件（保留最新的3个文件作为示例）
cd /d "%~dp0output"
powershell -Command "Get-ChildItem multi_process_* | Sort-Object LastWriteTime | Select-Object -SkipLast 3 | Remove-Item -Force" 2>nul

echo 测试文件清理完成！
pause