# Oil tanks seen from space

**[➜ Open the live map](https://picardmrs.github.io/prediction-cours-petrole/map/)**

This project guesses how full the oil tanks in Cushing (Oklahoma, USA) are, by looking at their shadows in free satellite images.

[![Map of the tanks with their shadows](map/preview.jpg)](https://picardmrs.github.io/prediction-cours-petrole/map/)

## How it works

The roof of these tanks floats on the oil.

- **Full tank:** the roof is high, so there is little shadow on it.
- **Empty tank:** the roof is low, so there is a big shadow on it.

The bigger the shadow, the emptier the tank.

## Try it

[Open the map](https://picardmrs.github.io/prediction-cours-petrole/map/) in your browser. Nothing to install.

To keep a copy on your computer:

1. Click the green **Code** button, then **Download ZIP**.
2. Open the ZIP file, then the `map` folder.
3. Double-click `index.html`.

## Does it work?

- **Oil stock:** yes, it helps to forecast the next official number.
- **Oil price:** no link found. Do not use it to buy or sell.

## Folders

- `map`: the map
- `code`: the programs
- `data`: the measurements and photos
- `tests`: the checks and their results

<details>
<summary>Get new images yourself (optional)</summary>

You need [Python](https://www.python.org/downloads/) 3.11 or newer and a [free EIA key](https://www.eia.gov/opendata/register.php). In a terminal on Mac or Linux, inside the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export EIA_API_KEY="your_key_here"
python3 update.py
```

Then open `map/index.html` again.

</details>

## License

The code is under the [MIT license](LICENSE). The data and photos keep the license of their source: Copernicus Sentinel-2, NAIP photo (USDA), tank list by Robinson et al. (CC BY 4.0), stock and prices from the EIA.
