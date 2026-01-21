# LAB 1 — REST Síncrono e Falha em Cascata (Checkout → Order → Payment)

Este repositório contém um laboratório prático para demonstrar:

- Comunicação **REST síncrona** entre serviços
- Propagação de falhas (erro/latência) em **cascata**
- Saturação por pouca concorrência (workers)

## Arquitetura (cadeia síncrona)

```text
Cliente (curl/Postman)
  -> checkout-service (porta 8080)
     -> order-service
        -> payment-service
```

## Pré-requisitos

- Linux
- Docker Engine
- Docker Compose (plugin `docker compose`)
- Git

Verifique:

```bash
docker --version
docker compose version
git --version
```

## Estrutura do repositório

```text
lab1-rest-cascata/
├── docker-compose.yml
├── .env.example
├── .env
├── scripts/
│   ├── request_ok.sh
│   └── parallel_10.sh
└── services/
    ├── checkout/
    ├── order/
    └── payment/
```

## Como executar

1) Clone o repositório:

```bash
git clone https://github.com/jvnetobr/lab-rest-cascata.git
cd lab1-rest-cascata
```

2) Crie o arquivo `.env` (base):

```bash
cp .env.example .env
```

3) Suba a stack:

> Importante: para garantir que alterações no `.env` sejam aplicadas, use sempre:
> `docker compose up -d --build --force-recreate`

```bash
docker compose up -d --build --force-recreate
docker compose ps
```

4) Acompanhar logs (recomendado em um terminal separado):

```bash
docker compose logs -f --tail=50 checkout order payment
```

## Testes rápidos

### Via script

```bash
./scripts/request_ok.sh
```

### Via curl

```bash
curl -s -X POST "http://localhost:8080/checkout" \
  -H "Content-Type: application/json" \
  -d '{"user_id":"u1","items":[{"sku":"p1","qty":1}],"amount":199.90}'
echo
```

### Carga paralela (para observar fila/saturação)

```bash
./scripts/parallel_10.sh
```

## Confirmar variáveis dentro dos containers

Use estes comandos para validar se o `.env` foi realmente aplicado no container:

```bash
docker compose exec payment  sh -lc 'printenv | egrep "PAYMENT_MODE|PAYMENT_DELAY_SECONDS"'
docker compose exec order    sh -lc 'printenv | egrep "PAYMENT_URL|ORDER_PAYMENT_TIMEOUT|ORDER_WORKERS"'
docker compose exec checkout sh -lc 'printenv | egrep "ORDER_URL|CHECKOUT_ORDER_TIMEOUT|CHECKOUT_WORKERS"'
```

## Evidências (para alunos)

Crie a estrutura:

```bash
mkdir -p evidencias/cenarioA evidencias/cenarioB evidencias/cenarioC evidencias/cenarioD
```

Para cada cenário, salve **prints** dentro da pasta correspondente contendo:

1) `printenv` do container (prova do cenário aplicado)  
2) Resultado do `curl` (ou `curl -i` para exibir o status code)  
3) Trecho de `docker compose logs` mostrando o evento principal (timeout/5xx/saturação)

Sugestão de nomes (por cenário):

- `01-env.png`
- `02-curl.png`
- `03-logs.png`

## Limpar ambiente

```bash
docker compose down
```

Opcional (remover imagens buildadas localmente):

```bash
docker compose down --rmi local
```