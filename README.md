# Pokefolio

ECS781P Cloud Computing – Group 8

Pokefolio tracks your Pokémon cards. Add the cards you own and what you paid, and it shows what they're worth now and your profit.

**Uses:** Flask, Cloud SQL (PostgreSQL), TCGdex API, Cloud Run, Kubernetes (GKE).

**Live app:** https://pokefolio-659146663846.europe-west2.run.app

## How to use it
1. Open the app and click **Register**. Make an account with a username and password.
2. **Log in**.
3. Click **Search cards** and type a card name, for example `pikachu`.
4. Pick a card and add it to your collection with the price you paid.
5. Go to your **Collection** to see each card's price now and your profit or loss.
6. You can **edit**, **delete** or **sell** a card from the collection.
7. Click **Log out** when you're done.

## How to use the API
You need to log in first for the collection routes. Example with curl:
```bash
# register
curl -X POST https://pokefolio-659146663846.europe-west2.run.app/api/register -H "Content-Type: application/json" -d '{"username":"ash","password":"pikachu123"}'

# log in (saves the login cookie)
curl -c cookies.txt -X POST https://pokefolio-659146663846.europe-west2.run.app/api/login -H "Content-Type: application/json" -d '{"username":"ash","password":"pikachu123"}'

# search cards
curl "https://pokefolio-659146663846.europe-west2.run.app/api/cards/search?name=pikachu"

# add a card
curl -b cookies.txt -X POST https://pokefolio-659146663846.europe-west2.run.app/api/holdings -H "Content-Type: application/json" -d '{"card_id":"base1-58","buy_price":20}'

# see your cards
curl -b cookies.txt https://pokefolio-659146663846.europe-west2.run.app/api/holdings
```

## How to deploy
**Cloud Run:**
```bash
gcloud run deploy pokefolio --source . --region europe-west2 --add-cloudsql-instances pokefolio-517017:europe-west2:pokefolio-db
```
Set `DATABASE_URL`, `SECRET_KEY` and `CREATE_TABLES_ON_START=false` in Cloud Run's settings.

**Kubernetes:**
```bash
gcloud container clusters create-auto pokefolio-cluster --region europe-west2
gcloud builds submit --tag europe-west2-docker.pkg.dev/pokefolio-517017/pokefolio/pokefolio:v1 .
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/hpa.yaml
kubectl get service pokefolio-service
```
The last command shows the public IP. Open it in a browser.

**Test the autoscaling:**
```bash
kubectl apply -f k8s/load-generator.yaml
kubectl get hpa -w
kubectl delete -f k8s/load-generator.yaml
```
Pods go up from 1 to 6 under load, then back down.

Passwords and keys are kept in Cloud Run settings and Kubernetes secrets, not in the code.
