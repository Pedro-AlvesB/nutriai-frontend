#==========================================================================================================
# NutriAI - Backend Flask com Gemini AI
#==========================================================================================================

#==========================================================================================================
# Dependências
from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
import os 
from datetime import datetime, timedelta
import re

#==========================================================================================================
# AI - Google Gemini Flash - CONFIGURAÇÃO
from google import genai

# ⚙️ CONFIGURE SUA API KEY AQUI ⚙️
# Obtenha em: https://aistudio.google.com/app/apikey
GEMINI_API_KEY = "AIzaSyDSdG5m4jMyEaiDiqLds1Z_frSY-gTiOTA"  # ⬅️ SUA API KEY

# Inicializar o cliente Gemini
client = genai.Client(api_key=GEMINI_API_KEY)

#==========================================================================================================
# Inicializador do SQL
try:
    conexao = mysql.connector.connect(
        host="localhost",
        user="root",
        password="@160316Fl",
        database="nutriia"
    )
    cursor = conexao.cursor(dictionary=True)
    print("✅ Conexão MySQL estabelecida")
except Exception as e:
    print(f"⚠️ Aviso MySQL: {e}")
    print("⚠️ Servidor continuará sem banco de dados")
    conexao = None
    cursor = None

#==========================================================================================================
# Variáveis Globais
info_login = []
info_pessoal = []
regist = []
dietas = []
dieta_ger = None
nutricionista = []

#==========================================================================================================
# FUNÇÕES DE IA - GEMINI
#==========================================================================================================

def gerar_recomendacao_dieta(info_usuario, registros_recentes):
    """Gera recomendação de dieta usando Gemini Flash"""
    
    # Converter info_usuario em dicionário se for lista
    if isinstance(info_usuario, list):
        if len(info_usuario) > 0 and isinstance(info_usuario[0], list):
            info_usuario = info_usuario[0]
        info_usuario = {
            "nome": info_usuario[0] if len(info_usuario) > 0 else "N/A",
            "sexo": info_usuario[1] if len(info_usuario) > 1 else "N/A",
            "altura": info_usuario[2] if len(info_usuario) > 2 else "N/A",
            "peso": info_usuario[3] if len(info_usuario) > 3 else "N/A",
            "idade": info_usuario[4] if len(info_usuario) > 4 else "N/A",
            "objetivo": info_usuario[5] if len(info_usuario) > 5 else "N/A",
            "alergia": info_usuario[6] if len(info_usuario) > 6 else "Nenhuma",
            "alimentosngostados": info_usuario[7] if len(info_usuario) > 7 else "Nenhum"
        }
    elif not isinstance(info_usuario, dict):
        return "Erro: Formato de dados inválido"

    # Converter registros_recentes em dicionário se for lista
    if isinstance(registros_recentes, list):
        if len(registros_recentes) > 0 and isinstance(registros_recentes[0], list):
            registros_recentes = registros_recentes[0]
        registros_recentes = {
            "Kcal": registros_recentes[0] if len(registros_recentes) > 0 else "N/A",
            "exercicios": registros_recentes[1] if len(registros_recentes) > 1 else "N/A"
        }
    elif not isinstance(registros_recentes, dict):
        registros_recentes = {"Kcal": "N/A", "exercicios": "N/A"}

    # Prompt otimizado
    prompt = f"""Você é um nutricionista profissional. Crie um plano alimentar personalizado detalhado.

DADOS DO PACIENTE:
• Nome: {info_usuario.get('nome', 'N/A')}
• Sexo: {info_usuario.get('sexo', 'N/A')}
• Altura: {info_usuario.get('altura', 'N/A')} cm
• Peso: {info_usuario.get('peso', 'N/A')} kg
• Idade: {info_usuario.get('idade', 'N/A')} anos
• Objetivo: {info_usuario.get('objetivo', 'N/A')}
• Alergias: {info_usuario.get('alergia', 'Nenhuma')}
• Alimentos evitados: {info_usuario.get('alimentosngostados', 'Nenhum')}

ATIVIDADE FÍSICA RECENTE:
• Calorias queimadas: {registros_recentes.get('Kcal', 'N/A')} kcal
• Exercícios: {registros_recentes.get('exercicios', 'Nenhuma atividade registrada')}

CRIE UM PLANO ALIMENTAR COMPLETO COM:

1. CAFÉ DA MANHÃ (7h00-8h00)
   - Alimentos e quantidades específicas
   - Calorias aproximadas
   - Benefícios

2. LANCHE DA MANHÃ (10h00-10h30)
   - Opções práticas
   - Calorias aproximadas

3. ALMOÇO (12h00-13h00)
   - Prato principal com acompanhamentos
   - Quantidades específicas
   - 2 opções diferentes

4. LANCHE DA TARDE (15h30-16h00)
   - Opções nutritivas

5. JANTAR (19h00-20h00)
   - Refeição balanceada
   - 2 opções diferentes

6. CEIA (21h30) - se necessário

INFORMAÇÕES ADICIONAIS:
• Total de calorias diárias
• Distribuição de macronutrientes
• Dicas de hidratação
• Recomendações especiais

IMPORTANTE:
• Evite: {info_usuario.get('alergia', 'Nenhuma')}
• Não incluir: {info_usuario.get('alimentosngostados', 'Nenhum')}
• Objetivo: {info_usuario.get('objetivo', 'N/A')}

Use medidas caseiras e seja específico."""

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )
        
        print("✅ Dieta gerada com sucesso!")
        return response.text
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Erro ao gerar dieta: {error_msg}")
        
        if "API key" in error_msg or "401" in error_msg:
            return "ERRO: API Key inválida. Verifique em https://aistudio.google.com/app/apikey"
        elif "404" in error_msg:
            return "ERRO: Modelo não disponível. Tente gemini-1.5-flash ou gemini-1.5-pro"
        elif "429" in error_msg:
            return "ERRO: Limite de requisições atingido. Aguarde alguns minutos."
        else:
            return f"ERRO: {error_msg}"


