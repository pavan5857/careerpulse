@echo off
echo Installing CareerPulse Dependencies...
pip install -r requirements.txt

echo.
echo Starting CareerPulse Application...
python app.py

pause