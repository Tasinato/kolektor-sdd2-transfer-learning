# Homologação da sessão 2

Objetivo: comprovar a recuperação de datasets, optuna e mlflow em uma VM CPU nova usando os backups persistidos na sessão 1.

## Correção do papel

O módulo Ansible pip recebe os nomes dos pacotes e utiliza o interpretador configurado. A opção executable não aceita um comando composto como `python -m pip`. O teste de regressão executa o papel com instalação habilitada e verifica idempotência.

## Procedimento

1. Iniciar uma VM CPU nova e clonar o commit da correção. Registrar o SHA e a versão do Python.
2. Montar o Drive com autorização e selecionar a pasta dedicada à sessão 1. Manter os bancos ativos no disco local da VM.
3. Conferir o manifesto e os SHA-256 dos backups. Usar um diretório local novo e vazio.
4. Instalar as dependências em ambiente isolado e executar pip check.
5. Executar `ansible-playbook -i inventories/colab.yml playbooks/restore.yml` a partir de ansible, com IV_DRIVE_ROOT, IV_LOCAL_DB_DIR e IV_LOCAL_CACHE_DIR definidos.
6. Verificar integrity_check e comparar os dados restaurados com o backup selecionado. Confirmar que os três bancos foram recuperados a partir de entradas do manifesto.
7. Executar site.yml com instalação habilitada e repetir para verificar idempotência.
8. Registrar resultados e versões em relatório privado no Drive. Não publicar credenciais, caminhos pessoais ou conteúdo dos bancos. Não iniciar treinamento.

A sessão 1 usou uma instalação isolada com o papel de instalação desabilitado como contorno temporário. Esta sessão verifica o papel corrigido com instalação habilitada.
