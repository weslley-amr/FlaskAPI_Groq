import pandas as pd
from flask import Flask, jsonify, request, redirect
from flasgger import Swagger
from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq
from datetime import datetime, date

# 1. Configuração inicial da aplicação
app = Flask("First API")
swagger = Swagger(app)

#Criar o banco de dados (arquivo em excel)
arquivo_historico = "historico_chat.xlsx"

#Criar as colunas que esperamos em cada arquivo
colunas_historico = ["id", "menssagem_usuario", "menssagem_bot", "data", "hora"]

#Chave de API
groq_API_key = ""

# 2. Funções auxiliares
#Funções par o banco de dados de histórico de chat
def get_historico_df():
    """Tentar ler o datdframe de historico do excel. Se não existir, cria um vazio"""
    try:
        return pd.read_excel(arquivo_historico, sheet_name="historico")
    except FileNotFoundError:
        return pd.DataFrame(columns=colunas_historico)
    
def save_historico_df(df):
    """ Salva o dataframe de pessoas no excel """
    df.to_excel(arquivo_historico, sheet_name="historico", index=False)
    
# 3. Rota de redirecionamento
@app.route("/")
def index():
    """Redirecionar a rota principal para '/' para a documentação '/apidocs/'"""
    #Se alguem acessar a URL raiz, é redirecionada para a documentação
    return redirect("/apidocs")

# 4. Criação do endpoint de comunicação com o chatbot
@app.route("/chat", methods=['POST'])
def conversar_bot():
    """
        Enviar uma mensagem para o chatbot (groq)
        ---
        tags:
            - Chatbot
        summary: Envia uma mensagem para o chatbot
        parameters:
            - in: body
              name: body
              required: true
              schema:
                id: ChatInput
                required: [mensagem]
                properties:
                    mensagem: {type: string, example: "Olá, qual a capital da França" }
        responses:
            200:
                description: Resposta do chatbot
            400: 
                description: Mensagem do usuário  faltando
            500:
                description: Erro ao conectar com a API            
    """
    
    dados = request.json
    menssagem_usuario = dados.get("mensagem")
    
    if not menssagem_usuario:
        return jsonify({"Error": "A menssagem do usuário é obrigatória!"}), 400

    # 4-1. Conexão com a IA (groq)
    try:
        chat= ChatGroq(
            temperature=0.7,
            model= "llama-3.1-8b-instant",
            api_key=groq_API_key #Ponto de atenção se não funcionar
        )
        
        resposta_ia = chat.invoke([HumanMessage(content=menssagem_usuario)]).content
    except Exception as e:
        return jsonify({"Error": f"erro ao gerar resposta: {str(e)}"}), 500
    
    # 4-2. Guardar o historico de conversas (excel)
    data_atual = datetime.now()
    
    df_hist = get_historico_df()
    
    novo_id = int(df_hist['id'].max()) + 1 if not df_hist.empty else 1
    
    nova_linha = {
        'id': novo_id,
        'menssagem_usuario': menssagem_usuario,
        'menssagem_bot': resposta_ia,
        'data': data_atual.strftime("%d/%m/#Y"),
        'hora': data_atual.strftime("%H:%M:%S")        
    }
    
    #Adicionar a nova linha do arquivo
    df_hist = pd.concat([df_hist, pd.DataFrame([nova_linha])], ignore_index=True)
    save_historico_df(df_hist)
    
    #Retorna na API a resposta
    return jsonify({'Resposta': resposta_ia}), 200
        
    
#Execução da aplicação
if __name__ == "__main__":
    app.run(debug=True)
