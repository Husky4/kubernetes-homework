1. Application overview: Brief description of the application and its components.
2. Architecture: Diagram showing the application components and their
communication.
3. Docker image creation: Instructions for building the Python image.
4. Kubernetes deployment: Instructions for deploying the application using the
Kubernetes manifests.
5. Load generation: 
First of all, I applied all the load-generator with it's default values:
Low load: 
    REQUEST_INTERVAL: "5"
  COMPUTE_DURATION: "1"
  CONCURRENT_REQUESTS: "1"
Medium load: 
    REQUEST_INTERVAL: "2"
  COMPUTE_DURATION: "3"
  CONCURRENT_REQUESTS: "3"
High load: 
  REQUEST_INTERVAL: "1"
  COMPUTE_DURATION: "10"
  CONCURRENT_REQUESTS: "10"
6. Resource management: 
Questions to be explained:
  6.1. What is the difference between CPU requests and CPU limits? A különbség az, hogy a CPU requests szolgál egy garantált minimumként a konténerek számára, míg a limits egy abszolút maximumot jelent. Ez alapján dönti el a kube-scheduler, melyik node-on fér el a konténer (pod).
  6.2. What happens when a container tries to consume more CPU than its limit? CPU throttling esetén az adott konténert szünetelteti a következő 100ms-os periódusig. De nem áll le és nem indul újra, csak lelassul.
  6.3. What happens when a container exceeds its memory limit? A konténer leállításra kerül. Ez azért van, mert a memória nem korlátozható lassítással, úgy, mint a CPU esetén. Deployment újraindíthatja, azonban ismétlődő leálláskor CrashLoopBackOff állapotba kerülhet. 
  6.4. Why are CPU requests important for HPA? A Horizontal Pod Autoscaling ez alapján tudja meghatározni mikor kell újabb pod-ot indítania. Ha nem lenne megadva a Deploymentben resources.requests.cpu, nem tudná kiszámolni a HPA kihasználtságot, így skálázni sem tudna.
  6.5. Which component should consume most of the CPU during the high-load experiment? A python-backend, hiszen ez végez CPU intenzív task-okat. A load-generator mindössze HTTP kéréseket küld a backend-nek, így ezek végzik a fő munkát. Ezt sikerült is megfigyelnem a python-backend pod-ok skálázódásával.
7. HPA: Explanation of the HPA configuration and demonstration of scaling.
8. Fault tolerance: Results of deleting and recreating Pods.
9. Helm: Instructions for installing, upgrading, and uninstalling the application.
10. Test results: Screenshots and terminal outputs demonstrating that the requirements
have been fulfilled.
