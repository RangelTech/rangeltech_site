# rangeltech_site

Site institucional da Rangel Tech (https://rangeltech.net): software house, consultoria e suporte.
Páginas estáticas em `public/` servidas por nginx (porta 8080, `/health`). As páginas são geradas por `python tools/build.py` (cabeçalho e rodapé únicos); editar o script, gerar e commitar o resultado.

- Ver local: `python -m http.server 8123 -d public`
- Release: `gh workflow run release.yml -f version=vX.Y.Z` (publica `image.tar.gz` + `release-manifest.json`)
- Deploy: só pelo `RangelTech/vps_rt_infra` (`deploy.yml`, service `rangeltech-site`)
