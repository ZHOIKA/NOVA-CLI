# NOVA-CLI: diagnóstico do Frida

Execute `python nova_cli.py doctor` no Termux. O comando é somente leitura em relação ao Android: não inicia servidor, não altera bibliotecas, não anexa a processos e grava apenas `logs/doctor.json` no repositório. Ele retorna código 1 enquanto ROOT, arquivo ELF, processo, versões, API ou enumeração não puderem ser confirmados.

O relatório distingue o executável encontrado em `/data/local/tmp/frida-server` ou `runtime/frida/frida-server`, o processo visto em `ps -A`, a porta TCP, a resposta da API e a enumeração. A versão do arquivo só é considerada igual à versão do processo se `/proc/<pid>/exe` apontar para esse arquivo. Processos invisíveis por restrição do sistema aparecem como não verificados.

No launcher, PID e `Popen` não provam que houve instrumentação. Scripts encerrados rapidamente mostram seu código de saída; processos em execução são rotulados como não confirmados. O modo em lote fica indisponível enquanto os scripts não fornecerem uma confirmação própria de carregamento e inicialização.

## Falha de ART informada

**Observado no Termux conectado:** Android 15, ABI arm64-v8a, `u:r:ksu:s0`, PID 26855 ligado ao executável `/data/local/tmp/frida-server` 17.32.3; cliente 17.32.3; `query_system_parameters()` responde e `enumerate_processes()` falha com `NotSupportedError` ao carregar ART. `libart.so` declara `libz.so` em `DT_NEEDED` e exige `ZLIB_1.2.2` e `ZLIB_NDK`. `/system/lib64/libz.so` existe; sua tabela de versões ELF não listou definições `ZLIB_*`. `/linkerconfig/ld.config.txt` inclui `libz.so` na ligação do namespace ART ao sistema. A versão do servidor ativo foi confirmada por `/proc/26855/exe` e `--version`.

**Hipótese:** o carregador usado no caminho da enumeração de Frida não resolve a dependência/versionamento como o linker normal do Android; a ausência de definições `ZLIB_*` no arquivo do sistema pode contribuir. A configuração do namespace ART declara `libz.so` como compartilhada, portanto um bloqueio simples nessa ligação não foi demonstrado. O relatório não atribui automaticamente a causa a KernelSU.

**Nova observação no processo ativo:** `/proc/26855/environ` contém `LD_LIBRARY_PATH=/data/data/com.termux/files/usr/lib`. O Termux fornece outra `libz.so` nesse diretório. Essa herança é uma hipótese mais específica para a resolução divergente; não foi demonstrado que removê-la resolve `enumerate_processes()`. O doctor registra somente variáveis do carregador, sem salvar todo o ambiente do processo.

**Validação executada:** a branch do PR foi clonada em uma pasta de teste separada no Termux. Os oito testes passaram e `python nova_cli.py doctor` identificou corretamente ROOT, arm64, Android 15, arquivo/processo/versões, TCP e API; retornou código 1 por falha real na enumeração. **Validação pendente:** isolar a causa dentro do carregamento Frida/ART antes de propor uma correção do servidor ou do firmware. A CLI não modifica `libart.so`, `libz.so`, SELinux ou Verified Boot.

## Testes locais

`python -m unittest discover -s tests -v`

Os testes usam mocks para conectividade, API quebrada, erro ART, ausência de root, diferença de versão, ARM32/ARM64 e processos de script que terminam ou permanecem sem confirmar inicialização. Não constituem teste em hardware Android.
