from typing import TypedDict, Optional, Annotated
import json
import time
from operator import add

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.utilities import GoogleSerperAPIWrapper
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END

from .config import config

# ========== ESTADO DO AGENTE ==========
class AgentState(TypedDict):
    # Inputs
    lead_name: str
    company_name: str
    website: str
    industry: Optional[str]
    
    # Processamento
    search_results: Optional[str]
    lead_score: Optional[int]
    analysis_report: Optional[str]
    pain_points: Annotated[list, add]  # Lista acumulativa
    
    # Outputs
    email_draft: Optional[str]
    email_subject: Optional[str]
    
    # Controle
    error: Optional[str]
    processing_time: Optional[float]

# ========== CONFIGURAÇÃO DO MODELO ==========
llm = ChatGoogleGenerativeAI(
    model=config.MODEL_NAME,
    google_api_key=config.GOOGLE_API_KEY,
    temperature=config.TEMPERATURE,
    convert_system_message_to_human=True
)
# === FUNÇÃO AUXILIAR DE RETENTATIVA ===
def invoke_with_retry(chain, input_data):
    """Tenta rodar a chain. Se der erro 429 (Cota), espera e tenta de novo."""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            return chain.invoke(input_data)
        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg or "ResourceExhausted" in error_msg:
                # MUDANÇA AQUI: Aumentamos o multiplicador para 120s (2 minutos)
                # Tentativa 1: espera 2 min
                # Tentativa 2: espera 4 min
                # Tentativa 3: espera 6 min
                wait_time = 120 * (attempt + 1) 
                print(f"🛑 [Gemini] Cota excedida. Dormindo {wait_time}s... (Tentativa {attempt+1}/{max_retries})")
                time.sleep(wait_time)
            else:
                raise e
    raise Exception("Falha Fatal: Cota do Gemini excedida após múltiplas tentativas.")
# ========== FERRAMENTAS ==========
def _search_web(query: str) -> str:
    try:
        if config.SERPER_API_KEY:
            search = GoogleSerperAPIWrapper(serper_api_key=config.SERPER_API_KEY)
            return search.run(query)
        return f"[MOCK] Resultados simulados para: {query}"
    except Exception as e:
        return f"Erro na busca: {str(e)}"

# ========== NÓS DO GRAFO ==========

def research_node(state: AgentState) -> dict:
    print(f"🔎 [Research] {state['company_name']}")
    company = state['company_name']
    
    queries = [
        f"{company} business model products services",
        f"site:linkedin.com/company/{company.replace(' ', '-')} about",
        f"{company} challenges market trends 2024 2025"
    ]
    
    results = []
    for q in queries:
        res = _search_web(q)
        results.append(f"Query: {q}\nResult: {res}\n")
        
    return {"search_results": "\n".join(results)}

def analysis_node(state: AgentState) -> dict:
    print(f"🧠 [Analysis] {state['company_name']}")
    
    prompt = ChatPromptTemplate.from_messages([
        ("human", """Role: Senior B2B SDR.
        
        Analyze this company based on the search results.
        
        COMPANY: {company_name} | {website} | {industry}
        SEARCH DATA: {search_results}
        
        OUTPUT JSON ONLY:
        {{
            "score": <0-100 int>,
            "reasoning": "<short justification>",
            "pain_points": ["<pain1>", "<pain2>", "<pain3>"]
        }}
        """)
    ])
    
    try:
        chain = prompt | llm
        # Limita contexto para economizar tokens e dinheiro
        response = invoke_with_retry(chain, {
            **state, 
            "search_results": state['search_results'][:4000] 
        })
        
        clean_json = response.content.replace('```json', '').replace('```', '').strip()
        data = json.loads(clean_json)
        
        return {
            "lead_score": int(data.get('score', 0)),
            "analysis_report": data.get('reasoning', ''),
            "pain_points": data.get('pain_points', [])
        }
    except Exception as e:
        return {"error": f"Analysis failed: {str(e)}", "lead_score": 0}

def drafting_node(state: AgentState) -> dict:
    score = state.get('lead_score', 0)
    if score < config.MIN_SCORE:
        return {"email_draft": "LOW SCORE - SKIPPED", "email_subject": "N/A"}
        
    print(f"✍️ [Drafting] {state['company_name']}")
    sender_name = "Alex Mendes"  # Seu nome
    sender_company = "Alex Data Solutions" # Sua empresa
    prompt = ChatPromptTemplate.from_messages([
        ("human", f"""Atue como um Copywriter B2B Sênior (Framework AIDA).
        
        VOCÊ: {sender_name} da empresa {sender_company}.
        LEAD: {{lead_name}} da {{company_name}}.
        DORES IDENTIFICADAS: {{pain_points}}
        CONTEXTO: {{analysis_report}}

        TAREFA:
        Escreva um email de prospecção fria (Cold Email) em PORTUGUÊS DO BRASIL.
        O tom deve ser profissional, direto e consultivo (não vendedor chato).
        Use no máximo 100 palavras.
        Já inclua a assinatura com "{sender_name}".

        RETORNE APENAS JSON VÁLIDO:
        {{{{
          "subject": "Assunto magnético (em PT-BR)",
          "body": "Corpo do email formatado (em PT-BR)"
        }}}}""")
    ])
    
    try:
        chain = prompt | llm
        response = invoke_with_retry(chain, state)
        clean_json = response.content.replace('```json', '').replace('```', '').strip()
        data = json.loads(clean_json)
        return {"email_subject": data['subject'], "email_draft": data['body']}
    except Exception as e:
        return {"error": f"Draft failed: {str(e)}"}

# ========== BUILDER ==========
def build_marketing_agent() -> StateGraph:
    workflow = StateGraph(AgentState)
    workflow.add_node("research", research_node)
    workflow.add_node("analyze", analysis_node)
    workflow.add_node("draft", drafting_node)
    
    workflow.set_entry_point("research")
    workflow.add_edge("research", "analyze")
    workflow.add_edge("analyze", "draft")
    workflow.add_edge("draft", END)
    
    return workflow.compile()

def process_single_lead(lead_data: dict) -> dict:
    print("⏳ Pausa estratégica de 60s para respeitar a cota do Gemini...")
    time.sleep(60)
    start_time = time.time()
    # Inicialização Robusta
    initial_state = {
        "lead_name": lead_data.get('lead_name', ''),
        "company_name": lead_data.get('company_name', ''),
        "website": lead_data.get('website', ''),
        "industry": lead_data.get('industry', ''),
        "search_results": "",
        "lead_score": 0,
        "analysis_report": "",
        "pain_points": [],
        "email_draft": "",
        "email_subject": "",
        "error": None
    }
    
    try:
        app = build_marketing_agent()
        final = app.invoke(initial_state)
        final['processing_time'] = time.time() - start_time
        return final
    except Exception as e:
        initial_state['error'] = str(e)
        initial_state['processing_time'] = time.time() - start_time
        return initial_state