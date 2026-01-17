from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago
from datetime import timedelta
import sys
import os

# Adiciona o diretório raiz ao PYTHONPATH para importar módulos locais
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from modules.marketing_agent import process_single_lead
from modules.gsheets_handler import GoogleSheetsHandler
from modules.config import config

# ========== CONFIGURAÇÃO DA DAG ==========
default_args = {
    'owner': 'marketing-ai',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
}

def process_leads_batch(**context):
    """
    Função principal que orquestra o processamento em lote.
    Implementa isolamento de falhas por item.
    """
    print("🚀 [DAG] Iniciando ciclo de processamento de leads...")
    
    # 1. Conexão e Leitura
    try:
        sheets_handler = GoogleSheetsHandler()
        leads = sheets_handler.get_new_leads()
    except Exception as e:
        print(f"🔥 [DAG] Falha crítica na conexão inicial: {e}")
        raise e # Falha a DAG se não conseguir ler a fonte

    if not leads:
        print("✅ [DAG] Nenhum novo lead encontrado. Dormindo...")
        return "No Data"

    # 2. Loop de Processamento Seguro
    stats = {"processed": 0, "success": 0, "errors": 0}
    
    # Limita concorrência para evitar rate limits do Gemini/Serper
    batch_leads = leads[:config.MAX_CONCURRENT]
    
    print(f"📦 [DAG] Batch size: {len(batch_leads)} leads")

    for lead in batch_leads:
        company = lead.get('company_name', 'Desconhecida')
        print(f"\n{'='*40}")
        print(f"▶️ Processando: {company}")
        
        try:
            # Executa o Agente (Core Logic)
            result = process_single_lead(lead)
            
            # Persistência do Resultado
            if result.get('error'):
                print(f"⚠️ [Agent] Erro reportado pelo agente: {result['error']}")
                sheets_handler.mark_as_error(lead['row_number'], result['error'])
                stats['errors'] += 1
            else:
                sheets_handler.update_lead(lead['row_number'], result)
                stats['success'] += 1
                
                # Log de Performance
                score = result.get('lead_score', 'N/A')
                time_taken = result.get('processing_time', 0)
                print(f"✅ [Agent] Sucesso! Score: {score} | Tempo: {time_taken:.2f}s")
                
        except Exception as e:
            # Catch-all para garantir que um lead ruim não pare o batch
            error_msg = str(e)
            print(f"❌ [DAG] Exceção não tratada no loop: {error_msg}")
            sheets_handler.mark_as_error(lead['row_number'], f"Crash: {error_msg}")
            stats['errors'] += 1
        
        stats['processed'] += 1

    # 3. Relatório Final
    print(f"\n{'='*40}")
    print(f"🏁 RESUMO DO BATCH")
    print(f"Total: {stats['processed']} | Sucesso: {stats['success']} | Falhas: {stats['errors']}")
    print(f"{'='*40}\n")
    
    if stats['errors'] > 0:
        # Opcional: Falhar a task se houver erros, ou apenas alertar
        print("⚠️ Aviso: O batch completou com erros parciais.")

    return stats

# ========== DEFINIÇÃO DA DAG ==========
with DAG(
    'marketing_ai_agent_v1',
    default_args=default_args,
    description='Agente de Prospecção B2B (Gemini Flash)',
    schedule_interval='*/15 * * * *',  # Roda a cada 15 min
    start_date=days_ago(1),
    catchup=False,
    tags=['marketing', 'gemini', 'production'],
    max_active_runs=1,  # CRÍTICO: Previne condição de corrida na planilha
    doc_md=__doc__
) as dag:
    
    process_task = PythonOperator(
        task_id='process_new_leads',
        python_callable=process_leads_batch,
        provide_context=True,
    )