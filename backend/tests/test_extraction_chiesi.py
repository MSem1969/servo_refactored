# =============================================================================
# SERV.O - TEST ESTRAZIONE CHIESI
# =============================================================================
# Regressione reale: l'ordine O-482080 (FARMACIA GALERMO) aveva 8 righe nel PDF
# ma ne venivano estratte 6. Le due perse erano quelle con totale riga oltre
# 1.000 euro ("1.184,40", "1.207,20"): le regex accettavano solo [\d,]+ negli
# importi e il punto delle migliaia faceva scartare la riga, in silenzio.
# =============================================================================

from app.services.extraction.vendors.chiesi import extract_chiesi


HEADER = """Cod. Fisc. e P.IVA 02944970348
Agente MARIANO BUTTI Codice cliente
Cliente Fatturazione FARMACIA GALERMO S.R.L. P.IVA 05339350877
Cliente consegna FARMACIA GALERMO S.R.L.
Indirizzo consegna CORSO ITALIA 1 Cap e Località 95024 ACIREALE CT
Dilazione 090R Modalità Ricevuta Bancaria
Numero Ordine: O-482080 del 01/12/2026 - Tipo Ordine: Transfer Order
AIC/PARAF CONSEGNA S.M. €"""


def _estrai(righe_prodotto):
    text = "\n".join([HEADER] + righe_prodotto + ["TOTALE 396 2.880,72"])
    return extract_chiesi(text, text.split("\n"))[0]


def test_righe_con_totale_oltre_mille_euro_non_vengono_scartate():
    ordine = _estrai([
        "023103132 00450 CLENIL 800MCG/2ML SOSP DA NEBULIZZARE 01/12/2026 180 0 7,00% 6,58 1.184,40",
        "027244072 00357 FLOMAX 350 MG GRANULATO PER SO SPENSIONE 01/12/2026 12 0 23,00% 6,35 76,20",
        "024596153 00509 FLUIBRON 15 MG/2ML SOLUZ. DA NEBULIZZARE 01/12/2026 120 0 7,00% 10,06 1.207,20",
    ])

    assert [r["codice_originale"] for r in ordine["righe"]] == [
        "023103132", "027244072", "024596153",
    ]
    clenil = ordine["righe"][0]
    assert clenil["q_venduta"] == 180
    assert clenil["prezzo_netto"] == 6.58
    assert clenil["sconto1"] == 7.0


def test_prezzo_unitario_con_punto_delle_migliaia():
    ordine = _estrai([
        "023103132 00450 PRODOTTO COSTOSO IT 01/12/2026 2 0 10,00% 1.250,00 2.500,00",
    ])

    assert len(ordine["righe"]) == 1
    assert ordine["righe"][0]["prezzo_netto"] == 1250.0


def test_riga_espositore_senza_aic():
    ordine = _estrai([
        "0500017808 LAEVOLAC PANCIA SGONFIA ESPO BANCO 01/12/2026 1 0 0,00% 0,00 0,00",
    ])

    riga = ordine["righe"][0]
    assert riga["is_espositore"] is True
    assert riga["q_omaggio"] == 1
    assert riga["q_venduta"] == 0


def test_totale_documento_non_e_una_riga():
    ordine = _estrai([])
    assert ordine["righe"] == []
