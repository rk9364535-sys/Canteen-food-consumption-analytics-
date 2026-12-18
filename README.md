# Canteen Food Consumption Analytics

A Streamlit + Python canteen sales, consumption and food wastage analytics application.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Demo login

- Username: `admin`
- Password: `canteen123`

Change these before using the application beyond a classroom demo. You can set Streamlit secrets:

```toml
ADMIN_USERNAME = "your-admin"
ADMIN_PASSWORD = "a-long-unique-password"
```

Save the above in `.streamlit/secrets.toml` (do not commit this file).

## Data

The app seeds 20 sample menu items, 30 days of order/sales activity and wastage records on first launch. Demo and Live records are stored separately in SQLite.

The SQLite database is created at `data/canteen.db`. This is suitable for local use. Streamlit Community Cloud local storage is not guaranteed to be persistent across rebuilds/redeployments. For a multi-user production deployment, connect a managed PostgreSQL database such as Supabase and adapt the database layer.

## Notes

This is an academic starter implementation. Review and test business rules before using it for real transactions. The demo data is illustrative, not actual canteen records.
