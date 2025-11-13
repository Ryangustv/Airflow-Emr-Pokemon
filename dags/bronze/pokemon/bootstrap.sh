#!/bin/bash

# Esperar o yum liberar o lock, se necessário
while sudo fuser /var/run/yum.pid >/dev/null 2>&1; do
    echo "Esperando o yum liberar o lock..."
    sleep 5
done

# Atualizar pacotes do sistema
sudo yum update -y
sudo yum remove -y openssl-devel
sudo yum install -y openssl11 openssl11-devel

# Configurar OpenSSL 1.1.1 localmente
export LD_LIBRARY_PATH=/usr/lib64/openssl11:$LD_LIBRARY_PATH
export PATH=/usr/bin/openssl11:$PATH

# Atualizar o pip para a versão mais recente
sudo python3 -m pip install --upgrade pip

# Adicionar /usr/local/bin ao PATH
export PATH=/usr/local/bin:$PATH

# Instalar pacotes Python necessários
sudo python3 -m pip install 'urllib3<2.0' boto3 requests