def analisar_progresso(historico_registros, info_pessoal):
    """Analisa o progresso do usuário"""
    
    historico_formatado = ""
    for i, registro in enumerate(historico_registros[-5:], 1):
        historico_formatado += f"Registro {i}: {registro}\n"
   
    prompt = f"""Como nutricionista, analise o progresso:

INFORMAÇÕES PESSOAIS:
• Peso: {info_pessoal.get('peso', 'N/A')} kg
• Altura: {info_pessoal.get('altura', 'N/A')} cm
• Idade: {info_pessoal.get('idade', 'N/A')} anos

HISTÓRICO (últimos {len(historico_registros[-5:])} registros):
{historico_formatado}

Forneça:
1. Análise do progresso
2. Sugestões de melhorias
3. Metas futuras
4. Alertas importantes

Seja motivador e construtivo."""
   
    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )
        
        print("✅ Análise gerada com sucesso!")
        return response.text
        
    except Exception as e:
        print(f"❌ Erro ao analisar: {str(e)}")
        return f"Erro ao analisar progresso: {str(e)}"


def test_gemini_connection():
    """Testa a conexão com Gemini"""
    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents="Diga 'olá' em uma frase curta"
        )
        
        return {
            "success": True,
            "message": "✅ Gemini funcionando!",
            "response": response.text,
            "api_key_status": "✅ Configurada"
        }
        
    except Exception as e:
        return {
            "success": False,
            "message": "❌ Erro ao conectar",
            "error": str(e),
            "help": [
                "1. Verifique a API Key",
                "2. Gere nova em: https://aistudio.google.com/app/apikey",
                "3. Reinicie o servidor"
            ]
        }


def verificar_configuracao():
    """Verifica configuração"""
    problemas = []
    
    if len(GEMINI_API_KEY) < 20:
        problemas.append("❌ API Key inválida")
    else:
        problemas.append("✅ API Key configurada")
    
    try:
        from google import genai
        problemas.append("✅ Biblioteca importada")
    except ImportError:
        problemas.append("❌ Execute: pip install google-genai")
    
    return {
        "status": "OK" if not any("❌" in p for p in problemas) else "ERRO",
        "verificacoes": problemas
    }

