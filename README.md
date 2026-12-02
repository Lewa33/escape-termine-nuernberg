# Freie Escape-Room-Termine Nürnberg

Inoffizielle private Übersicht der freien Termine von Finest Escape Nürnberg, kein Angebot des Anbieters.

Zwei geplante GitHub-Actions-Läufe pro Tag fragen die öffentliche Buchungsseite ab und veröffentlichen daraus eine
statische Seite. Geplant sind 10:17 und 16:17 Uhr in `Europe/Berlin` (einschließlich Sommer-/Winterzeit).
GitHub kann geplante Läufe verzögert starten. Die Zeiten sind eine praktische Verteilung;
wann der Anbieter Termine tatsächlich ändert, ist nicht bekannt. Besucher der Seite lösen keine Abfragen beim Anbieter aus. Die Daten sind ohne Gewähr,
verbindlich ist nur die Buchung beim Anbieter.

Fehler oder Einwände, auch vom Anbieter: bitte als [Issue](https://github.com/Lewa33/escape-termine-nuernberg/issues) melden.
Die Seite wird dann umgehend angepasst oder abgeschaltet.

## Oberfläche und Raumdaten

Die Datei bleibt vollständig statisch: CSS und JavaScript sind inline, es gibt keine externen
Schriften, Bilder, Skripte, Tracking- oder API-Anfragen im Browser. Hell/Dunkel folgt
ausschließlich der Systemeinstellung. Ein eigener Modusschalter entfällt.
Suchoptionen und Terminbereich sind durch einen Suchkasten und eine Trennlinie voneinander abgesetzt. Die Gestaltung „Verbotene
Bibliothek“ kombiniert dunkle Holzfarben und Gold mit einem hellen Pergamentmodus. Eine kleine
selbst gezeichnete Tür aus Inline-SVG steht neben dem Seitentitel.
Die Buchschrift verwendet ausschließlich lokale Systemschriften. Ohne JavaScript bleiben alle
Termine und Raum-Infos lesbar. Die Zimmerauswahl verwendet weiterhin den bisherigen
localStorage-Schlüssel; blockierter Speicher verhindert die Filterung nicht.

Im Mittelpunkt stehen die Zimmerauswahl und die freien Uhrzeiten je Tag. „Ändern“
öffnet Schaltflächen für alle Räume mit den vier wichtigsten Eckdaten. Ohne gemerkte Auswahl startet die Seite mit Zauberakademie 2;
eine vorhandene Auswahl bleibt erhalten. Bei einem gewählten Zimmer werden Name und Adresse
nicht bei jedem Tag wiederholt. „Rauminfo“ öffnet Spielerzahl, Dauer, Schwierigkeit, Standort, Altersregeln und den offiziellen Link
in einem separaten Dialog. Ohne JavaScript stehen diese Angaben weiterhin unter den Terminen.

„Suche eingrenzen“ enthält Start-/Enddatum, Wochentag, Tageszeit und Spielerzahl und ist
zunächst geschlossen. Zurücksetzen löscht nur die Suchfilter und behält das Zimmer.
Beide Datumsgrenzen zählen einschließlich. Ein Enddatum vor dem Startdatum wird erklärt.
Der Spielerfilter prüft freie Plätze und bekannte Mindestbestellmenge je Termin.
Bei unbekannter Mindestbestellmenge erscheint ein Termin nur ohne Spielerfilter.
„NEU“ vergleicht weiterhin mit dem letzten Lauf. Zauberakademie `12248` wird als Teil 2
kenntlich gemacht; ausschließlich Teil 1 (`12242`) löst Meldungen aus.

Alle dynamischen Werte werden beim Schreiben der HTML-Datei escaped.
Spielerzahl, Spieldauer, Schwierigkeit und Mindestalter kommen für die zehn bekannten
Räume aus den am 05.11.2026 manuell geprüften Angaben der offiziellen Raumseiten
(RAUMPROFILE). Begleitregeln werden beim angegebenen Mindestalter berücksichtigt.

Über „E-Mail-Hinweis“ lässt sich die Zustellung der GitHub-Meldungen für
Zauberakademie 1 einrichten. GitHub-Konto und aktivierte E-Mail-Zustellung sind
erforderlich. Ein Abo für Issues dieses Projekts umfasst auch andere Issues.
Die Terminseite erfasst keine E-Mail-Adressen.

## Datenquelle

Finest Escape hat im November 2026 sein Buchungssystem umgestellt. Seit dem 02.12.2026 liest
das Skript die Schnittstelle der neuen Buchungsseiten unter `finest-escape.de/buchen/`.
Das alte Quinbook-System antwortet zwar noch, seine Daten stimmen aber nicht mehr mit der
echten Buchungslage überein.

- `/api/raeume` liefert die Räume; übernommen werden nur die Nürnberger Standorte.
- `/api/buchung/naechste-termine` liefert je Raum höchstens 50 freie Termine ab `fromDate`.
  Das Skript blättert ab dem letzten gelieferten Tag weiter, bis zum Ende des Zeitraums
  oder des Buchungshorizonts (zurzeit 12 Monate).
- Jeder Termin bucht den ganzen Raum. Als freie Plätze gilt daher die Raumgröße, als
  Mindestspielerzahl die des Raums.
- Die Schnittstelle erlaubt 30 Abfragen je 10 Minuten (gemessen am 02.12.2026, danach HTTP 429
  mit `Retry-After`). Das Skript wartet 21 Sekunden zwischen zwei Abfragen und bei 429 die
  genannte Zeit. Ein Lauf über 366 Tage braucht rund 210 Abfragen, also etwa 75 Minuten.
- Intern bleiben die alten Quinbook-Zimmer-IDs (`ZIMMER_IDS`), damit Vergleichsstand,
  NEU-Markierung, Raumprofile und Meldungen weiter zusammenpassen. Neue Räume laufen unter
  ihrem Slug. Links führen auf `finest-escape.de/buchen/<slug>`.

Bilder, vollständige Bedingungen und verbindliche Details stehen auf der jeweiligen
offiziellen Raumseite.

## Prüfen

Offline, nur Python-Standardbibliothek:

```sh
python3 -m unittest discover -s tests -v
```

Ein echter Abruf (sparsam verwenden; sendet nichts und speichert den Vergleichsstand nicht):

```sh
HTML_DATEI=site/index.html python3 escape_room_slots.py --taeglich --nicht-senden --days 366
```

Der Workflow fragt 366 Tage ab, also den ganzen Buchungshorizont. Meldedatei,
Issue-Zuweisung/-Erwähnung, Push-Wiederholungen und das Format des Vergleichsstands bleiben unverändert.
