1. Application overview: Brief description of the application and its components.
2. Architecture: Diagram showing the application components and their
communication.
3. Docker image creation: Instructions for building the Python image.
4. Kubernetes deployment: Instructions for deploying the application using the
Kubernetes manifests.
5. Load generation: 
First of all, I applied all the load-generator with it's default values:
Low load: 
    REQUEST_INTERVAL: "10"
  COMPUTE_DURATION: "1"
  CONCURRENT_REQUESTS: "1"
![alt text](./screenshots/low_load.png)
Medium load: 
    REQUEST_INTERVAL: "5"
  COMPUTE_DURATION: "2"
  CONCURRENT_REQUESTS: "2"
![alt text](./screenshots/medium_load.png)
High load: 
  REQUEST_INTERVAL: "1"
  COMPUTE_DURATION: "5"
  CONCURRENT_REQUESTS: "5"
![alt text](./screenshots/high_load.png)
6. Resource management: 
Questions to be explained:
  6.1. What is the difference between CPU requests and CPU limits? A különbség az, hogy a CPU requests szolgál egy garantált minimumként a konténerek számára, míg a limits egy abszolút maximumot jelent. Ez alapján dönti el a kube-scheduler, melyik node-on fér el a konténer (pod).
  6.2. What happens when a container tries to consume more CPU than its limit? CPU throttling esetén az adott konténert szünetelteti a következő 100ms-os periódusig. De nem áll le és nem indul újra, csak lelassul.
  6.3. What happens when a container exceeds its memory limit? A konténer leállításra kerül. Ez azért van, mert a memória nem korlátozható lassítással, úgy, mint a CPU esetén. Deployment újraindíthatja, azonban ismétlődő leálláskor CrashLoopBackOff állapotba kerülhet. 
  6.4. Why are CPU requests important for HPA? A Horizontal Pod Autoscaling ez alapján tudja meghatározni mikor kell újabb pod-ot indítania. Ha nem lenne megadva a Deploymentben resources.requests.cpu, nem tudná kiszámolni a HPA kihasználtságot, így skálázni sem tudna.
  6.5. Which component should consume most of the CPU during the high-load experiment? A python-backend, hiszen ez végez CPU intenzív task-okat. A load-generator mindössze HTTP kéréseket küld a backend-nek, így ezek végzik a fő munkát. Ezt sikerült is megfigyelnem a python-backend pod-ok skálázódásával.
7. HPA: Explanation of the HPA configuration and demonstration of scaling.
A HPA (python-hpa) beállításakor követtem a specifikációt: a minimum replikaszámot 2-re, a maximumot 5-re állítottam, 50%-os cél CPU-kihasználtsággal. A szabály a python-backend Deploymentre vonatkozik az l3l2xn névtérben. A CPU requests adja meg a garantált minimális CPU-erőforrást a konténerek számára, és a HPA is ehhez viszonyítja a tényleges használatot: ha a futó Podok átlagos CPU-fogyasztása meghaladja a CPU requests 50%-át (az alapértelmezett ±10%-os toleranciasáv felett), a HPA felfelé skálázza a replikaszámot. A terhelés csökkenésekor a visszaskálázás az alapértelmezett 5 perces stabilizációs ablak letelte után történik meg. A mellékelt ábrák a három tesztesetet mutatják be.
- Experiment A – Minimum replica count
![alt text](./screenshots/hpa_minimum.png)
- Experiment B – Scale up
![alt text](./screenshots/hpa_scale_up.png)
- Experiment C – Scale down
![alt text](./screenshots/hpa_scale_down.png)
8. Fault tolerance: Results of deleting and recreating Pods.
Python backend: http://127.0.0.1:32500/api/info
Nginx: http://127.0.0.1:32500
Python backend recovery
![alt text](./screenshots/python_recovery_1.png)
![alt text](./screenshots/python_recovery_2.png)
Nginx frontend recovery
![alt text](./screenshots/nginx_recovery.png)
- What is the role of a Deployment?
A Deployment deklaratívan kezeli az alkalmazás kívánt állapotát: meghatározza, melyik képfájlból (image), milyen erőforrás-beállításokkal és hány példányban fussanak a Podok. A háttérben ReplicaSeteken keresztül gondoskodik a skálázásról, az öngyógyításról, valamint a leállás nélküli frissítésekről és visszaállításokról.
- What is the role of a ReplicaSet?
A ReplicaSet a Deployment által kezelt egység, amelynek az a feladata, hogy egy adott időpontban mindig pontosan a megadott számú azonos Pod-replika fusson. Törlés vagy hiba esetén újat indít, túlzott szám esetén pedig leállítja a felesleget.
- What is the role of a Service?
A Service stabil hálózati végpontot és terheléselosztást biztosít egy vagy több Pod elé, akkor is, ha azok újraindulásakor megváltozik az IP-címük. A négy típusa közül a ClusterIP-t (csak a klaszteren belül elérhető közös IP) és a NodePort-ot (kívülről is elérhető port a node-okon) használtam a feladat során.
- Why does deleting a Pod not permanently break the application?
Egy Pod törlésekor a Deployment által felügyelt ReplicaSet azonnal észleli, hogy a futó példányszám a kívánt érték alá esett, és elindít egy új Podot a helyére. Eközben a Service automatikusan a többi, még működő Podra irányítja a forgalmat, így az alkalmazás elérhető marad.
- What happens to the HPA replica count when a Python Pod is deleted?
A HPA által nyilvántartott kívánt replikaszám nem csökken, csak a ténylegesen futó Podok száma esik vissza átmenetileg eggyel, ezért a ReplicaSet azonnal elindít egy pót-Podot.
9. Configuration and application updates
- Update Nginx configuration
![alt text](./screenshots/nginx_recovery.png)
- Update the Python application
![alt text](./screenshots/python_recovery_1.png)
![alt text](./screenshots/python_recovery_2.png)
- Update load-generator configuration
![alt text](./screenshots/load-generator_update.png)
10. Helm: Instructions for installing, upgrading, and uninstalling the application.

11. Test results: Screenshots and terminal outputs demonstrating that the requirements
have been fulfilled.
