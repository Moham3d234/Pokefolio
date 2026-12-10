# Pokefolio

ECS781P Cloud Computing – Group 8

Pokefolio tracks your Pokémon cards. Add the cards you own and what you paid, and it shows what they're worth now and your profit.

**Uses:** Flask, Cloud SQL (PostgreSQL), TCGdex API, Cloud Run, Kubernetes (GKE).

## Run locally
```bash
pip install -r requirements.txt
python app.py
```
Open http://localhost:8080

## Deploy
**Cloud Run:**
```bash
gcloud run deploy pokefolio --source . --region europe-west2 --add-cloudsql-instances pokefolio-517017:europe-west2:pokefolio-db
```

**Kubernetes:**
```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/hpa.yaml
```
Scaling test: `kubectl apply -f k8s/load-generator.yaml`, then watch with `kubectl get hpa -w`.

Passwords and keys are kept in Cloud Run settings and Kubernetes secrets, not in the code.
