@echo off
echo 正在清理测试文件...

REM 删除测试脚本
if exist "test_*.py" del "test_*.py"
if exist "demo_*.py" del "demo_*.py"
if exist "*_test.py" del "*_test.py"
if exist "efficiency_test.py" del "efficiency_test.py"
if exist "real_performance_test.py" del "real_performance_test.py"
if exist "start_app.py" del "start_app.py"

REM 删除测试图片
if exist "demo_*.png" del "demo_*.png"
if exist "test_*.png" del "test_*.png"
if exist "performance_*.png" del "performance_*.png"

REM 删除测试数据文件
if exist "*.txt" del "*.txt"
if exist "test_*.json" del "test_*.json"

echo 测试文件清理完成！
echo.
echo 保留的重要文件:
echo - src/ (源代码目录)
echo - config.ini (配置文件)
echo - requirements.txt (依赖文件)
echo - README.md (说明文档)
echo - *.md (指南文档)
echo - start.bat (启动脚本)
echo - clean_test_files.bat (清理脚本)
echo.
pause