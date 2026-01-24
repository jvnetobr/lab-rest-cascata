# LAB 1 — Comunicação Síncrona (REST) e Falha em Cascata
**Atividades A, B, C e D (roteiro didático + evidências)**

---

## Contexto do laboratório
Stack com 3 serviços (REST síncrono):

- **checkout-service** (porta **8080**) → **order-service** → **payment-service**

O objetivo é observar como **latência/erro** em downstream propagam para upstream (**falha em cascata**), incluindo o caso de **saturação** por poucos workers.

---

## Pré-requisitos e comandos base

### 1) Clonar o repositório
```bash
git clone <URL_DO_REPO>
cd lab1-rest-cascata
```

### 2) Criar o arquivo `.env`
```bash
cp .env.example .env
```

> Se precisar editar o `.env`, use `vim`:
```bash
vim .env
```

### 3) Subir/atualizar a stack (use sempre que mudar o `.env`)
```bash
docker compose up -d --build --force-recreate
docker compose ps
```

> **Observação:** em alguns ambientes, `docker compose restart` pode não aplicar variáveis novas do `.env`.
> O comando acima **recria os containers** e garante leitura das ENV atualizadas.

### 4) Acompanhar logs (deixe em um terminal separado)
```bash
docker compose logs -f --tail=50 checkout order payment
```

### 5) Teste básico (ou use o script `./scripts/request_ok.sh`)
```bash
curl -s -X POST "http://localhost:8080/checkout"   -H "Content-Type: application/json"   -d '{"user_id":"u1","items":[{"sku":"p1","qty":1}],"amount":199.90}'
echo
```

---

## Como confirmar as variáveis dentro dos containers (check obrigatório)
Use estes comandos para validar se o cenário realmente foi aplicado:

```bash
docker compose exec payment  sh -lc 'printenv | egrep "PAYMENT_MODE|PAYMENT_DELAY_SECONDS"'
docker compose exec order    sh -lc 'printenv | egrep "PAYMENT_URL|ORDER_PAYMENT_TIMEOUT|ORDER_WORKERS"'
docker compose exec checkout sh -lc 'printenv | egrep "ORDER_URL|CHECKOUT_ORDER_TIMEOUT|CHECKOUT_WORKERS"'
```

---

# Atividade A — Baseline: fluxo OK ponta a ponta (REST síncrono)

## Objetivo
Estabelecer a referência (baseline) do fluxo saudável. Mostrar claramente a cadeia síncrona:
**Cliente → checkout → order → payment**. Usar isso como comparação para os cenários com falha/latência.

## Preparação do cenário (editar `.env`)
1) Abra o arquivo `.env` e aplique exatamente estes valores:

```bash
vim .env

PAYMENT_MODE=ok
PAYMENT_DELAY_SECONDS=0
ORDER_PAYMENT_TIMEOUT=2
CHECKOUT_ORDER_TIMEOUT=3
ORDER_WORKERS=2
CHECKOUT_WORKERS=2
```

2) Recrie a stack para garantir aplicação das variáveis:

```bash
docker compose up -d --build --force-recreate
```

3) Confirme as variáveis dentro dos containers (obrigatório):

```bash
docker compose exec payment  sh -lc 'printenv | egrep "PAYMENT_MODE|PAYMENT_DELAY_SECONDS"'
docker compose exec order    sh -lc 'printenv | egrep "PAYMENT_URL|ORDER_PAYMENT_TIMEOUT|ORDER_WORKERS"'
docker compose exec checkout sh -lc 'printenv | egrep "ORDER_URL|CHECKOUT_ORDER_TIMEOUT|CHECKOUT_WORKERS"'
```

## Execução (o que fazer)
- Em um terminal, deixe os logs rodando:
  ```bash
  docker compose logs -f --tail=50 checkout order payment
  ```
- No outro terminal, dispare 1 requisição (ou use `./scripts/request_ok.sh`).
- Repita a mesma requisição 2 ou 3 vezes, só para mostrar consistência do comportamento.

---

# Atividade B — Latência no payment: lentidão → timeout no order → erro no checkout (cascata)

## Objetivo
Demonstrar que **latência é falha** quando ultrapassa timeout. Mesmo com `PAYMENT_MODE=ok`, o delay gera timeout no order
e o checkout falha em cascata.

## Preparação do cenário (editar `.env`)
1) Abra o arquivo `.env` e aplique exatamente estes valores:

```bash
vim .env

PAYMENT_MODE=ok
PAYMENT_DELAY_SECONDS=10
ORDER_PAYMENT_TIMEOUT=2
CHECKOUT_ORDER_TIMEOUT=3
ORDER_WORKERS=2
CHECKOUT_WORKERS=2
```

2) Recrie a stack para garantir aplicação das variáveis:

```bash
docker compose up -d --build --force-recreate
```

3) Confirme as variáveis dentro dos containers (obrigatório):

