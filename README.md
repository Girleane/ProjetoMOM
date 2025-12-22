# ProjetoMOM

Instruções básicas:

- Dependências: ActiveMQ (adicione o JAR do ActiveMQ no classpath).
- Primeiro, inicie um broker ActiveMQ em localhost (padrão).
- Compilar todos os arquivos Java:

Nota: Neste projeto assumimos que você instalou o ActiveMQ em `C:\apache-activemq-6.2.0`.
O JAR principal geralmente fica em `C:\apache-activemq-6.2.0\lib\activemq-all-X.Y.Z.jar`.

```bash
javac -cp "C:\\apache-activemq-6.2.0\\lib\\activemq-all.jar" *.java
```

- Executar a aplicação via `Cliente`:

```bash
java -cp ".;C:\\apache-activemq-6.2.0\\lib\\activemq-all.jar" Cliente
```

A aplicação solicitará o caminho do arquivo e as palavras-chave (separadas por vírgula). O painel (dashboard) abrirá e mostrará as contagens acumuladas à medida que os consumidores processam as linhas.

Arquivos principais:

- `Cliente.java` — solicita entrada e orquestra leitores, consumidores e dashboard.
- `LeitorLinha.java` — lê linhas pares/ímpares e envia para a fila via `ProdutorHelper`.
- `ProdutorHelper.java` — helper para enviar mensagens para a fila JMS.
- `Consumidor.java` — worker que consome linhas, conta palavras e publica no tópico via `PublisherHelper`.
- `PublisherHelper.java` — helper para publicar contagens no tópico JMS.
- `Subscriber.java` — dashboard Swing que subscreve o tópico e atualiza a interface.