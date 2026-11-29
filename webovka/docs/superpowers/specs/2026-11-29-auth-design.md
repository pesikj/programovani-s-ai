# Přihlašování

Schválený návrh: účty Django se jménem a heslem, bez veřejné registrace. Správce vytváří účty příkazem createsuperuser. Všichni přihlášení uživatelé mohou pracovat se všemi případy. Nepřihlášený návštěvník nesmí číst ani měnit záznamy a přesměruje se na přihlášení. Po přihlášení se vrátí na původní místní stránku. Odhlášení probíhá přes POST s CSRF ochranou.

## Přístupy
Vestavěná autentizace Django využívá stávající framework a jeho správu hesel a relací; tento přístup uživatel schválil. Vlastní autentizace by zbytečně zdvojovala framework. Externí poskytovatel by vyžadoval další službu a konfiguraci.

Model Person zůstává samostatným vlastníkem případu; uživatelské účty neomezují viditelnost podle vlastníka. Hesla ani účty se nepřidávají do zdrojového kódu.
