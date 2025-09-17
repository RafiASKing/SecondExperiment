# HSR Stellar Warp Simulator

A local web app that simulates Honkai: Star Rail gacha (Stellar Warp). Built with Flask + HTML/CSS/JS. No database required — uses JSON and browser localStorage.

## Quick Start

1. Create a Python virtual environment and install Flask.
2. Run the server and open the app.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install Flask
python app.py
```

Then open http://127.0.0.1:5000/ in your browser.

## Project Structure

- `app.py`: Flask server and /warp API
- `gacha_data.json`: Banner and pool data
- `templates/index.html`: UI shell
- `static/`: CSS, JS, and images

## Notes
- All user pity and history is stored in browser localStorage.
- Backend is stateless; it receives pity/guarantee state and returns updated state with results.
