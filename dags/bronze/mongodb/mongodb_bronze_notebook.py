# Databricks notebook source
import boto3
import pymongo
import json
from pandas import DataFrame
from pyspark.sql import SparkSession
from pyspark.sql import Row


spark = SparkSession.builder.appName("MongoDBConnection").getOrCreate()

ssm_client = boto3.client('secretsmanager', region_name='us-east-1')

response = ssm_client.get_secret_value(
            SecretId="mongodb-secret-curso"
        )["SecretString"]

secrets = json.loads(response)


database_user = secrets["user"]
database_password = secrets["password"]

uri = f"mongodb+srv://{database_user}:{database_password}@cluster0.rmvex9i.mongodb.net/?appName=Cluster0"
client = pymongo.MongoClient(uri)

db = client["sample_mflix"]
collection = db["movies"]

docs = list(collection.find())

all_keys = set()

for d in docs:
    all_keys.update(d.keys())

# 2. Padronizar documentos com todas as colunas
clean_rows = []

for d in docs:
    new_d = {}
    for key in all_keys:
        v = d.get(key, None)

        if isinstance(v, (list, dict)):
            new_d[key] = json.dumps(v, default=str)

        elif v is None:
            new_d[key] = None

        else:
            new_d[key] = str(v)

    clean_rows.append(Row(**new_d))

# 3. Criar DataFrame Spark
df = spark.createDataFrame(clean_rows)


df.write.format("parquet").mode("overwrite").save("s3://curso-datalake-123/bronze/mongodb/users/")