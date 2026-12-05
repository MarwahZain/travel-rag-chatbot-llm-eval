```python3.12 -m venv .venv```
```source .venv/bin/activate```
```python --version``` prints ```3.12.x```

```pip install -r requirements.txt```

```git check-ignore .env .venv/```
```git add .```

```git checkout main && git pull && git checkout -b feat/m1-rag-chatbot```

```
source .venv/bin/activate
python src/rag_bot.py
```