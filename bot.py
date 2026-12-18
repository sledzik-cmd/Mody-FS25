import os
import time
import requests
from bs4 import BeautifulSoup

WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK")
DOMENA = "https://farming-simulator.com"
SCIEZKA = "/mods.php?lang=pl&country=pl&title=fs2025&filter=latest"
URL = DOMENA + SCIEZKA
PLIK_HISTORIA = "wyslane.txt"

def pobierz_wyslane():
    if not os.path.exists(PLIK_HISTORIA):
        return set()
    with open(PLIK_HISTORIA, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f if line.strip())

def sprawdz():
    wyslane = pobierz_wyslane()
    pierwszy_raz = len(wyslane) == 0
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "pl-PL,pl;q=0.9"
    }
    r = requests.get(URL, headers=headers, timeout=20)
    print("Status strony:", r.status_code)
    soup = BeautifulSoup(r.text, "html.parser")
    
    mody = soup.select(".mod-item")
    print("Znalezione mody:", len(mody))
    nowe_id = []

    for mod in reversed(mody):
        link_tag = mod.select_one("a.mod-item__img") or mod.select_one("a")
        tytul_tag = mod.select_one("h4")
        autor_tag = tytul_tag.find_next("p") or mod.select_one(".mod-item__content p")
        img_tag = mod.select_one("img")

        if not link_tag or not tytul_tag:
            continue

        href = link_tag.get("href", "")
        mod_id = href.split("mod_id=")[-1].split("&")[0] if "mod_id=" in href else href

        if mod_id in wyslane:
            continue

        nowe_id.append(mod_id)
        if pierwszy_raz:
            continue

        pelny_link = DOMENA + "/" + href.lstrip("/")
        tytul = tytul_tag.text.strip()
        autor = autor_tag.text.strip() if autor_tag else "Nieznany"
        obrazek = img_tag.get("src", "") if img_tag else ""
        if obrazek and not obrazek.startswith("http"):
            obrazek = DOMENA + "/" + obrazek.lstrip("/")

        payload = {
            "embeds": [{
                "title": f"🚜 Nowy mod FS25: {tytul}",
                "url": pelny_link,
                "color": 5763719,
                "fields": [{"name": "Autor", "value": autor, "inline": True}],
                "thumbnail": {"url": obrazek}
            }]
        }
        requests.post(WEBHOOK_URL, json=payload)
        time.sleep(2)

    if nowe_id:
        with open(PLIK_HISTORIA, "a", encoding="utf-8") as f:
            for mid in nowe_id:
                f.write(mid + "\n")

if __name__ == "__main__":
    sprawdz()
