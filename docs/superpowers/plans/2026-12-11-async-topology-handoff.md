# API REST delle topologie: stato per riprendere il lavoro

Aggiornato il 15 dicembre 2026. Questo documento registra quanto implementato e
discusso; non autorizza automaticamente ulteriori modifiche, commit o push.

## Obiettivo e vincoli

- Introdurre API REST per registrare separatamente topologie, equipment e gli
  altri input GNPy. Il primo passo autorizzato è soltanto la POST asincrona delle
  topologie con il minimo supporto necessario per consultarne l'esito.
- Usare Superpowers e Ponytail, mantenendo l'implementazione minimale.
- Non modificare il repository GNPy.
- Non usare il prefisso `codex/` nei branch.
- Conservare il formato degli errori già utilizzato dall'API.

## Stato Git

- Branch della feature: `async-topology-post`, basato su `support-gnpy-3`.
- Il 15 dicembre l'utente ha chiesto di salvare la feature in un commit locale
  su questo branch e tornare al commit del supporto GNPy 3. Non inviare questa
  feature a Gerrit. Controllare lo stato Git per il branch attualmente aperto.
- Il supporto GNPy 3.0.1 è già stato pubblicato su `support-gnpy-3`, commit
  `d7357e071c2d3f07aeb78e456433671108c8776b`; la relativa CI era verde:
  https://github.com/Telecominfraproject/oopt-gnpy-api/actions/runs/48564317799
- Il progetto contiene molti file non tracciati di esperimenti precedenti, anche
  MCP/Ollama: non includerli automaticamente nei commit e non cancellarli.
- `samples/rest_example.py` risulta modificato: non è tra gli otto file della
  feature topologie elencati sotto. Verificare la modifica prima di intervenire.
- Gli altri documenti attualmente presenti in `docs/superpowers/` riguardano
  vecchi esperimenti MCP e non descrivono questa feature.

## Comportamento implementato

1. `POST /api/v1.0/topologies` accetta un JSON di topologia YANG oppure legacy.
   Restituisce `202 Accepted`, ID dell'operazione, stato `pending` e header
   `Location` con l'URL dell'operazione.
2. FastAPI avvia la validazione in background dopo l'invio della risposta.
   La conversione/validazione è affidata a `yang_to_legacy` di GNPy.
   Non vengono costruita la rete né verificate le disponibilità degli equipment.
3. `GET /api/v1.0/operations/{operation_id}` restituisce lo stato
   `pending`, `running`, `completed` o `failed`.
4. A completamento riuscito viene creato un ID distinto per la topologia;
   l'operazione espone `topology_id` e l'URL `resource`.
5. `GET /api/v1.0/topologies/{topology_id}` restituisce il JSON originale.
6. A validazione fallita non viene creata una topologia. L'operazione contiene
   un errore nel formato esistente: `code`, `message`, `description`.
   Errori di input noti producono un errore registrato con codice 400;
   errori inattesi un errore generico con codice 500. Il monitor dell'operazione
   resta consultabile; quei codici sono nell'esito registrato.
7. Risorse e operazioni inesistenti restituiscono HTTP 404 nel formato esistente.
8. Swagger offre esempi selezionabili di topologia YANG e legacy.

La scelta di ID distinti separa il lavoro asincrono dalla risorsa risultante;
non è un obbligo del protocollo. Il polling GET è la soluzione scelta:
RFC 9110, sezione 15.3.3, raccomanda un riferimento a un monitor dello stato,
ma non impone polling, intervalli o uno specifico endpoint.

## File della feature

Modificati:

- `README.md`: uso e limiti della registrazione asincrona.
- `gnpyapi/core/__init__.py`: registrazione delle route.

Nuovi:

- `gnpyapi/core/route/topology_route.py`
- `gnpyapi/core/service/topology_service.py`
- `gnpyapi/exampledata/topology_example.json`
- `tests/test_topology_api.py`
- `tests/data/req/topology_example.json`
- `tests/data/req/legacy/topology_example.json`

Questo documento è un ulteriore file di contesto, separato dagli otto file della
feature. Non è stato eseguito alcun `git add` per salvarlo.

## Memoria e indipendenza dal protocollo

- `TopologyService` conserva topologie e operazioni in due dizionari protetti
  da un lock. Conserva JSON, non reti GNPy già costruite.
- Lo stato è locale al processo: usare un solo worker. Al riavvio si perde tutto.
- Non ci sono ancora scadenza, cancellazione o limiti: la memoria può crescere
  con il numero e la dimensione delle richieste. È un limite noto.
- La logica è separata dalle route, ma il servizio dipende ancora dai gestori
  degli errori HTTP e decodifica il loro corpo JSON.
- L'avvio in background è gestito dalla route tramite `BackgroundTasks`.
- Per riutilizzare la logica da gRPC o MCP servirà separare gli errori dal
  protocollo e condividere il servizio e l'esecuzione tra le interfacce.
  Non occorre riscrivere tutta la logica. Queste modifiche non sono implementate.

## Decisioni ancora aperte

- L'utente non ha deciso se le risorse debbano sopravvivere ai riavvii.
- Nessun database è stato scelto o autorizzato come requisito.
- Limiti alla dimensione delle richieste e al numero di risorse sono stati
  suggeriti, ma non approvati né implementati.
- La separazione degli errori HTTP è stata suggerita, ma non ancora richiesta.
- Equipment, extra-configs, sim-params, spectrum e gli altri input non hanno
  nuove API di registrazione in questa feature.

## Verifiche già eseguite

Prima del salvataggio di questo documento, l'implementazione è stata verificata
in una copia pulita, escludendo gli esperimenti non tracciati:

- 36 test passati con Python 3.11.
- 36 test passati con Python 3.12 e coverage.
- Documentazione e lint passati.
- Verificata inclusione dei nuovi moduli e del JSON negli archivi wheel e sdist.
- Revisione del codice: corretto un caso di input legacy malformato che causava
  un errore interno invece di un errore di input; aggiunti i test di regressione.
- Nessuna CI remota eseguita per questa feature, che non è stata pubblicata.

I test coprono i due formati, input malformati, errori inattesi, risorse assenti,
Swagger e l'invio della risposta prima della validazione in background.
Nella directory di lavoro evitare una raccolta pytest indiscriminata: include
anche script di vecchi esperimenti non tracciati. Usare i test della feature o
una copia pulita per la suite completa.

## Ripresa in una nuova sessione

Leggere questo documento, `README.md`, lo stato Git e i file della feature prima
di modificare il codice. Distinguere le proposte dalle decisioni approvate.
`AGENTS.md` del branch della feature richiede la lettura di questo documento
all'inizio di una nuova sessione. Sul branch GNPy 3 questi file potrebbero non
essere presenti: recuperarli dal branch `async-topology-post` se necessario.