#==========================================================================================================
# SERVIDOR FLASK
#==========================================================================================================

app = Flask(__name__)
CORS(app)

#==========================================================================================================
# ROTAS DE TESTE
#==========================================================================================================

@app.route("/api/test_gemini", methods=["GET"])
def test_gemini_route():
    resultado = test_gemini_connection()
    return jsonify(resultado), 200 if resultado["success"] else 500

@app.route("/api/verificar_config", methods=["GET"])
def verificar_config_route():
    resultado = verificar_configuracao()
    return jsonify(resultado), 200

@app.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "OK", 
        "message": "Servidor funcionando",
        "mysql": "conectado" if conexao else "desconectado",
        "gemini": "configurado" if len(GEMINI_API_KEY) > 20 else "não configurado"
    }), 200

#==========================================================================================================
# ROTA DE LOGIN
#==========================================================================================================

@app.route("/api/login", methods=["POST"])
def paglogin():
    login = request.get_json()
    email_login = login.get("email")
    se_login = login.get("password")

    print("EMAIL:", email_login)
    print("SENHA:", "***")

    if email_login == "nutri@devboys.com" and se_login == "heydevs":
        return jsonify({"success": True, "message": "Login realizado!"}), 200
        
    return jsonify({"success": False, "message": "Email ou senha incorretos."}), 401

#==========================================================================================================
# FORMULÁRIO
#==========================================================================================================

