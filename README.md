# dependências
```{bash}
pip install --user rich prompt_toolkit requests
```

# instalar o script
```{bash}
install -m755 dkreg.py ~/.local/bin/dkreg
```

# variáveis opcionais (coloque no ~/.bashrc ou ~/.zshrc)
```{bash}
export DKREG_API="https://dev:5000"
export DKREG_PULL="registry.local:5000"
export DKREG_CACHE_TTL=300   # segundos até expirar o cache
export DKREG_HISTORY_MAX=50
```


**Fluxo completo:**

```
dkreg
  └─ carrega catálogo (cache ou API)
  └─ prompt fuzzy: repo > alp[ine]
  └─ prompt fuzzy: tag > lat[est]
  └─ inspeciona: digest · tamanho · layers · criada
  └─ menu: [1] pull  [2] clipboard  [3] pull+clipboard  [4] imprimir  [h] histórico
```
