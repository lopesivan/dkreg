CONTAINER_NAME = xpto-server
TAG            = amd64-1.2.5
NAME           = ivancarlos/xpto-server
REGISTRY       = registry.local:5000
IMAGE          = $(REGISTRY)/$(NAME):$(TAG)
DOCKER         = docker

all: help

.PHONY: help
help:
	@printf "%s\n" "Useful targets:"
	@grep -E '^[a-zA-Z0-9_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m  make %-15s\033[0m %s\n", $$1, $$2}'

# ── container ──────────────────────────────────────────────────────────────────

.PHONY: run
run: ## Sobe o container em background
	$(DOCKER) run -d --name $(CONTAINER_NAME) $(IMAGE)

.PHONY: stop
stop: ## Para o container
	$(DOCKER) stop $(CONTAINER_NAME)

.PHONY: start
start: ## Inicia container parado
	$(DOCKER) start $(CONTAINER_NAME)

.PHONY: restart
restart: ## Reinicia o container
	$(DOCKER) restart $(CONTAINER_NAME)

.PHONY: rm
rm: ## Remove o container (parado)
	$(DOCKER) rm $(CONTAINER_NAME)

.PHONY: clean
clean: stop rm ## Para e remove o container

.PHONY: exec
exec: ## Abre shell no container
	$(DOCKER) exec -it $(CONTAINER_NAME) /bin/sh

.PHONY: log
log: ## Segue os logs do container
	$(DOCKER) logs -f $(CONTAINER_NAME)

.PHONY: pause
pause: ## Pausa o container
	$(DOCKER) pause $(CONTAINER_NAME)

.PHONY: unpause
unpause: ## Despausa o container
	$(DOCKER) unpause $(CONTAINER_NAME)

# ── imagem ─────────────────────────────────────────────────────────────────────

.PHONY: pull
pull: ## Baixa a imagem do registry
	$(DOCKER) pull $(IMAGE)

.PHONY: rmi
rmi: ## Remove a imagem local
	$(DOCKER) rmi $(IMAGE)

.PHONY: inspect
inspect: ## Inspeciona labels e metadata da imagem
	@echo "=== imagem ==="
	@$(DOCKER) inspect --format \
		'id:       {{.Id}}\ncriada:   {{.Created}}\narq:      {{.Architecture}}\nos:       {{.Os}}\ncmd:      {{.Config.Cmd}}\nentrypt:  {{.Config.Entrypoint}}' \
		$(IMAGE)
	@echo "=== labels ==="
	@$(DOCKER) inspect --format '{{range $$k,$$v := .Config.Labels}}  {{$$k}} = {{$$v}}\n{{end}}' $(IMAGE)

.PHONY: info
info: ## Mostra imagem ativa, tag e digest
	@echo "imagem : $(IMAGE)"
	@$(DOCKER) images --no-trunc --format "digest: {{.Digest}}" $(REGISTRY)/$(NAME) 2>/dev/null || true

# ── estado ─────────────────────────────────────────────────────────────────────

.PHONY: ps
ps: ## Todos os containers (rodando ou parados)
	$(DOCKER) ps -a

.PHONY: status
status: ## CPU e memória de todos os containers
	$(DOCKER) stats --all --no-stream \
		--format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}"

.PHONY: ip
ip: ## IP dos containers em execução
	@$(DOCKER) ps -q \
		| xargs $(DOCKER) inspect \
			--format '{{.Name}}: {{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' \
		| sed 's|^/||'

# ── limpeza geral ──────────────────────────────────────────────────────────────

.PHONY: stop-all
stop-all: ## Para todos os containers em execução
	@$(DOCKER) ps -q | xargs -r $(DOCKER) stop

.PHONY: rm-all
rm-all: ## Remove todos os containers parados
	@$(DOCKER) ps -aq -f status=exited | xargs -r $(DOCKER) rm

.PHONY: fix
fix: ## Remove imagens dangling (sem tag)
	@$(DOCKER) images -q --filter "dangling=true" | xargs -r $(DOCKER) rmi -f

# ── rede ───────────────────────────────────────────────────────────────────────

.PHONY: net
net: ## Lista networks
	$(DOCKER) network ls

.PHONY: rm-network
rm-network: ## Remove networks não padrão (dry-run: só imprime)
	@$(DOCKER) network ls \
		| awk '$$2 !~ /^(bridge|host|none)$$/ && NR>1 {print "docker network rm "$$1}'
