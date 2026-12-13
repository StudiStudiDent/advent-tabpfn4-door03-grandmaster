# The Kepler Story — Wie ein ML-Modell NASA-Astrophysik neu entdeckte

## Die Ausgangsfrage

Das Kepler-Weltraumteleskop hat in seiner Missionslaufzeit über 9.000 potenzielle
Planetenkandidaten (KOIs — Kepler Objects of Interest) identifiziert. Jeder davon
ist ein verdächtiger Helligkeitsabfall, der ein Transit sein *könnte*. Aber nur
ein Bruchteil davon sind echte Planeten.

Wir haben uns gefragt: **Kann ein Tabular-Foundation-Model (TabPFN-4) lernen, was
NASA-Wissenschaftler bei der händischen Vetting-Arbeit prüfen — ohne dass wir ihm
sagen, wonach es suchen soll?**

Das Dataset: `kepler_exoplanet_search_results.csv` von Kaggle/NASA, ~10.000 KOIs,
50 Features (Transitperiode, -tiefe, Sterngröße, SNR, Hintergrundflux, Positionen,
Timing-Parameter). Target: `koi_disposition` → CONFIRMED / FALSE POSITIVE / CANDIDATE.

Wir haben alle Flags, die direkt sagen "das ist ein False Positive", gedroppt —
darunter `koi_fpflag_ec` (Ephemeris Contamination). Das Modell soll die Physik aus
den Rohdaten lernen, nicht aus den Antworten.

## Was Ephemeris Contamination ist

Ein Exoplanet-Kandidat entsteht, wenn Kepler einen regelmäßigen Helligkeitsabfall
eines Sterns sieht. Manchmal ist das aber kein Planet: Ein Hintergrundstern mit
zwei Sternen, die sich gegenseitig bedecken (Eclipsing Binary, EB), schickt sein
Lichtsignal auf denselben Pixel wie der Zielstrern. Der beobachtete "Transit" hat
dann dieselbe Periode und dieselbe Phase wie die EB — aber kein Planet ist vorhanden.

NASA nennt das **Ephemeris Contamination**: das Timing-Muster eines anderen Sterns
verunreinigt den beobachteten Lichtverlauf. Vetting-Kriterium: "Gibt es irgendwo im
Gesichtsfeld einen anderen Stern mit identischer Periode + Epoche?" Falls ja →
`koi_fpflag_ec = 1`, der Kandidat ist ein False Positive.

Das ist kein trivialer Test. Es erfordert, das gesamte Kepler-Sternfeld über alle
beobachteten Perioden und Epochen queruzuvergleichen.

## Was Autofit gefunden hat

Autofit (TabPFN-4 + automatisches Feature Engineering) lief 20 Experimente auf
den bereinigten Daten. Experiment 016 ("global_partner_label") produzierte den
entscheidenden Durchbruch:

**Das Modell konstruierte aus Periode, Epoche und Position ein Feature, das für
jeden KOI prüft, ob irgendein anderer Stern im Datensatz dieselben Timing-Parameter
trägt.**

Das Ergebnis war eindeutig:

| Gruppe | Anzahl KOIs | FALSE POSITIVE Rate |
|--------|-------------|---------------------|
| KOIs mit Period-Match auf anderem Stern | 1.267 | **98.3%** (1.246/1.267) |
| KOIs ohne Period-Match | ~8.700 | ~25% |

Das Modell hat NASA's `koi_fpflag_ec`-Kriterium aus den Rohdaten re-konstruiert —
ohne je gesehen zu haben, wie das Flag definiert ist.

Log-Loss-Verbesserung gegenüber Baseline: **−8.7%** (0.2976 → 0.2718).

## Warum das bemerkenswert ist

Drei Dinge passieren gleichzeitig, die normalerweise nicht gemeinsam auftreten:

**1. Domänenwissen, nicht Overfitting.**  
Das Feature "hat ein anderer Stern dieselbe Periode?" ist ein physikalisches
Argument, kein statistisches Muster. Es ist genau das, was ein Astrophysiker
prüfen würde. Das Modell wurde nicht darauf trainiert — es hat es hergeleitet.

**2. Cross-row reasoning aus tabellarischen Daten.**  
TabPFN arbeitet normalerweise zeilenweise. Hier erzwang das Feature Engineering
einen Vergleich über alle Zeilen des Datensatzes: "Welche anderen KOIs haben
ähnliche Periode und Epoche?" Das ist ungewöhnlich für ein Standard-Tabular-Setup.

**3. Die NASA hat das richtig gemacht — und das Modell stimmt zu.**  
Von 1.267 KOIs, die das Modell als "periode-kontaminiert" markiert, sind 98.3%
tatsächlich als FALSE POSITIVE klassifiziert. Das ist kein Zufall.

## Was wir daraus gelernt haben

Autofit als Werkzeug tut hier etwas Interessantes: Es sucht nicht nach Features,
die gut klingen — es sucht nach Features, die den Score verbessern. Wenn das
Feature, das am meisten hilft, zufällig ein astrophysikalisches Vetting-Kriterium
re-implementiert, dann war dieses Kriterium offensichtlich das stärkste Signal
im Datensatz.

Das ist ein Argument dafür, ML-gestütztes Feature Engineering als Hypothesen-Generator
in wissenschaftlichen Domains zu nutzen: Was findet das Modell, wenn wir es auf
ungelabelten Rohdaten loslassen? Manchmal findet es bekannte Physik. Manchmal
findet es etwas Neues.

---

*Session-ID: d3b7f8 | 20 Experimente | Bestes Einzelmodell: 0.2720 | Ensemble: 0.2718*  
*Autofit-Report: autofit-report-d3b7f8.html*
