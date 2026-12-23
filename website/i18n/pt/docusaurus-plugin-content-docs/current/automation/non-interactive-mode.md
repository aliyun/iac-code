---
title: Modo não interativo
description: Executar prompts únicos a partir de argumentos ou stdin.
---

# Modo não interativo

O modo headless executa um prompt e encerra. Use-o para tarefas repetíveis, scripts e CI.

Por padrão, `--prompt` pesquisa na wiki integrada. A pesquisa pode fazer uma solicitação adicional ao modelo para extrair palavras-chave e incluir os trechos relevantes no contexto do agente. Para desativar a pesquisa automática, defina `IAC_CODE_WIKI_AUTO_SEARCH=false`.

Use `--prompt` para passar o prompt diretamente:

```bash
iac-code --prompt "Create an OSS Bucket"
```

Use `--prompt -` para ler o prompt da entrada padrão:

```bash
echo "Create a VPC and two ECS instances" | iac-code --prompt -
```

Use `--output-format` quando o chamador precisa de saída estruturada:

```bash
iac-code --prompt "Create an OSS Bucket" --output-format json
```

Use `--max-turns` para limitar quanto tempo o agente pode trabalhar:

```bash
iac-code --prompt "Create a VPC" --max-turns 20
```

Os formatos de saída suportados são:

| Formato | Finalidade |
|---|---|
| `text` | Saída legível para humanos. Este é o padrão. |
| `json` | Um único resultado JSON para chamadores que analisam a resposta final. |
| `stream-json` | Eventos JSON em streaming para chamadores que processam progresso incremental. |

## Backups de sessão

Quando `IAC_CODE_CONFIG_BACKUP_DIR` está definido, execuções não interativas espelham a sessão v2 em checkpoints importantes. O checkpoint comum de fim de turno usa `normal_turn_end`; uma falha de backup nesse ponto é registrada como `warning` e gravada em `.backup-state.json`, sem falhar a resposta concluída nem adicionar um campo warning à saída final. O modo Pipeline tem seus próprios gates de backup crítico.

## Controle de permissões na automação

Ao executar em modo não interativo, use `--permission-mode` para controlar como o agente lida com aprovações de ferramentas:

```bash
iac-code --prompt "Deploy the stack" --permission-mode bypass_permissions
```

Em `bypass_permissions`, ações de ferramentas são aprovadas automaticamente exceto verificações de segurança, mas toda decisão allow que exige um registro de auditoria ainda falha de forma fechada se a persistência de auditoria falhar. APIs de escrita Alibaba Cloud continuam protegidas separadamente fora de `bypass_permissions`; para uma automação confiável mais restrita, não use `bypass_permissions` e permita explicitamente cada API de escrita necessária:

```bash
iac-code --prompt "Deploy the stack" \
  --allowed-tools 'aliyun_api(ros:CreateStack)' \
  --permission-mode dont_ask
```

Para restringir o que o agente pode fazer, combine `--allowed-tools` e `--disallowed-tools`:

```bash
iac-code --prompt "Check the stack status" \
  --allowed-tools 'bash(git *),bash(ls:*)' \
  --disallowed-tools 'bash(rm *)' \
  --permission-mode dont_ask
```

Para todos os parâmetros de inicialização, consulte [Opções de linha de comando](../cli/command-line-options.md).
