#include .env
#export

CONTAINER_NAME = xpto-server
TAG            = amd64-1.2.5
NAME           = ivancarlos/xpto-server
REGISTRY       = registry.local:5000
IMAGE          = $(REGISTRY)/$(NAME):$(TAG)
DOCKER         = docker
DOCKER_COMPOSE = docker-compose

all: help

.PHONY: help
help:
	@printf "%s\n" "Useful targets:"
	@grep -E '^[a-zA-Z0-9_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m  make %-15s\033[0m %s\n", $$1, $$2}'

# ── ciclo de vida ──────────────────────────────────────────────────────────────

.PHONY: up
up: ## Sobe o servidor em background
	$(DOCKER_COMPOSE) up -d

.PHONY: down
down: ## Para e remove o container
	$(DOCKER_COMPOSE) down

.PHONY: restart
restart: ## Reinicia o container
	$(DOCKER_COMPOSE) restart

.PHONY: run
run: ## Sobe em foreground (ver logs direto)
	$(DOCKER_COMPOSE) up

# ── debug ──────────────────────────────────────────────────────────────────────

.PHONY: log
log: ## Segue os logs
	$(DOCKER_COMPOSE) logs -f

.PHONY: exec
exec: ## Abre shell no container
	$(DOCKER) exec -it $(CONTAINER_NAME) /bin/sh

.PHONY: shell
shell: ## Container descartável com shell (sem entrypoint)
	$(DOCKER) run --rm -it \
		-v $(PWD)/opt/sdk:/opt/sdk \
		-v $(PWD)/etc/sdk:/etc/sdk \
		-v $(PWD)/var/opt/sdk:/var/opt/sdk \
		--env-file .env \
		$(IMAGE) /bin/bash

# ── estado ─────────────────────────────────────────────────────────────────────

.PHONY: ps
ps: ## Lista containers
	$(DOCKER) ps -a

.PHONY: status
status: ## CPU/memória do container
	$(DOCKER) stats --no-stream \
		--format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}" \
		$(CONTAINER_NAME)

.PHONY: ip
ip: ## IP do container na rede docker
	@$(DOCKER) inspect \
		-f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' \
		$(CONTAINER_NAME)

.PHONY: info
info: ## Metadata e labels da imagem
	@echo "imagem : $(IMAGE)"
	@$(DOCKER) inspect --format \
		'id:      {{.Id}}\ncriada:  {{.Created}}\narq:     {{.Architecture}}\nos:      {{.Os}}' \
		$(IMAGE)

# ── rede ───────────────────────────────────────────────────────────────────────

.PHONY: net
net: ## Lista networks
	$(DOCKER) network ls

.PHONY: rm-network
rm-network: ## Remove networks não padrão (dry-run: só imprime)
	@$(DOCKER) network ls \
		| awk '$$2 !~ /^(bridge|host|none)$$/ && NR>1 {print "docker network rm "$$1}'
# ── imagem ─────────────────────────────────────────────────────────────────────

.PHONY: pull
pull: ## Baixa a imagem do registry
	$(DOCKER) pull $(IMAGE)

.PHONY: rmi
rmi: ## Remove a imagem local
	$(DOCKER) rmi $(IMAGE)

.PHONY: images
images:## lista imagens por Repository:Tag
	$(DOCKER) images --format "{{.Repository}}:{{.Tag}}"| sort

.PHONY: ls
ls: ## lista imagens por id
	$(DOCKER) images --format "{{.ID}}: {{.Repository}}"

# ── limpeza ────────────────────────────────────────────────────────────────────

.PHONY: stop
stop: ## Para o container
	$(DOCKER) stop $(CONTAINER_NAME)

.PHONY: rm
rm: ## Remove o container
	$(DOCKER) rm $(CONTAINER_NAME)

.PHONY: clean
clean: down ## Para e remove o container
	@$(DOCKER) images -q --filter "dangling=true" | xargs -r $(DOCKER) rmi -f

.PHONY: fix
fix: ## Remove imagens dangling
	@$(DOCKER) images -q --filter "dangling=true" | xargs -r $(DOCKER) rmi -f
