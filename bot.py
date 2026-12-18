import os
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
    link = link.strip()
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

def najlepsze_zdjecie(src_kafelka, headers):
    podstawowe = napraw_link(src_kafelka)
    if not podstawowe:
        return ""
    # Próba pobrania dużego zrzutu ekranu z galerii moda zamiast małej ikony
    if "icon_" in podstawowe:
        duze = podstawowe.replace("icon_", "screenshot0_")
        try:
            test = requests.head(duze, headers=headers, timeout=5)
            if test.status_code == 200:
                return duze
        except Exception:
            pass
    return podstawowe

def sprawdz():
    wyslane = pobierz_wyslane()
    pierwszy_raz = len(wyslane) == 0
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "pl-PL,pl;q=0.9"
    }
    r = requests.get(URL, headers=headers, timeout=20)
    soup = BeautifulSoup(r.text, "html.parser")
    
    mody = soup.select(".mod-item")
    nowe_id = []

    for mod in reversed(mody):
        link_tag = mod.select_one("a[href*='mod_id=']") or mod.select_one("a")
        tytul_tag = mod.select_one("h4")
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

        pelny_link = napraw_link(href)
        tytul = tytul_tag.text.strip()
        
        # Czysta nazwa autora z kafelka
        autor = "Nieznany"
        p_tag = tytul_tag.find_next("p")
        if p_tag:
            tekst_p = p_tag.get_text(" ", strip=True)
            autor = tekst_p.split("Autor:", 1)[1].strip() if "Autor:" in tekst_p else tekst_p

        # Ładne zdjęcie (duży screen jeśli istnieje, w przeciwnym razie pewny obrazek z kafelka)
        zdjecie = ""
        if img_tag:
            src = img_tag.get("data-src") or img_tag.get("src") or ""
            zdjecie = najlepsze_zdjecie(src, headers)

        embed = {
            "title": f"🚜 Nowy mod FS25: {tytul}",
            "url": pelny_link,
            "color": 5763719,
            "fields": [{"name": "Autor", "value": autor, "inline": True}]
        }
        if zdjecie:
            embed["image"] = {"url": zdjecie}

        requests.post(WEBHOOK_URL, json={"embeds": [embed]})
        time.sleep(2)

    if nowe_id:
        with open(PLIK_HISTORIA, "a", encoding="utf-8") as f:
            for mid in nowe_id:
                f.write(mid + "\n")

if __name__ == "__main__":
    sprawdz()
