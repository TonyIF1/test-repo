"""Romanian Chart of Accounts (Planul de Conturi) based on OMFP 1802/2014.

Standard Romanian accounting plan used by all Romanian companies,
aligned with EU directives and Romanian GAAP (RAS/OMFP).
"""

# Romanian Chart of Accounts - main account classes
ROMANIAN_CHART_OF_ACCOUNTS = [
    # Clasa 1 - Conturi de capitaluri
    {"code": "101", "name": "Capital social", "type": "equity", "class": 1},
    {"code": "105", "name": "Rezerve din reevaluare", "type": "equity", "class": 1},
    {"code": "106", "name": "Rezerve", "type": "equity", "class": 1},
    {"code": "117", "name": "Rezultatul reportat", "type": "equity", "class": 1},
    {"code": "121", "name": "Profit sau pierdere", "type": "equity", "class": 1},
    {"code": "129", "name": "Repartizarea profitului", "type": "equity", "class": 1},
    {"code": "162", "name": "Credite bancare pe termen lung", "type": "liability", "class": 1},
    {"code": "167", "name": "Alte imprumuturi si datorii asimilate", "type": "liability", "class": 1},

    # Clasa 2 - Conturi de imobilizari
    {"code": "201", "name": "Cheltuieli de constituire", "type": "asset", "class": 2},
    {"code": "205", "name": "Concesiuni, brevete, licente", "type": "asset", "class": 2},
    {"code": "208", "name": "Alte imobilizari necorporale", "type": "asset", "class": 2},
    {"code": "211", "name": "Terenuri", "type": "asset", "class": 2},
    {"code": "212", "name": "Constructii", "type": "asset", "class": 2},
    {"code": "213", "name": "Instalatii tehnice si masini", "type": "asset", "class": 2},
    {"code": "214", "name": "Mobilier, aparatura birotica", "type": "asset", "class": 2},
    {"code": "261", "name": "Actiuni detinute la entitatile afiliate", "type": "asset", "class": 2},
    {"code": "280", "name": "Amortizari privind imobilizarile necorporale", "type": "asset", "class": 2},
    {"code": "281", "name": "Amortizari privind imobilizarile corporale", "type": "asset", "class": 2},

    # Clasa 3 - Conturi de stocuri si productie in curs
    {"code": "301", "name": "Materii prime", "type": "asset", "class": 3},
    {"code": "302", "name": "Materiale consumabile", "type": "asset", "class": 3},
    {"code": "303", "name": "Materiale de natura obiectelor de inventar", "type": "asset", "class": 3},
    {"code": "345", "name": "Produse finite", "type": "asset", "class": 3},
    {"code": "371", "name": "Marfuri", "type": "asset", "class": 3},
    {"code": "378", "name": "Diferente de pret la marfuri", "type": "asset", "class": 3},

    # Clasa 4 - Conturi de terti
    {"code": "401", "name": "Furnizori", "type": "liability", "class": 4},
    {"code": "403", "name": "Efecte de platit", "type": "liability", "class": 4},
    {"code": "404", "name": "Furnizori de imobilizari", "type": "liability", "class": 4},
    {"code": "408", "name": "Furnizori - facturi nesosite", "type": "liability", "class": 4},
    {"code": "411", "name": "Clienti", "type": "asset", "class": 4},
    {"code": "413", "name": "Efecte de primit de la clienti", "type": "asset", "class": 4},
    {"code": "418", "name": "Clienti - facturi de intocmit", "type": "asset", "class": 4},
    {"code": "421", "name": "Personal - salarii datorate", "type": "liability", "class": 4},
    {"code": "425", "name": "Avansuri acordate personalului", "type": "asset", "class": 4},
    {"code": "431", "name": "Asigurari sociale", "type": "liability", "class": 4},
    {"code": "437", "name": "Ajutor de somaj", "type": "liability", "class": 4},
    {"code": "441", "name": "Impozitul pe profit/venit", "type": "liability", "class": 4},
    {"code": "4423", "name": "TVA de plata", "type": "liability", "class": 4},
    {"code": "4424", "name": "TVA de recuperat", "type": "asset", "class": 4},
    {"code": "4426", "name": "TVA deductibila", "type": "asset", "class": 4},
    {"code": "4427", "name": "TVA colectata", "type": "liability", "class": 4},
    {"code": "4428", "name": "TVA neexigibila", "type": "asset", "class": 4},
    {"code": "444", "name": "Impozitul pe venituri de natura salariilor", "type": "liability", "class": 4},
    {"code": "456", "name": "Decontari cu actionarii", "type": "liability", "class": 4},
    {"code": "461", "name": "Debitori diversi", "type": "asset", "class": 4},
    {"code": "462", "name": "Creditori diversi", "type": "liability", "class": 4},
    {"code": "473", "name": "Decontari din operatii in curs de clarificare", "type": "asset", "class": 4},

    # Clasa 5 - Conturi de trezorerie
    {"code": "5121", "name": "Conturi curente la banci in lei", "type": "asset", "class": 5},
    {"code": "5124", "name": "Conturi curente la banci in valuta", "type": "asset", "class": 5},
    {"code": "5311", "name": "Casa in lei", "type": "asset", "class": 5},
    {"code": "5314", "name": "Casa in valuta", "type": "asset", "class": 5},
    {"code": "541", "name": "Acreditive", "type": "asset", "class": 5},
    {"code": "542", "name": "Avansuri de trezorerie", "type": "asset", "class": 5},

    # Clasa 6 - Conturi de cheltuieli
    {"code": "600", "name": "Cheltuieli cu materiile prime", "type": "expense", "class": 6},
    {"code": "601", "name": "Cheltuieli cu materialele consumabile", "type": "expense", "class": 6},
    {"code": "602", "name": "Cheltuieli cu materialele de natura ob. de inventar", "type": "expense", "class": 6},
    {"code": "604", "name": "Cheltuieli cu materialele nestocate", "type": "expense", "class": 6},
    {"code": "605", "name": "Cheltuieli cu energia si apa", "type": "expense", "class": 6},
    {"code": "607", "name": "Cheltuieli privind marfurile", "type": "expense", "class": 6},
    {"code": "611", "name": "Cheltuieli cu intretinerea si reparatiile", "type": "expense", "class": 6},
    {"code": "612", "name": "Cheltuieli cu redeventele, locatiile de gestiune", "type": "expense", "class": 6},
    {"code": "613", "name": "Cheltuieli cu primele de asigurare", "type": "expense", "class": 6},
    {"code": "621", "name": "Cheltuieli cu colaboratorii", "type": "expense", "class": 6},
    {"code": "622", "name": "Cheltuieli privind comisioanele si onorariile", "type": "expense", "class": 6},
    {"code": "623", "name": "Cheltuieli de protocol, reclama, publicitate", "type": "expense", "class": 6},
    {"code": "624", "name": "Cheltuieli cu transportul de bunuri si personal", "type": "expense", "class": 6},
    {"code": "625", "name": "Cheltuieli cu deplasari, detasari, transferari", "type": "expense", "class": 6},
    {"code": "626", "name": "Cheltuieli postale si taxe telecomunicatii", "type": "expense", "class": 6},
    {"code": "627", "name": "Cheltuieli cu serviciile bancare si asimilate", "type": "expense", "class": 6},
    {"code": "628", "name": "Alte cheltuieli cu serviciile executate de terti", "type": "expense", "class": 6},
    {"code": "635", "name": "Cheltuieli cu alte impozite, taxe", "type": "expense", "class": 6},
    {"code": "641", "name": "Cheltuieli cu salariile personalului", "type": "expense", "class": 6},
    {"code": "645", "name": "Cheltuieli privind asigurarile si protectia sociala", "type": "expense", "class": 6},
    {"code": "654", "name": "Pierderi din creante si debitori diversi", "type": "expense", "class": 6},
    {"code": "658", "name": "Alte cheltuieli de exploatare", "type": "expense", "class": 6},
    {"code": "665", "name": "Cheltuieli din diferente de curs valutar", "type": "expense", "class": 6},
    {"code": "666", "name": "Cheltuieli privind dobanzile", "type": "expense", "class": 6},
    {"code": "681", "name": "Cheltuieli cu amortizarile si provizioanele", "type": "expense", "class": 6},
    {"code": "691", "name": "Cheltuieli cu impozitul pe profit", "type": "expense", "class": 6},

    # Clasa 7 - Conturi de venituri
    {"code": "701", "name": "Venituri din vanzarea produselor finite", "type": "revenue", "class": 7},
    {"code": "702", "name": "Venituri din vanzarea semifabricatelor", "type": "revenue", "class": 7},
    {"code": "703", "name": "Venituri din vanzarea produselor reziduale", "type": "revenue", "class": 7},
    {"code": "704", "name": "Venituri din servicii prestate", "type": "revenue", "class": 7},
    {"code": "706", "name": "Venituri din redevente, locatii de gestiune", "type": "revenue", "class": 7},
    {"code": "707", "name": "Venituri din vanzarea marfurilor", "type": "revenue", "class": 7},
    {"code": "708", "name": "Venituri din activitati diverse", "type": "revenue", "class": 7},
    {"code": "711", "name": "Venituri aferente costurilor stocurilor de produse", "type": "revenue", "class": 7},
    {"code": "721", "name": "Venituri din productia de imobilizari necorporale", "type": "revenue", "class": 7},
    {"code": "722", "name": "Venituri din productia de imobilizari corporale", "type": "revenue", "class": 7},
    {"code": "758", "name": "Alte venituri din exploatare", "type": "revenue", "class": 7},
    {"code": "765", "name": "Venituri din diferente de curs valutar", "type": "revenue", "class": 7},
    {"code": "766", "name": "Venituri din dobanzi", "type": "revenue", "class": 7},
]


def get_default_accounts() -> list[dict]:
    """Return the standard Romanian chart of accounts for seeding a new organization."""
    return ROMANIAN_CHART_OF_ACCOUNTS
