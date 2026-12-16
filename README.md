<p align="center">
  <img src="icons/mailoffer-logo.svg" alt="E-postofferten (MailOffer)" width="420">
</p>

# E-postofferten (MailOffer)

E-postofferten – offertmail för bilglasverkstäder.

Skrivbordsapp (PyQt6) för offertmail: mallar med ifyllnadsfält, mottagare med
språk per kontakt (SV/EN), bilagor och To/Bcc-sändning via SMTP. Guidat
fyrastegsflöde: **Mall → Bilagor/Bilder → Mottagare → Skicka mail**.

Tredjepartsbibliotek och deras material omfattas av respektive
rättighetsinnehavares villkor. Licens: se `LICENSE`.

## ✨ Funktioner

- 📝 **Mallar** i TXT/HTML/DOCX med fält som `::modell::`, `::reg::` och
  `::ruta::`, plus `[en]`-block för engelsk version
- 🧙 **Mall-wizard** – ny mall steg för steg, med förhandsgranskning.
  **🕘 Versioner** och **📦 Mallpaket** ingår
- 👤 **Avsändarprofiler** – flera avsändarkonton, väljs vid sändning
- 🔎 **Förhandskontroll** – slutantal, To/Bcc-överlapp, bilagestorlek
  och testmail till dig själv
- 👥 **Kontakter & grupper** med språk per mottagare; importera listor
  från TXT/CSV/TSV eller klistra in från Excel
- 💾 **Säkerhetskopiering** och återställning (lösenord följer aldrig med)
- 🔒 **PIN-skydd för adressboken** – administratören sätter en kod som
  krävs för att lägga till eller ta bort adresser (läsa och använda går
  alltid). Glömd kod återställs genom att ta bort
  `.data/addressbook_pin.json`
- 📄 **Kontaktlista som PDF** – tryckvänlig lista för pärmen, skapad
  lokalt utan molntjänst
- 🔁 **Verifierad omstart efter uppdatering** – appen kvitterar den nya
  byggstämpeln vid start, har fyra reservvägar för att starta om sig och en
  övervakare som tar över om ersättaren aldrig kommer upp
- 🧪 **Autostart som testar sig själv** – "Testa autostart nu…" kör exakt det
  registrerade kommandot och kräver ett kvitto tillbaka, i stället för att
  bara titta i registret
- 🧰 **Felsökning i Loggar-fliken** – **📋 Kopiera dagens loggar** lägger
  dagens rader (`app.log`, `startup.log` och dagens roterade rader) **plus
  alla kvarvarande, ej åtgärdade fel** i urklipp med version och bygg-id.
  Åtgärdade fel följer aldrig med – de rensas automatiskt ur felloggen.
  **🔒 Dagens utan adresser** maskerar e-postadresser (`***@domän`).
  Genväg: `Ctrl+Shift+C`
- 🔍 **Autostart som lagar sig själv** – vid varje start verifieras att
  autostartposten pekar på filer som finns; pekar den fel registreras den om.
  Windows egna blockeringar rapporteras men kringgås aldrig
- 🔄 **Uppdatering från GitHub Releases** – verifieras med SHA-256 innan
  något installeras; sparade uppgifter rörs aldrig
- 🔗 **Mallar bundna till avsändarprofilen** – välj vilka mallar ett bolag får
  skicka. Övriga mallar syns inte när profilen är vald, och sändningen stoppas om
  mall och profil inte hör ihop
- 📒 **Adressbok som använder skärmen** – kategorier, kontakter och en detaljpanel
  sida vid sida, med luft mellan raderna och maximerbart fönster
- 📨 **Massutskick i etapper** – ett brev utan `::platshållare::` går att skicka till
  en hel lista. Ange webhotellets gräns i avsändarprofilen (t.ex. 300 mejl/timme)
  och appen delar upp utskicket: resten skickas automatiskt när kvoten fyllts på
  igen. Kön sparas och fortsätter även om appen stängs
- 🫧 **Luftig layout som anpassar sig** – marginaler och radavstånd kommer från en
  skala som väljer kompakt, normal eller luftig efter fönsterstorlek och textskala.
  Inställningen **Luftig layout** stänger av den utan omstart; skickaflödet hålls
  alltid kompakt så att inget tvingar fram scroll
- 🌐 Gränssnitt på svenska/engelska, systembricka och autostart

## ▶️ Kom igång

Kräver Python 3.10+.

```bat
pip install -r requirements.txt
python main.pyw
```

**Enklast på Windows:** dubbelklicka **`Starta EmailApp.vbs`**. Appen startar
minimerad i systemfältet utan konsolfönster och använder datorns befintliga
Python (ingen egen EXE eller runtime medföljer). En exempelmall finns i
`Mallar/` – skapa egna med **🧙 Ny mall**.

## 🔄 Uppdateringar

Appen uppdateras endast från GitHub Releases, aldrig från `main`. Vid en
uppdatering kopieras bara programkod:

- `Mallar/`, `adresslistor/`, `logs/`, `.data/` och alla inställningsfiler
  lämnas **orörda** (`core/user_data_guard.py`)
- paketet verifieras mot `RELEASE-MANIFEST.json` (SHA-256 per fil) innan
  något skrivs, och installeras atomärt med återställning vid fel
- om något ändå skulle röra sparade uppgifter återställs filerna och
  uppdateringen backas

Donationer och fullständigt versionsregister finns i releasen på GitHub.

## 🧪 Tester

```bat
python -m unittest discover -s tests -v
```

## 🗂️ Struktur (urval)

| Sökväg | Innehåll |
|---|---|
| `main.pyw` | Startpunkt (bootstrap, single-instance, omstart) |
| `core/` | Inställningar, sändning, loggning, uppdatering, `i18n` |
| `ui/` | Huvudfönster, mall-wizard, dialoger, systembricka |
| `script/` | Mall-motor och kontakter |
| `thunderbird/` | Thunderbird-tillägg + brygga |
| `docs/` | Detaljer, roadmap och förslagslogg |
| `spec.md` | Fullständig specifikation |

## 🇬🇧 English summary

**E-postofferten** is a PyQt6 desktop app for quote-request e-mails: templates
with fill-in fields, per-recipient language (Swedish/English), attachments and
To/Bcc batch sending via SMTP, plus sender profiles, a preflight check, backups
and auto-update from GitHub Releases. Install with
`pip install -r requirements.txt`, run `python main.pyw`, test with
`python -m unittest discover -s tests -v`. User templates, contacts, logs and
settings are never overwritten by an update.
