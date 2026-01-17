FROM apache/airflow:2.8.0-python3.11

USER root

# Instalação de pacotes do sistema (Build Essentials para compilar libs Python)
# A flag --no-install-recommends economiza espaço
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    git \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER airflow

# 1. Copia apenas o requirements primeiro (Otimização de Cache de Camada)
# Se você mudar o código, o Docker não reinstala tudo se o requirements.txt não mudou.
COPY requirements.txt /opt/airflow/

# 2. Instala dependências Python
RUN pip install --no-cache-dir -r /opt/airflow/requirements.txt

# 3. Copia apenas o código da aplicação (DAGs e Módulos)
# NÃO COPIAMOS A PASTA CONFIG PARA NÃO VAZAR CREDENCIAIS
COPY modules/ /opt/airflow/modules/
COPY dags/ /opt/airflow/dags/

# O Airflow adiciona /opt/airflow/dags ao path, mas modules precisa ser explícito
ENV PYTHONPATH="${PYTHONPATH}:/opt/airflow/modules"