```bash
docker compose exec payment  sh -lc 'printenv | egrep "PAYMENT_MODE|PAYMENT_DELAY_SECONDS"'
docker compose exec order    sh -lc 'printenv | egrep "PAYMENT_URL|ORDER_PAYMENT_TIMEOUT|ORDER_WORKERS"'
docker compose exec checkout sh -lc 'printenv | egrep "ORDER_URL|CHECKOUT_ORDER_TIMEOUT|CHECKOUT_WORKERS"'
```

## Execução (o que fazer)
- Deixe os logs rodando em um terminal.
- Dispare 1 requisição no checkout (curl/Postman ou `./scripts/request_ok.sh`).
- Mostre o tempo de resposta e o código HTTP retornado ao cliente.
- Abra os logs e encontre o evento **payment_timeout** no order.

---

# Atividade C — Erro 500 no payment: falha explícita → propagação → cascata

## Objetivo
Demonstrar falha por erro explícito (**500**). Diferenciar claramente de timeout. Observar como o order converte 5xx do payment em **502**
e o checkout também falha.

## Preparação do cenário (editar `.env`)
1) Abra o arquivo `.env` e aplique exatamente estes valores:

```bash
vim .env

PAYMENT_MODE=error
PAYMENT_DELAY_SECONDS=0
ORDER_PAYMENT_TIMEOUT=2
CHECKOUT_ORDER_TIMEOUT=3
ORDER_WORKERS=2
CHECKOUT_WORKERS=2
```

2) Recrie a stack para garantir aplicação das variáveis:

```bash
docker compose up -d --build --force-recreate
```

3) Confirme as variáveis dentro dos containers (obrigatório):

```bash
docker compose exec payment  sh -lc 'printenv | egrep "PAYMENT_MODE|PAYMENT_DELAY_SECONDS"'
docker compose exec order    sh -lc 'printenv | egrep "PAYMENT_URL|ORDER_PAYMENT_TIMEOUT|ORDER_WORKERS"'
docker compose exec checkout sh -lc 'printenv | egrep "ORDER_URL|CHECKOUT_ORDER_TIMEOUT|CHECKOUT_WORKERS"'
```

## Execução (o que fazer)
- Deixe os logs rodando.
- Dispare 1 requisição no checkout.
- Mostre o código HTTP ao cliente e, nos logs, localize `pay_failed` (payment) e `payment_5xx` (order).

---

# Atividade D — Saturação: poucos workers + chamadas lentas = fila, lentidão e instabilidade (dominó real)

## Objetivo
Demonstrar o caso mais real: não precisa 500. Só latência + pouca concorrência já derruba a percepção do sistema.
Ensinar o conceito de saturação: **workers bloqueados aguardando downstream**.

## Preparação do cenário (editar `.env`)
1) Abra o arquivo `.env` e aplique exatamente estes valores:

```bash
vim .env

PAYMENT_MODE=ok
PAYMENT_DELAY_SECONDS=8
ORDER_PAYMENT_TIMEOUT=30
CHECKOUT_ORDER_TIMEOUT=30
ORDER_WORKERS=2
CHECKOUT_WORKERS=2
```

2) Recrie a stack para garantir aplicação das variáveis:

```bash
docker compose up -d --build --force-recreate
```

3) Confirme as variáveis dentro dos containers (obrigatório):

```bash
docker compose exec payment  sh -lc 'printenv | egrep "PAYMENT_MODE|PAYMENT_DELAY_SECONDS"'
docker compose exec order    sh -lc 'printenv | egrep "PAYMENT_URL|ORDER_PAYMENT_TIMEOUT|ORDER_WORKERS"'
docker compose exec checkout sh -lc 'printenv | egrep "ORDER_URL|CHECKOUT_ORDER_TIMEOUT|CHECKOUT_WORKERS"'
```

## Execução (o que fazer)
- Deixe logs rodando em um terminal.
- No outro terminal, gere carga paralela:
  ```bash
  ./scripts/parallel_10.sh
  ```
- Enquanto a carga roda, rode `docker stats` (opcional) para mostrar consumo e comportamento.
- Volte aos logs e mostre que poucas requisições entram por vez (limite de workers) e o restante fica aguardando.

---

# Evidências (entrega do aluno — padrão por cenário)
Crie as pastas:

```bash
mkdir -p evidencias/cenarioA evidencias/cenarioB evidencias/cenarioC evidencias/cenarioD
```

Para **cada cenário (A, B, C e D)**, salve prints dentro da pasta correspondente com estes nomes:

- `01-env.png`  → print do `printenv` (prova do cenário aplicado)
- `02-curl.png` → print do `curl -i` (mostrando **status code**)
- `03-logs.png` → print de um trecho curto do `docker compose logs` (evento principal)

Comandos úteis para tirar evidência (referência):

```bash
docker compose ps
docker compose exec payment sh -lc 'printenv | egrep "PAYMENT_MODE|PAYMENT_DELAY_SECONDS"'
curl -i -s -X POST "http://localhost:8080/checkout"   -H "Content-Type: application/json"   -d '{"user_id":"u1","items":[{"sku":"p1","qty":1}],"amount":199.90}'
docker compose logs --tail=50 checkout order payment
```

---

## Limpeza do ambiente
```bash
docker compose down
```

Opcional (remover imagens buildadas localmente):
```bash
docker compose down --rmi local
```