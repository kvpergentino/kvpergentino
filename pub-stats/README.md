# Publication stats

`build.py` reads the public statistics page of the PseudomonIA article on the BJID site
(<https://bjid.org.br/en-estadisticas-S1413867026009293>), saves the monthly HTML views and PDF downloads
in `data.json` and redraws `assets/card-publication-dark.svg` and `-light.svg`.

The workflow in `.github/workflows/pub-stats.yml` runs it every Monday and commits only when the numbers change.
The card counts closed months only, through the month before the read, because the BJID page keeps counting
the current month day by day. If the page can't be read, the card keeps the last numbers.

Run it by hand with `pip install fonttools brotli` and `python pub-stats/build.py`.
