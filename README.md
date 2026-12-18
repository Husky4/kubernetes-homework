# Kubernetes Homework

## 1. Application overview

Jelen repository egy teljes, Helm segítségével telepíthető Kubernetes appot tartalmaz. Az applikáció célja, hogy egy Nginx frontend segítségével vezérelhető Python backend műveleteit hajtsa végre opcionálisan a felhasználó által paraméterezve. A Python backend megadott ideig hajt végre prímszám számlálást, majd véget ér, és visszaküldi az eredményt. 
Nginx: a webserver megvalósítása nginx segítségével történik, alapértelmezetten 1 darab replikával. Erre van építve egy `NodePort` service, amely alapértelmezetten a `32500`-as porton keresztül érhető el.
Python: a CPU intenzív feladat és az info, message, compute és health lekérdezésekhez szolgáltat hátteret. Ez alapértelmezetten az `5000`-es porton érhető el a klaszteren belül, és `ClusterIP` service van építve az alapértelmezetten 2 replikát tartalmazó deployment-re. Ez ki van egészítve egy `HorizontalPodAutoscaler`-rel, amely képes a CPU terhelésnek megfelelően skálázni a podok számát.
Helm: az applikációt egy Helm chart-on keresztül lehet telepíteni felhasználva a `deploy.sh` fájlt. Paraméterezhető is az app a `values.yaml` fájllal. Ennek teljes menete a dokumentáció későbbi fejezetében kerül kifejtésre.

## 2. Architecture

![alt text](./screenshots/Kubernetes-homework.png)

## 3. Docker image creation

A Docker képfájl elkészítéséhez a mellékelt Dockerfile, és az alábbi parancsok voltak szükségesek.
- `docker build -t python-backend .`
- `docker tag python-backend juhaszmarton05/python-backend:1.0`
- `docker push juhaszmarton05/python-backend:1.0`

Ezen lépésekkel a kész képfájl előállt a nyilvános repositoryban, és behúzható bármely projekhez. A későbbi, Helm chart segítségével történő telepítés során látható ennek sikeressége.

## 4. Kubernetes deployment

A projekt összes `.yaml` manifest fájlja megtalálható a `kubernetes-homework/helm/webapp/templates` könyvtárban. Itt testreszabható a működés (névterek, erőforrások, portok, stb.) a configmap fájlok módosításával (később a Helm használata miatt a `values.yaml` fájllal). A fájlok segítségével egyesével is üzembe helyezhetőek a Kubernetes objektumok, de a legegyszerűbb módszer a következő, feltételezve, hogy a felhasználó terminálja a repository gyökerében van.
- `cd ./helm/webapp/templates`
- `kubectl apply -f .`

Ekkor minden objektum létrejön egymás után. Az működés sikeressége ellenőrizhető a következőképpen:

- `kubectl get pods -n l3l2xn`

Amennyiben a podok lassabban, vagy egyáltalán nem jönnek létre, előfordulhat, hogy túlterhelt a klaszter (emiatt kényszerültem én is saját `k3s` klaszterben dolgozni).
A Helm chart teljes elkészítése után a `kubectl` parancsokat megelőzően szükség van a `helm template webapp ./helm/webapp --namespace l3l2xn` parancsra, amennyiben tisztán `deploy.sh` nélkül szándékozna a felhasználó telepíteni.

## 5. Load generation
Ebben a feladatban a `load-generator-configmap.yaml` fájl folytonos felülírásával tudtam változtatni a terhelést. Az alábbiakban látható minden egyes szint után a `HPA` állapota.

### Low load
Elsőként egy kisebb terhelésnek megfelelő paraméter-együttest választottam. Itt 10s-onként 1s hosszú számítást végezhetett a `load-generator`, egyszerre 1-et.

```yaml
REQUEST_INTERVAL: "10"
COMPUTE_DURATION: "1"
CONCURRENT_REQUESTS: "1"
```

![alt text](./screenshots/low_load.png)

### Medium load

Ezt követően egy közepes terhelésnek megfelelő paraméter-együttest választottam. Itt 5s-onként 2s hosszú számítást végezhetett a `load-generator`, egyszerre 2-t.

```yaml
REQUEST_INTERVAL: "5"
COMPUTE_DURATION: "2"
CONCURRENT_REQUESTS: "2"
```

![alt text](./screenshots/medium_load.png)

### High load

Végül egy nagy terhelésnek megfelelő paraméter-együttest választottam. Itt 1s-onként 5s hosszú számítást végezhetett a `load-generator`, egyszerre 5-öt.
```yaml
REQUEST_INTERVAL: "1"
COMPUTE_DURATION: "5"
CONCURRENT_REQUESTS: "5"
```