@app.route("/api/formulario", methods=["POST"])
def questionario():
    quest = request.get_json()
    email = "nutri@devboys.com"
    nome = quest.get('nome')
    sexo = quest.get('sexo')
    altura = quest.get('altura')
    peso = quest.get('peso')
    idade = quest.get('idade')
    objetivo = quest.get("objetivo")
    alergia = quest.get('alergia', 'Nenhuma')
    nao_gosta = quest.get('nao_gosta', 'Nenhum')

    if not all([nome, sexo, altura, peso, idade, objetivo]):
        return jsonify({"success": False, "message": "Preencha os campos obrigatórios."}), 400

    # Cálculos
    peso_corp = float(peso)
    altura_corp = float(altura) / 100  # converter cm para metros
    idade_corp = int(idade)
    MF = 1 if sexo == "Homem" else 0

    # IMC
    imc = peso_corp / (altura_corp * altura_corp)
    
    # Percentual de gordura (fórmula de Deurenberg)
    per_gordura = 1.20 * imc + 0.23 * idade_corp - 10.8 * MF - 5.4

    novo_info_pessoal = {
        "nome": nome,
        "sexo": sexo,
        "altura": altura,
        "peso": peso,
        "idade": idade,
        "objetivo": objetivo,
        "alergia": alergia,
        "alimentosngostados": nao_gosta,
        "imc": round(imc, 2),
        "percentual_gordura": round(per_gordura, 2)
    }

    info_pessoal.append(novo_info_pessoal)

    # Salvar no MySQL se disponível
    if cursor:
        try:
            add_quest = """
            INSERT INTO info_pessoal (email, nome, sexo, altura, peso, idade, objetivo, alergia, alimentosngostados, imc, percentual_gordura) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            valores = (email, nome, sexo, altura, peso, idade, objetivo, alergia, nao_gosta, round(imc, 2), round(per_gordura, 2))
            cursor.execute(add_quest, valores)
            conexao.commit()
        except Exception as e:
            print(f"Erro MySQL: {e}")
            conexao.rollback()

    return jsonify({
        "success": True, 
        "message": "Dados salvos!",
        "imc": round(imc, 2),
        "percentual_gordura": round(per_gordura, 2)
    }), 200

#==========================================================================================================
# REGISTRO
#==========================================================================================================

@app.route("/api/Registro", methods=["POST"])
def registro():
    regis = request.get_json()
    calorias = regis.get("calorias")
    exercicios = regis.get("exercicio")

    if not calorias or not exercicios:
        return jsonify({"success": False, "message": "Informações incompletas"}), 400
    
    add_regis = {
        "Kcal": calorias,
        "exercicios": exercicios,
        "data": datetime.now().isoformat()
    }

    regist.append(add_regis)

    # Salvar no MySQL se disponível
    if cursor:
        try:
            add_registro = "INSERT INTO registros (Kcal, exercicios) VALUES (%s, %s)"
            cursor.execute(add_registro, (calorias, exercicios))
            conexao.commit()
        except Exception as e:
            print(f"Erro MySQL: {e}")
            conexao.rollback()

    return jsonify({"success": True, "message": "Registro salvo!"}), 200

#==========================================================================================================
# NUTRICIONISTA
#==========================================================================================================

@app.route("/api/Nutricadastro", methods=["POST"])
def nutricad():
    cadnutri = request.get_json()
    Nut_nome = cadnutri.get("nome")
    Nut_sobre = cadnutri.get("sobre")
    Nut_Contato = cadnutri.get("contato")

    if not all([Nut_nome, Nut_sobre, Nut_Contato]):
        return jsonify({"success": False, "message": "Preencha todos os campos."}), 400

    add_cad_nutri = {
        "id": len(nutricionista) + 1,
        "nome": Nut_nome,
        "sobre": Nut_sobre,
        "contato": Nut_Contato
    }

    nutricionista.append(add_cad_nutri)

    # Salvar no MySQL se disponível
    if cursor:
        try:
            add_nutricionista = "INSERT INTO nutricionista (nome_nut, sobre_nut, contato_nut) VALUES (%s, %s, %s)"
            cursor.execute(add_nutricionista, (Nut_nome, Nut_sobre, Nut_Contato))
            conexao.commit()
        except Exception as e:
            print(f"Erro MySQL: {e}")
            conexao.rollback()

    return jsonify({"success": True, "message": "Nutricionista cadastrado!", "nutricionista": add_cad_nutri}), 200

@app.route("/api/Nutricadastro", methods=["GET"])
def listar_nutricionistas():
    if cursor:
        try:
            cursor.execute("SELECT nome_nut AS nome, sobre_nut AS sobre, contato_nut AS contato FROM nutricionista")
            resultado = cursor.fetchall()
            return jsonify({"success": True, "nutricionistas": resultado}), 200
        except Exception as e:
            pass
    
    # Se MySQL não estiver disponível, retornar da memória
    return jsonify({"success": True, "nutricionistas": nutricionista}), 200

#==========================================================================================================
# GERAR DIETA
#==========================================================================================================

@app.route("/api/gerar_dieta", methods=["POST"])
def gerar_dieta():
    try:
        if not info_pessoal:
            return jsonify({"success": False, "message": "Preencha o questionário primeiro"}), 400
       
        info_usuario = info_pessoal[-1]
        registro_recente = regist[-1] if regist else {"Kcal": "N/A", "exercicios": "N/A"}
       
        recomendacao = gerar_recomendacao_dieta(info_usuario, registro_recente)

        dietas.append({"gerada": recomendacao, "data": datetime.now().isoformat()})
       
        return jsonify({
            "success": True,
            "recomendacao": recomendacao
        }), 200
       
    except Exception as e:
        return jsonify({"success": False, "message": f"Erro: {str(e)}"}), 500

#==========================================================================================================
# ANALISAR PROGRESSO
#==========================================================================================================

@app.route("/api/analisar_progresso", methods=["GET"])
def analisar_progresso_rota():
    try:
        if not info_pessoal or not regist:
            return jsonify({"success": False, "message": "Dados insuficientes"}), 400
       
        info_usuario = info_pessoal[-1]
        historico = regist
       
        analise = analisar_progresso(historico, info_usuario)
       
        return jsonify({
            "success": True,
            "analise": analise
        }), 200
       
    except Exception as e:
        return jsonify({"success": False, "message": f"Erro: {str(e)}"}), 500

#==========================================================================================================
# INICIALIZAÇÃO
#==========================================================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 NutriAI Backend")
    print("=" * 60)
    print("✅ Servidor iniciado na porta 5000")
    print("🌐 Acesse: http://localhost:5000")
    print("🧪 Teste Gemini: http://localhost:5000/api/test_gemini")
    print("⚙️  Verificar config: http://localhost:5000/api/verificar_config")
    print("💚 Health check: http://localhost:5000/api/health")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)