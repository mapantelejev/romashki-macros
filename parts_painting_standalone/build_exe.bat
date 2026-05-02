@echo off
REM Скрипт сборки executable файла для Parts Painting
REM Требует установленного Python и PyInstaller

echo ========================================
echo Сборка Parts Painting в EXE файл
echo ========================================
echo.

REM Проверяем наличие Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Python не найден! Установите Python 3.8+
    pause
    exit /b 1
)

echo [1/4] Установка зависимостей...
pip install -r requirements.txt
if errorlevel 1 (
    echo ОШИБКА: Не удалось установить зависимости
    pause
    exit /b 1
)

echo.
echo [2/4] Проверка файлов проекта...
if not exist main.py (
    echo ОШИБКА: Файл main.py не найден!
    pause
    exit /b 1
)

if not exist core_lite.py (
    echo ОШИБКА: Файл core_lite.py не найден!
    pause
    exit /b 1
)

if not exist config_lite.py (
    echo ОШИБКА: Файл config_lite.py не найден!
    pause
    exit /b 1
)

if not exist widgets_lite.py (
    echo ОШИБКА: Файл widgets_lite.py не найден!
    pause
    exit /b 1
)

echo Все файлы найдены.

echo.
echo [3/4] Запуск PyInstaller...
REM Очищаем предыдущие сборки
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

REM Сборка с помощью PyInstaller
pyinstaller --onefile ^
    --name "parts_painting" ^
    --windowed ^
    --icon=NONE ^
    --add-data "core_lite.py;." ^
    --add-data "config_lite.py;." ^
    --add-data "widgets_lite.py;." ^
    --add-data "resources_lite.py;." ^
    --hidden-import=PyQt5 ^
    --hidden-import=win32com.client ^
    --hidden-import=pythoncom ^
    main.py

if errorlevel 1 (
    echo.
    echo ОШИБКА: Сборка не удалась!
    echo Проверьте сообщения выше.
    pause
    exit /b 1
)

echo.
echo [4/4] Завершение...
echo.
echo ========================================
echo Сборка успешно завершена!
echo ========================================
echo.
echo Executable файл находится в папке:
echo %CD%\dist\parts_painting.exe
echo.
echo Для запуска программы:
echo 1. Убедитесь, что Kompas-3D запущен
echo 2. Дважды кликните на parts_painting.exe
echo.
pause