![alt text](./screenshots/high_load.png)

## 6. Resource management

- **What is the difference between CPU requests and CPU limits?**  
  A különbség az, hogy a CPU requests szolgál egy garantált minimumként a konténerek számára, míg a limits egy abszolút maximumot jelent. Ez alapján dönti el a `kube-scheduler`, melyik node-on fér el a konténer (pod).
- **What happens when a container tries to consume more CPU than its limit?**  
  CPU throttling esetén az adott konténert szünetelteti a következő 100ms-os periódusig. De nem áll le és nem indul újra, csak lelassul.
- **What happens when a container exceeds its memory limit?**  
  A konténer leállításra kerül. Ez azért van, mert a memória nem korlátozható lassítással, úgy, mint a CPU esetén. Deployment újraindíthatja, azonban ismétlődő leálláskor `CrashLoopBackOff` állapotba kerülhet.
- **Why are CPU requests important for HPA?**  
  A Horizontal Pod Autoscaling ez alapján tudja meghatározni mikor kell újabb pod-ot indítania. Ha nem lenne megadva a Deploymentben `resources.requests.cpu`, nem tudná kiszámolni a HPA kihasználtságot, így skálázni sem tudna.
- **Which component should consume most of the CPU during the high-load experiment?**  
  A `python-backend`, hiszen ez végez CPU intenzív task-okat. A `load-generator` mindössze HTTP kéréseket küld a backend-eknek, így ezek végzik a fő munkát. Ezt sikerült is megfigyelnem a `python-backend` pod-ok skálázódásával.

## 7. HPA

A HPA (`python-hpa`) beállításakor követtem a specifikációt: a minimum replikaszámot 2-re, a maximumot 5-re állítottam, 50%-os cél CPU-kihasználtsággal. A szabály a `python-backend` Deploymentre vonatkozik az `l3l2xn` névtérben. A CPU requests adja meg a garantált minimális CPU-erőforrást a konténerek számára, és a HPA is ehhez viszonyítja a tényleges használatot: ha a futó Podok átlagos CPU-fogyasztása meghaladja a CPU requests 50%-át (az alapértelmezett ±10%-os toleranciasáv felett), a HPA felfelé skálázza a replikaszámot. A terhelés csökkenésekor a visszaskálázás az alapértelmezett 5 perces stabilizációs ablak letelte után történik meg. A mellékelt ábrák a három tesztesetet mutatják be.

### Experiment A – Minimum replica count

![alt text](./screenshots/hpa_minimum.png)

### Experiment B – Scale up

![alt text](./screenshots/hpa_scale_up.png)

### Experiment C – Scale down

![alt text](./screenshots/hpa_scale_down.png)

## 8. Fault tolerance

### Python backend recovery

![alt text](./screenshots/python_recovery_1.png)
![alt text](./screenshots/python_recovery_2.png)

### Nginx frontend recovery

![alt text](./screenshots/nginx_recovery.png)

### Questions

- **What is the role of a Deployment?**  
  A Deployment deklaratívan kezeli az alkalmazás kívánt állapotát: meghatározza, melyik képfájlból (image), milyen erőforrás-beállításokkal és hány példányban fussanak a Podok. A háttérben ReplicaSeteken keresztül gondoskodik a skálázásról, az öngyógyításról, valamint a leállás nélküli frissítésekről és visszaállításokról.
- **What is the role of a ReplicaSet?**  
  A ReplicaSet a Deployment által kezelt egység, amelynek az a feladata, hogy egy adott időpontban mindig pontosan a megadott számú azonos Pod-replika fusson. Törlés vagy hiba esetén újat indít, túlzott szám esetén pedig leállítja a felesleget.
- **What is the role of a Service?**  
  A Service stabil hálózati végpontot és terheléselosztást biztosít egy vagy több Pod elé, akkor is, ha azok újraindulásakor megváltozik az IP-címük. A négy típusa közül a `ClusterIP`-t (csak a klaszteren belül elérhető közös IP) és a `NodePort`-ot (kívülről is elérhető port a node-okon) használtam a feladat során.
- **Why does deleting a Pod not permanently break the application?**  
  Egy Pod törlésekor a Deployment által felügyelt ReplicaSet azonnal észleli, hogy a futó példányszám a kívánt érték alá esett, és elindít egy új Podot a helyére. Eközben a Service automatikusan a többi, még működő Podra irányítja a forgalmat, így az alkalmazás elérhető marad.
