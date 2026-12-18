import os
import re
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

def znajdz_zdjecie_i_link(mod, mod_id, headers):
    # Zawsze budujemy pełny, poprawny link do podstrony moda z parametrem title=fs2025
    link_moda = f"{DOMENA}/mod.php?lang=pl&country=pl&title=fs2025&mod_id={mod_id}"
    
    # 1. Szukamy w stylu CSS kafelka (np. background-image: url(...))
    html_kafelka = str(mod)
    dopasowanie_css = re.search(r'url\(["\']?(.*?(?:icon_|screenshot|mods/).*?)["\']?\)', html_kafelka)
    if dopasowanie_css:
        link = napraw_link(dopasowanie_css.group(1))
        if "icon_" in link:
            duzy = link.replace("icon_", "screenshot0_")
            try:
                if requests.head(duzy, headers=headers, timeout=4).status_code == 200:
                    return link_moda, duzy
            except Exception:
                pass
        return link_moda, link

    # 2. Pobieramy podstronę konkretnego moda i szukamy pierwszego zrzutu ekranu z galerii
    try:
        r = requests.get(link_moda, headers=headers, timeout=15)
        # Szukamy bezpośredniego adresu obrazka z serwera plików GIANTS w całym kodzie strony
        wszystkie_obrazki = re.findall(r'https?://[^"\'\s<>]+?(?:screenshot0|screenshot1|icon_)[^"\'\s<>]+?\.(?:jpg|png|webp)', r.text, re.IGNORECASE)
        for img_url in wszystkie_obrazki:
            if "screenshot" in img_url.lower():
                return link_moda, img_url
        if wszystkie_obrazki:
            return link_moda, wszystkie_obrazki[0]
    except Exception as e:
        print("Błąd pobierania zdjęcia:", e)

    return link_moda, ""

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

        if not link_tag or not tytul_tag:
            continue

        href = link_tag.get("href", "")
        mod_id = href.split("mod_id=")[-1].split("&")[0] if "mod_id=" in href else ""
        if not mod_id:
            continue

        if mod_id in wyslane:
            continue

        nowe_id.append(mod_id)
        if pierwszy_raz:
            continue

        tytul = tytul_tag.text.strip()
        
        autor = "Nieznany"
        p_tag = tytul_tag.find_next("p")
        if p_tag:
            tekst_p = p_tag.get_text(" ", strip=True)
            autor = tekst_p.split("Autor:", 1)[1].strip() if "Autor:" in tekst_p else tekst_p

        pelny_link, zdjecie = znajdz_zdjecie_i_link(mod, mod_id, headers)
        print(f"Mod {mod_id} -> zdjęcie: {zdjecie}")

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
