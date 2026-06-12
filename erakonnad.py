import os
from datetime import datetime
import time
import io

import chromedriver_autoinstaller
import pandas as pd
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By

# Installi ja seadista Chromium
chromedriver_autoinstaller.install()

options = webdriver.ChromeOptions()
options.add_argument("--headless")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")

driver = webdriver.Chrome(options=options)

# Erakondade nimekiri
parties = [
    ("Eesti Keskerakond", "80053370"),
    ("Eesti Rahvuslased ja Konservatiivid", "80643657"),
    ("Eesti Reformierakond", "80043147"),
    ("Eesti Vabaduspartei - Põllumeeste Kogu", "80051862"),
    ("Eesti Vasakliit", "80060022"),
    ("EKRE - Eesti Konservatiivne Rahvaerakond", "80040344"),
    ("Erakond Eesti 200", "80551335"),
    ("Erakond Eestimaa Rohelised", "80223139"),
    ("Erakond Parempoolsed", "80608655"),
    ("ISAMAA Erakond", "80243584"),
    ("KOOS organisatsioon osutab suveräänsusele", "80626222"),
    ("Sotsiaaldemokraatlik Erakond", "80052459"),
    ("Vabaerakond Aru Pähe", "80589722"),
    ("Rahva Ühtsuse Erakond", "80374223"),
]

all_dfs = []

for name, reg_code in parties:
    url = f"https://ariregister.rik.ee/est/political_party/members/{reg_code}"
    print(f"➡️ {name} ({reg_code})")

    driver.get(url)
    time.sleep(2)

    try:
        # Leia CSV link
        link = driver.find_element(By.PARTIAL_LINK_TEXT, "CSV")
        href = link.get_attribute("href")

        # Laadi CSV
        r = requests.get(
            href,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=60,
        )

        if r.status_code != 200:
            print(f"   ⚠️ CSV ei tulnud (HTTP {r.status_code})")
            continue

        df = pd.read_csv(
            io.BytesIO(r.content),
            sep=";",
            encoding="utf-8",
        )

        # Lisa erakonna info
        df["erakond"] = name
        df["registrikood"] = reg_code

        print(f"   ✅ {len(df)} rida")
        all_dfs.append(df)

    except Exception as e:
        print(f"   ⚠️ Viga: {e}")

driver.quit()

# Ühenda ja salvesta
if all_dfs:

    result = pd.concat(all_dfs, ignore_index=True)

    # Lisa ID veerg alates 1
    result.insert(0, "id", range(1, len(result) + 1))

    # Nimeta veerud ümber
    result.rename(
        columns={
            "Eesnimi": "eesnimi",
            "Perekonnanimi": "perenimi",
            "Sünniaeg": "synniaeg",
            "Liikmeks astumise aeg": "astumine",
            "Erakondliku kuuluvuse peatamine": "peatamine",
        },
        inplace=True,
    )

    # Vorminda kuupäevad kujule yyyy-mm-dd
    for col in ["synniaeg", "astumine", "peatamine"]:
        if col in result.columns:
            result[col] = (
                pd.to_datetime(
                    result[col],
                    dayfirst=True,
                    errors="coerce",
                )
                .dt.strftime("%Y-%m-%d")
            )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"erakondade_liikmed_{timestamp}.csv"

    result.to_csv(
        output_file,
        index=False,
        sep=";",
        encoding="utf-8-sig",
    )

    print(f"\n✅ Kõik CSV-d ühendatud -> {output_file}")
    print(f"📊 Kokku ridu: {len(result)}")

    # Kontroll
    df_test = pd.read_csv(
        output_file,
        sep=";",
        encoding="utf-8-sig",
    )

    print(df_test.head(20))

else:
    print("❌ Ei õnnestunud ühtegi CSV-d kätte saada")