- **What happens to the HPA replica count when a Python Pod is deleted?**  
  A HPA által nyilvántartott kívánt replikaszám nem csökken, csak a ténylegesen futó Podok száma esik vissza átmenetileg eggyel, ezért a ReplicaSet azonnal elindít egy pót-Podot.

## 9. Configuration and application updates

### Update Nginx configuration

![alt text](./screenshots/update_nginx.png)

### Update the Python application

![alt text](./screenshots/update_python.png)

### Update load-generator configuration

![alt text](./screenshots/load-generator_update.png)

## 10. Helm

Elsőként létrehoztam a `values.yaml` fájlt. Ebben helyet kaptak a korábbi manifest fájlok elnevezései alapján a behelyettesítendő értékek. Ezt követően hivatkozások segítségével minden manifest fájlt módosítottam. A `deploy.sh` fájlban helyet kapott a Helm jelenlétének ellenőrzését végző kód. A következő hibaüzenet jelenik meg, ha nincsen jelen a gépen:

![alt text](./screenshots/helm_error.png)

Amennyiben a Helm telepítve van, feltelepíthető a webapp.

### Az applikáció installálásának menete

- `helm lint ./helm/webapp` paranccsal a megfelelő fájlok meglétének ellenőrzése.
- `helm template webapp ./helm/webapp --namespace l3l2xn` a teljes behelyettesítés vizsgálata minden manifest fájlban.
- `./deploy.sh` indítása.
- `helm status webapp -n l3l2xn` státuszellenőrzés.

![alt text](./screenshots/helm_status.png)

- `helm list -n l3l2xn` alapadatok listázása. Itt látszik, hogy "webapp" lett a neve és az "l3l2xn" névtérben jött létre, valamint a státusza "deployed".

![alt text](./screenshots/helm_list.png)

- A `values.yaml` módosítása és `helm upgrade` pedig így zajlott. Itt a minimum replikaszámot 5-re módosítottam, így tehát alacsony terhelés esetén is létrejött 5 darab pod a `python-backend` podokból.

![alt text](./screenshots/helm_upgrade.png)

Az upgrade azonnal megtörtént, ráadásul a korábbi kevesebb podot egészítette ki újabbakkal, ahelyett, hogy mindent leállított volna. Tehát zavartalanul működhetnek azok az objektumok, amelyek eddig is működtek, és újak indulnak, hogy a kívánt állapot (desired state) fenn tudjon maradni az új `values.yaml` mellett is. Egy másik tesztben visszaállítottam a maximum replika számot 5-re, a minimumot 2-re, ekkor törlődtek az újonnan létrejött podok.

![alt text](./screenshots/helm_downgrade.png)

- `helm uninstall webapp -n l3l2xn` paranccsal letörölhető az app.
Ekkor a létrehozott névtér nem törlődik, hiszen az a `deploy.sh`-ban lett létrehozva a `--create-namespace` opcióval. A névtér megléte a `kubectl get namespaces` parancs segítségével ellenőrizhető. Minden más objektum egytől egyig törlődik, beleértve a Podokat, Deployment-eket, Service-eket, ConfigMap-eket, és a HPA-t.

![alt text](./screenshots/uninstall_helm.png)

## 11. Test results

- **Access the frontend**  
  ![alt text](./screenshots/access_frontend.png)
- **Call `/api/message`**  
  ![alt text](./screenshots/message.png)
- **Call `/api/info` repeatedly**  
  ![alt text](./screenshots/message_repeat.png)
- **Call `/api/compute`**  
  ![alt text](./screenshots/compute.png)
- **Inspect backend replicas**  
  ![alt text](./screenshots/inspect_backend.png)
- **Inspect resource consumption**  
  ![alt text](./screenshots/resource_consumption.png)
- **Increase load-generator workload**  
  ![alt text](./screenshots/resource_increase.png)
- **Observe HPA**  
  ![alt text](./screenshots/observe_hpa.png)
- **Reduce generated load**  
  ![alt text](./screenshots/reduce_load.png)
- **Delete a Python Pod**  
  ![alt text](./screenshots/delete_python.png)
- **Delete the Nginx Pod**
  ![alt text](./screenshots/delete_nginx.png)
- **Change a ConfigMap**  
  ![alt text](./screenshots/load-generator_update.png)
- **Upgrade a Python image**  
  ![alt text](./screenshots/update_python.png)
- **Deploy using Helm**  
  ![alt text](./screenshots/helm_deploy.png)
- **Upgrade using Helm**  
  ![alt text](./screenshots/helm_upgrade.png)
- **Uninstall using Helm**  
  ![alt text](./screenshots/uninstall_helm.png)