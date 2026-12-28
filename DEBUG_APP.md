# Diagnóstico de app próprio depurável

O comando `nova debug-app com.example.meuapp --own-build` verifica a integração sem root.

Requisitos:
- Aplicativo seu, instalado em build com `android:debuggable=true` e já aberto.
- Shizuku iniciado por ADB e `rish` configurado para Termux.
- Frida 17.27+ no cliente e uma conexão ADB autorizada, visível pelo Frida
  (`frida-ps -U`). O Shizuku não cria essa conexão para o cliente.
- O comando não inicia `frida-server`, não carrega scripts e não altera o app.

Etapas: confirma UID 2000 do `rish`, valida `run-as` para o pacote, compara
PID/nome/usuário de `pidof` e `ps`, exige que o Frida reporte acesso
`jailed` e `debuggable=true` para o mesmo pacote/PID, e abre e fecha uma
sessão de teste. Uma falha em qualquer verificação interrompe o teste.

O PID encontrado não concede permissão de anexação. A disponibilidade de
`run-as`, JDWP e ADB depende do build do app e do dispositivo. Se o comando
reportar falta de conexão ADB, conecte seu cliente ADB por USB ou pela
depuração sem fio autorizada antes de repetir o teste.
