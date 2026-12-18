import os
import re
import json
import time
import requests
from bs4 import BeautifulSoup

WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK")
DOMENA = "https://www." + "farming-simulator.com"
SCIEZKA = "/mods.php?lang=pl&country=pl&title=fs2025&filter=latest"
URL = DOMENA + SCIEZKA
PLIK_HISTORIA = "wyslane.txt"

def napraw_link(link):
    if not link:
        return ""
    link = link.strip().strip("'\"")
    if link.startswith("//"):
        return "https:" + link
    if not link.startswith("http"):
        return DOMENA + "/" + link.lstrip("/")
    return link

def pobierz_wyslane():
    if not os.path.exists(PLIK_HISTORIA):
        return set()
    with open(PLIK_HISTORIA, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f if line.strip())

def sprawdz():
    wyslane = pobierz_wyslane()
    pierwszy_raz = len(wyslane) == 0
    
    sesja = requests.Session()
    sesja.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Accept-Language": "pl-PL,pl;q=0.9",
        "Referer": URL
    })
    
    r = sesja.get(URL, timeout=20)
    soup = BeautifulSoup(r.text, "html.parser")
    
    mody = soup.select(".mod-item")
    nowe_id = []

    for mod in reversed(mody):
        link_tag = mod.select_one("a[href*='mod_id=']") or mod.select_one("a")
        tytul_tag = mod.select_one("h4")

        if not link_tag or not tytul_tag:
            continue

        href = link_tag.get("href", "")
        mod_id = href.split("mod_id=")[-1].split("&")[0] if "mod_id=" in href else ""
        if not mod_id or mod_id in wyslane:
            continue

        nowe_id.append(mod_id)
        if pierwszy_raz:
            continue

        tytul = tytul_tag.text.strip()
        pelny_link = f"{DOMENA}/mod.php?lang=pl&country=pl&title=fs2025&mod_id={mod_id}"
        
        autor = "Nieznany"
        p_tag = tytul_tag.find_next("p")
        if p_tag:
            tekst_p = p_tag.get_text(" ", strip=True)
            autor = tekst_p.split("Autor:", 1)[1].strip() if "Autor:" in tekst_p else tekst_p

        # Budujemy pewny link do dużego zdjęcia (screenshot0 lub iconBig)
        katalog_id = mod_id.zfill(8)
        zdjecie_url = f"https://giants-software.com{katalog_id}/screenshot0.jpg"
        
        # Pobieramy zdjęcie do pamięci (wtedy blokada hotlinkowania GIANTS nas nie dotyczy)
        plik_obrazka = None
        for nazwa_pliku in ["screenshot0.jpg", "iconBig.jpg"]:
            test_url = f"https://giants-software.com{katalog_id}/{nazwa_pliku}"
            try:
                img_resp = sesja.get(test_url, timeout=10)
                if img_resp.status_code == 200 and len(img_resp.content) > 1000:
                    plik_obrazka = img_resp.content
                    print(f"Pobrano obrazek: {test_url}")
                    break
            except Exception:
                pass

        embed = {
            "title": f"🚜 Nowy mod FS25: {tytul}",
            "url": pelny_link,
            "color": 5763719,
            "fields": [{"name": "Autor", "value": autor, "inline": True}]
        }

        if plik_obrazka:
            embed["image"] = {"url": "attachment://mod.jpg"}
            files = {"file": ("mod.jpg", plik_obrazka, "image/jpeg")}
            requests.post(WEBHOOK_URL, data={"payload_json": json.dumps({"embeds": [embed]})}, files=files)
        else:
            requests.post(WEBHOOK_URL, json={"embeds": [embed]})

        time.sleep(2)

    if nowe_id:
        with open(PLIK_HISTORIA, "a", encoding="utf-8") as f:
            for mid in nowe_id:
                f.write(mid + "\n")

if __name__ == "__main__":
    sprawdz()
