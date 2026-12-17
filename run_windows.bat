@echo off
if not exist .venv (py -3.11 -m venv .venv)
call .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if not exist trained_models\crop_model.joblib python -m ml.train_model
python app.py
