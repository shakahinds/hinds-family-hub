fastapi
├── main.py              # App entry point, routes
├── models.py            # Pydantic request/response models
├── database.py          # SQLite connection & schema setup
├── config.json          # App config (PIN hash, vacation dates, etc.)
├── requirements.txt     # Dependencies
├── tests/
│   ├── __init__.py
│   ├── test_api.py      # API endpoint tests
│   └── test_auth.py     # PIN auth tests
└── .gitignore
