import gspread
from google.oauth2.service_account import Credentials
from typing import List, Dict, Any
from .config import config

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

class GoogleSheetsHandler:
    """
    Gerenciador de I/O para o Google Sheets.
    Implementa leitura segura e escrita em batch para otimizar quota de API.
    """
    
    def __init__(self):
        self.creds = Credentials.from_service_account_file(
            config.CREDENTIALS_PATH,
            scopes=SCOPES
        )
        self.client = gspread.authorize(self.creds)
        self.spreadsheet = self.client.open(config.SHEETS_NAME)
        self.sheet = self.spreadsheet.sheet1
    
    def get_new_leads(self) -> List[Dict[str, Any]]:
        """
        Busca leads com status 'Novo Lead'.
        Retorna lista de dicionários com metadados da linha.
        """
        try:
            # get_all_records retorna lista de dicts com headers como chaves
            all_records = self.sheet.get_all_records()
            
            new_leads = []
            # start=2 porque a linha 1 é o cabeçalho no Sheets
            for idx, row in enumerate(all_records, start=2):
                # .strip() evita erros com espaços em branco ("Novo Lead ")
                status = str(row.get('Status', '')).strip()
                
                if status == 'Novo Lead':
                    new_leads.append({
                        'row_number': idx,
                        'lead_name': row.get('Nome do Lead', ''),
                        'company_name': row.get('Empresa', ''),
                        'website': row.get('Website', ''),
                        'industry': row.get('Setor', '')
                    })
            
            if new_leads:
                print(f"📊 [Sheets] Encontrados {len(new_leads)} leads para processar.")
            return new_leads
            
        except Exception as e:
            print(f"❌ [Sheets] Erro crítico ao buscar leads: {e}")
            return []
    
    def update_lead(self, row_number: int, result: Dict) -> bool:
        """
        Escreve o resultado do agente de volta na planilha.
        Usa batch_update para fazer apenas 1 chamada de API por lead.
        """
        try:
            # Formata email
            email_content = f"Assunto: {result.get('email_subject', 'N/A')}\n\n{result.get('email_draft', '')}"
            
            # Prepara dados (Sanitização e Limites)
            status_val = 'Processado' if not result.get('error') else 'Erro'
            score_val = result.get('lead_score', 0)
            analysis_val = str(result.get('analysis_report', ''))[:4000]
            email_val = str(email_content)[:4000]

            # --- CORREÇÃO DE COLUNAS AQUI ---
            # Mapeamento corrigido: D=Status, F=Score, G=Analysis, H=Email
            updates = [
                {'range': f'D{row_number}', 'values': [[status_val]]},   # Coluna D = Status (Corrigido)
                {'range': f'F{row_number}', 'values': [[score_val]]},    # Coluna F = AI Lead Score
                {'range': f'G{row_number}', 'values': [[analysis_val]]}, # Coluna G = AI Analysis
                {'range': f'H{row_number}', 'values': [[email_val]]}     # Coluna H = AI Draft Email
            ]
            # --------------------------------
            
            self.sheet.batch_update(updates)
            print(f"✅ [Sheets] Lead na linha {row_number} atualizado com sucesso.")
            return True
            
        except Exception as e:
            print(f"❌ [Sheets] Falha ao atualizar linha {row_number}: {e}")
            self.mark_as_error(row_number, f"Falha de escrita: {str(e)}")
            return False
    
    def mark_as_error(self, row_number: int, error_msg: str):
        """Fallback para marcar erro na planilha se o processamento falhar"""
        try:
            # --- CORREÇÃO DE COLUNAS AQUI ---
            # Muda de 'E' para 'D' (Status) para não sobrescrever o LinkedIn
            self.sheet.update_acell(f'D{row_number}', 'Erro')
            
            # Mantém o log de erro na coluna G (Analysis) para visibilidade
            self.sheet.update_acell(f'G{row_number}', f"ERRO SISTÊMICO: {error_msg}")
        except Exception as e:
            print(f"🔥 [Sheets] Erro fatal: Não foi possível nem logar o erro na planilha: {e}")