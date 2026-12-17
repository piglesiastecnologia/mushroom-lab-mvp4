# Frontend

Formulário em HTML, CSS e JavaScript puro, servido pelo backend Flask na mesma origem (`http://127.0.0.1:5001/`). Ele lê os campos em `GET /schema`, envia as 20 características para `POST /predict` e mostra a classe prevista ou a mensagem de erro da API. A opção "não informado" só aparece nos campos que admitem ausência. O aviso de uso exclusivamente acadêmico fica sempre visível.

Os rótulos em português ficam em `labels-pt-br.json`.
