# Sofra

A recipe, meal planning and shopping list app written in Python with tkinter. Your data stays on your own computer.

*Sofra* is Turkish for a table set for a meal.

## Features

- **Recipes:** ingredients, directions, notes, photo, rating, favorites, pinning, nested categories.
  A recipe without a photo gets a drawn plate in the colors of its own ingredients.
- **Search:** by name, by ingredient or everywhere; filter by rating; sort by name, rating, date or time
- **Servings and units:** amounts for any number of people, metric and US units, oven temperature conversion
- **Cooking mode:** one step at a time in large type, or all steps together; ingredients you can tick off;
  timers from the times in the text. It never moves on by itself, and the screen stays awake (Windows, macOS).
- **Timers:** as many at once as you like
- **Meal plan:** week and month views, drag and drop, reusable menus, calendar export (.ics)
- **Shopping lists:** several lists, grouped by aisle or by recipe, equal ingredients added together
- **Pantry:** a fridge and a cupboard that open and close, shelves, colors for the days left, estimated use-by dates
- **Suggestions:** what you can cook with what is at home, which recipe saves what is about to expire,
  and a "what should we eat today?" wheel
- **Budget:** weekly or monthly, worked out from the shopping list; the price you paid can be corrected
- **Nutrition:** estimated values for recipes, a diary, goals, the last seven days. This is not health advice.
- **Allergies:** warnings for nine allergens and for your own words, and ideas for what to use instead.
  Only ingredient names are checked, so always read the labels yourself.
- **Getting recipes:** search TheMealDB, add every kind and every dish at once, or import from the address of a
  recipe page, pasted text or a file from another Sofra
- **Sharing:** PDF, plain text, e-mail, recipe file; for the shopping list, a QR code for your phone or a live link
  on the same Wi-Fi
- **Barcodes:** add a product from its number or a photo
- **Reading aloud:** reads the steps in cooking mode with the computer's own voice
- **Typed commands (Turkish and English, offline):** "add menemen to tuesday", "set a timer for 10 minutes",
  "what can I cook?"
- **AI assistant (optional, with your own key):** Claude, Gemini, Groq, OpenRouter or another service that speaks the
  OpenAI format. It finds recipes, plans meals, adds to the list and gets ideas from a photo of your fridge.
  It cannot delete anything.
- **Community (optional):** share recipes, photos and comments on a small server that one of you runs; reporting,
  hiding people, an admin key
- **Phone version:** on Android with Pydroid 3
- **Five languages:** Türkçe, English, Deutsch, Français, Español
- **Light and dark themes**, or the same as the computer
- **Backup and restore**, plus an automatic backup every day

## Running it

Python 3.10 or newer is required. Windows:

```
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m sofra
```

macOS and Linux:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m sofra
```

Your data is kept in `.sofra-defter` in your home folder. Set the `SOFRA_DATA` variable to use another folder.

## What goes over the internet?

The app works offline. Something is sent only in these cases:

| When | Where | What |
|---|---|---|
| Searching or adding dishes on the Discover page | themealdb.com | The word you search for, or the dishes you ask for |
| Ingredient pictures on the recipe page (can be turned off) | themealdb.com | Names of the ingredients |
| Importing a recipe from a website | The site you enter | A page request |
| Barcodes | openfoodfacts.org | The barcode number |
| Community (if you connect) | The server you enter | Your account and the recipes, photos and comments you share |
| AI assistant (if you turn it on) | The service you choose | What you write, and the recipes, plan and pantry details needed for the answer |

The AI key and the community sign-in are kept in `secrets.json`, which is never part of a backup or a recipe file.

TheMealDB is used with the site's `1` key, which is meant for development and learning. To publish the app in an app
store, you need a key of your own.

## Community server

There is no central server. One of you runs it, and the others enter its address on the Community page. For computers in
the same home:

```
python -m sofra.server --host 0.0.0.0
```

Share the address it prints (something like `192.168.…:8765`) with the others. Without `--host` it can only be reached
from that computer. To open it to the internet, put a reverse proxy with HTTPS in front of it and add `--behind-proxy`.
The app does not connect to `http://` addresses outside the home network.

If you set the `SOFRA_ADMIN` variable to a long random text before starting, whoever signs in with that key can delete
any post and read the reports. Passwords are stored with scrypt, photos are redrawn (which removes location data), and
sign-in attempts and posts are limited. Whoever runs the server is responsible for what is shared on it.

## On a phone (Android)

1. Install [Pydroid 3](https://play.google.com/store/apps/details?id=ru.iiec.pydroid3) from Google Play.
2. Copy `main.py` and the `sofra` folder into the same folder on the phone.
3. Open `main.py` in Pydroid and press the yellow run button. Nothing else has to be installed; for recipe photos you
   can install `pillow` from Pydroid's pip menu.

To take your recipes along, make a backup in Settings, copy the file next to `main.py` and choose
More > Restore a backup on the phone. The phone and the computer keep separate data. Not on the phone: Discover, menus,
the budget and nutrition pages, PDF, reading aloud and the community.

To see the phone screens on a computer: `python main.py --phone`

## Tests

```
python -m unittest discover -s tests -t .
```

The tests run offline in temporary folders and never touch your own recipes.

## Files

| Where | What is in it |
|---|---|
| `sofra/core/` | Everything that works without a window: amounts, times, aisles, planning, storage |
| `sofra/ui/` | The screens; `look.py` has colors and styles, `art.py` icons and plates, `kit.py` shared parts |
| `sofra/mobile.py` | The phone screens |
| `sofra/server.py` | The community server |
| `sofra/i18n.py` | The texts in five languages |

## Thanks

The idea and the feature list were inspired by the Sofra project of [sefas24](https://github.com/sefas24). The code was
written from scratch.
