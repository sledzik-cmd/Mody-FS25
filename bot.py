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

def pobierz_szczegoly(pelny_link, headers):
    try:
        r = requests.get(pelny_link, headers=headers, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        
        # 1. Szukanie prawdziwego screena z moda (pomijamy ogólne logo FS25)
        duze_zdjecie = ""
        for img in soup.select("img"):
            src = napraw_link(img.get("src", ""))
            if "/mods/" in src or "modHub" in src or "screenshot" in src:
                if "icon" not in src and "logo" not in src:
                    duze_zdjecie = src
                    break
        
        if not duze_zdjecie:
            og_img = soup.select_one('meta[property="og:image"]')
            if og_img and og_img.get("content"):
                duze_zdjecie = napraw_link(og_img["content"])
        
        # 2. Szukanie autora na podstronie moda
        autor = "Nieznany"
        for el in soup.select(".table-cell, .mod-info__item, tr, p, div"):
            tekst = el.get_text(" ", strip=True)
            if tekst.startswith("Autor:") or tekst.startswith("Author:"):
                czysty_autor = tekst.split(":", 1)[1].strip()
                if czysty_autor and len(czysty_autor) < 60:
                    autor = czysty_autor
                    break
                    
        return autor, duze_zdjecie
    except Exception as e:
        print("Błąd szczegółów:", e)
        return "Nieznany", ""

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
        
        # Zapasowy autor z kafelka na liście
        autor_kafelek = "Nieznany"
        p_tag = tytul_tag.find_next("p")
        if p_tag and "Autor:" in p_tag.text:
            autor_kafelek = p_tag.text.split("Autor:", 1)[1].strip()

        autor, duze_zdjecie = pobierz_szczegoly(pelny_link, headers)
        if autor == "Nieznany" and autor_kafelek != "Nieznany":
            autor = autor_kafelek
        
        if not duze_zdjecie and img_tag:
            duze_zdjecie = napraw_link(img_tag.get("src", ""))

        embed = {
            "title": f"🚜 Nowy mod FS25: {tytul}",
            "url": pelny_link,
            "color": 5763719,
            "fields": [{"name": "Autor", "value": autor, "inline": True}]
        }
        if duze_zdjecie:
            embed["image"] = {"url": duze_zdjecie}

        requests.post(WEBHOOK_URL, json={"embeds": [embed]})
        time.sleep(2)

    if nowe_id:
        with open(PLIK_HISTORIA, "a", encoding="utf-8") as f:
            for mid in nowe_id:
                f.write(mid + "\n")

if __name__ == "__main__":
    sprawdz()
