#!/bin/bash

# Instalar dependências básicas (sem travar no yum lock)
sudo yum install -y openssl11-devel wget || true

# Atualizar pip e instalar pacotes Python extras no user space
python3 -m pip install --user --upgrade pip

python3 -m pip install --user 'urllib3<2.0' boto3 requests pymongo pandas pyarrow

