Criar <variaveis> dentro do hubspot 
Criar um aplicativo privado no hubspot 
criar token de acesso no click sign 
-----
Entrar na sua conta Clicksign

Acesse: https://app.clicksign.com e faça login na conta certa (sandbox ou produção).

Ir até Configurações → API

No menu lateral esquerdo, clique em Configurações.

Depois vá na aba API. 
Ajuda Clicksign
+1

Definir o e-mail do usuário da API (se tiver esse campo)

Em muitas contas aparece um campo tipo “Usuário da API / E-mail”.

Preencha com o e-mail que será o “dono” da integração.

Clique em Salvar.

Gerar o Access Token

Ainda na aba API, procure a seção Access Token.

Clique em “Gerar access token”.

Dê um nome (ex: HubSpot Integration).

Confirme em Gerar. 
Ajuda Clicksign
+1

Copiar o token
-----

Coomo funciona essa api 
Integração entre hubspot e o clicksign
Quando usuário clica no botão de gerar formulário ou contrato automaticamente um contrato é gerado com 
Ela é iniciada registrando a key de segurança do hubspot 
http://localhost:8000/hubspot/oauth/install

rode o ./run_hubsign.ps1 
Ele vai levantar a api e gerar o hubspot token abrindo a url 

caso a api nao permaneça de pé, só subir ela com 
py main.py

chame o endpoint /create-document passando como 