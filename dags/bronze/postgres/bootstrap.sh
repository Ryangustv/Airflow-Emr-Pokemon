#!/bin/bash

sudo yum install -y java-1.8.0-openjdk-devel openssl11-devel wget || true

python3 -m pip install --user --upgrade pip 
python3 -m pip install --user boto3 requests

wget -O /tmp/postgresql.jar https://jdbc.postgresql.org/download/postgresql-42.6.0.jar