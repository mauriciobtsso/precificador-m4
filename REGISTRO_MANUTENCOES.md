

## 03/12/2026 — Simulação concorrente e análise da migração GIN

### Simulação concorrente do pool

Foi executada uma carga local controlada com 16 workers e 80 requisições simultâneas para `/catalogo/?q=produto`, usando banco SQLite temporário apenas para exercitar o ciclo HTTP e a concorrência da aplicação. O resultado foi:

- 80 requisições concluídas;
- 80 respostas HTTP 200;
- 0 exceções;
- latência mínima: 22,76 ms;
- latência média: 154,91 ms;
- p95 local: 576,82 ms;
- máximo: 781,40 ms;
- tempo total de parede: 787,44 ms.

A configuração efetiva preparada para PostgreSQL também foi instanciada sem conexão externa e conferida: `pool_size=5`, `max_overflow=2`, `pool_timeout=15`, `pool_recycle=1800` e `pool_pre_ping=True`.

Essa simulação valida a ausência de falhas de concorrência no ciclo da aplicação e os parâmetros do engine, mas não substitui um teste contra o Aiven: o Sandbox não possui `DATABASE_URL` de produção e o SQLite não reproduz latência de rede, comportamento do pool PostgreSQL ou locks do banco remoto.

### Análise do impacto do GIN trigram

O Sandbox não possui acesso ao PostgreSQL Aiven e, portanto, não foi executado `EXPLAIN (ANALYZE, BUFFERS)` antes/depois. Também não foi inventado um percentual de ganho. O Render confirmou o serviço atualizado após o push, mas os logs disponíveis não registraram a execução detalhada do `db upgrade`; a aplicação aplica a migração no próximo start conforme o `CMD` do Docker.

A migração cobre os campos efetivamente usados por `_build_search_filter`: `produtos.descricao`, `produtos.tags_palavras_chave`, `produtos.descricao_comercial`, `categoria_produto.nome`, `marca_produto.nome` e `calibre_produto.nome`, além de garantir a extensão `pg_trgm`. A validação estrutural confirmou a presença dos seis campos na rota de busca e a criação da extensão na migração.

O ganho esperado ocorre nas condições `ILIKE '%texto%'` com termos de pelo menos três caracteres, especialmente quando o conjunto de produtos cresce. O índice GIN evita varredura completa para esses campos, mas o plano final depende da seletividade, estatísticas e combinação dos `OR`/`AND` e joins. Termos muito curtos, tabelas pequenas, padrões sem trigrama útil e consultas sem filtro textual podem continuar usando Seq Scan; o índice também aumenta espaço usado e custo de escrita/atualização.

Para medir em produção, após a confirmação da migração no Aiven, devem ser coletados os planos das buscas representativas com `EXPLAIN (ANALYZE, BUFFERS)`, comparando uma consulta com termo de 3+ caracteres e outra com múltiplos tokens. Também deve ser verificado se o plano mostra `Bitmap Index Scan`/`Bitmap Heap Scan` nos índices `*_trgm`, além de tempo total, buffers lidos e linhas filtradas.

### Resultado operacional

O serviço Render `Loja-M4` permanece no plano Free, com uma instância, e o deploy automático pela `main` está habilitado. A medição de produção deve ser repetida após o primeiro tráfego real, consultando os logs `[PERF]` adicionados na correção anterior.
