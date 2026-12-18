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
        
        og_img = soup.select_one('meta[property="og:image"]')
        duze_zdjecie = napraw_link(og_img["content"]) if og_img and og_img.get("content") else ""
        
        autor = "Nieznany"
        for row in soup.select(".table-cell, .mod-info__item, tr"):
            tekst = row.get_text(" ", strip=True)
            if "Autor" in tekst or "Author" in tekst:
                czesci = tekst.split(":", 1)
                if len(czesci) > 1 and czesci[1].strip():
                    autor = czesci[1].strip()
                    break
        return autor, duze_zdjecie
    except Exception as e:
        print("Błąd szczegółów:", e)
        return "Nieznany", ""

def sprawdz():
    if not WEBHOOK_URL:
        print("BŁĄD: Brak zapisanego DISCORD_WEBHOOK w Secrets!")
        return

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
        link_tag = mod.select_one("a.mod-item__img") or mod.select_one("a")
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
        autor, duze_zdjecie = pobierz_szczegoly(pelny_link, headers)
        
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

        resp = requests.post(WEBHOOK_URL, json={"embeds": [embed]})
        print("Status Discorda:", resp.status_code, resp.text)
        
        # Jeśli Discord odrzucił obrazek, wyślij bez obrazka
        if resp.status_code >= 400 and "image" in embed:
            del embed["image"]
            resp2 = requests.post(WEBHOOK_URL, json={"embeds": [embed]})
            print("Ponowna wysyłka bez obrazka:", resp2.status_code)

        time.sleep(2)

    if nowe_id:
        with open(PLIK_HISTORIA, "a", encoding="utf-8") as f:
            for mid in nowe_id:
                f.write(mid + "\n")
    else:
        print("Brak nowych modów do wysłania (usuń ostatnią linijkę z wyslane.txt, aby przetestować).")

if __name__ == "__main__":
    sprawdz()
