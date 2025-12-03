# Databricks notebook source
import boto3
import json
from pyspark.sql import SparkSession


spark = SparkSession.builder.appName("PostgresConnection").getOrCreate()

# COMMAND ----------

ssm_client = boto3.client('secretsmanager')

response = ssm_client.get_secret_value(
            SecretId="postgres_secret_key"
        )["SecretString"]

secrets = json.loads(response)

# COMMAND ----------

database_host = secrets["host"]
database_port = secrets["port"]
database_name = secrets["name"]
database_user = secrets["user"]
database_password = secrets["password"]

# COMMAND ----------

jdbc_url = f"jdbc:postgresql://{database_host}:{database_port}/{database_name}"

connection_properties = {
    "user": database_user,
    "password": database_password,
    "driver": "org.postgresql.Driver"
}

# COMMAND ----------

query = "(SELECT * FROM pg_tables) as subquery"
df = spark.read.jdbc(url=jdbc_url, table=query, properties=connection_properties)

# COMMAND ----------

df.write.format("parquet").mode("overwrite").save("s3://curso-datalake-123/bronze/postgres/pg_tables/")