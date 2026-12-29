# NOVA CLI

Interface de terminal para Android/Termux. Versão atual: **1.4.0 Neon**.

## Requisitos

- Termux instalado no Android. Consulte as [fontes de instalação do projeto Termux](https://github.com/termux/termux-app#installation).
- Internet e espaço livre para baixar e preparar as dependências na primeira execução.
- **Android arm64 (`aarch64`)** para a compilação automática do cliente Frida prevista neste projeto. Confira com `uname -m`.
- Root é necessário para executar o `frida-server` no Android. A instalação do repositório e o comando `nova` devem ser feitos como usuário normal do Termux.

## Instalação

Abra o Termux e execute:

```sh
pkg update
pkg install -y git python
git clone https://github.com/ZHOIKA/NOVA-CLI.git ~/NOVA-CLI
cd ~/NOVA-CLI
python install_cli.py
nova
```

O primeiro `nova` verifica o repositório e prepara as dependências que faltarem. Isso pode demorar, pois o cliente Frida é compilado localmente quando necessário. O código também prepara os arquivos Shizuku incluídos no repositório.

Nas próximas vezes, basta abrir o Termux e executar:

```sh
nova
```

O comando procura o projeto em `~/NOVA-CLI`. Se o atalho ainda não estiver disponível, abra diretamente com `cd ~/NOVA-CLI && python nova_cli.py`.

## Instalação existente e atualização

Se `~/NOVA-CLI` já existe, **não execute `git clone` por cima da pasta**. Entre nela e use `nova`: o inicializador consulta a `main` e aplica atualizações compatíveis quando a conexão estiver disponível. Alterações locais são salvas temporariamente pelo atualizador e restauradas depois.

## Verificações

Após a preparação, estes comandos mostram a versão do cliente e executam os testes locais:

```sh
cd ~/NOVA-CLI
python -c 'import frida; print(frida.__version__)'
python -m unittest -q test_ui test_frida_setup test_frida_backend test_launcher_readiness
```

O projeto fixa **Frida 17.32.3** e **frida-tools 14.13.2**. O `frida-server` é obtido das [releases oficiais do Frida](https://github.com/frida/frida/releases); o código do cliente Python usado para a compilação vem de um fork em commit fixado, conforme `frida_install.py`.

**Servidor presente não significa servidor ativo.** O menu consulta a API antes de continuar; se o servidor não responder, mostra o erro. A preparação do NOVA não inicia o servidor automaticamente.

## Problemas comuns

| Mensagem | O que verificar |
| --- | --- |
| `nova: command not found` | Rode `cd ~/NOVA-CLI && python install_cli.py` e abra uma nova sessão do Termux. |
| `insufficient permission ... .git/objects` | Verifique a posse de `~/NOVA-CLI/.git`. Execute Git como usuário do Termux, sem `su`. |
| `Frida indisponível` | Confirme separadamente a versão do cliente e se a API do servidor está respondendo; ter o binário baixado não garante uma conexão ativa. |
| `Text file busy` | Confirme que o projeto foi atualizado para a v1.3.10 ou posterior; essas versões não regravam um servidor em uso. |

Use as funções de diagnóstico e instrumentação apenas em dispositivos e apps sob sua autorização.
