@echo off

cd /d "C:\Users\Felipe Barboza\Documents\PROJETOS\RealTime"

if not exist logs mkdir logs

echo ====================================== >> logs\etl.log
echo Inicio do ETL: %date% %time% >> logs\etl.log

".venv\Scripts\python.exe" "src\4-etl_postgres\etl.py" >> logs\etl.log 2>&1

echo Codigo de retorno: %ERRORLEVEL% >> logs\etl.log
echo Fim do ETL: %date% %time% >> logs\etl.log
echo ====================================== >> logs\etl.log
