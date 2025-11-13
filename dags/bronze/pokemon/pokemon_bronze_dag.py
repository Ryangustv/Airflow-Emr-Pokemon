from airflow import DAG
from airflow.providers.amazon.aws.operators.emr import (
    EmrCreateJobFlowOperator,
    EmrAddStepsOperator,
    EmrTerminateJobFlowOperator,
)
from airflow.providers.amazon.aws.sensors.emr import EmrStepSensor
from airflow.utils.dates import days_ago


# AQUI SÃO DEFINIDOS OS PARÂMETROS PRINCIPAIS DA DAG
dag = DAG(
    'pokemon_bronze_dag',
    default_args= {
        'owner': 'ryan',
        'start_date': days_ago(1),
        'retries': 1,
    },
    description='Extração de dados de Pokémons',
    schedule_interval=None,  # USE O https://crontab.guru/ PARA DEFINIR O SCHEDULER
)

# ESTA TASK FAZ A CRIAÇÃO DO CLUSTER EMR
create_cluster = EmrCreateJobFlowOperator(
    task_id='create_emr_cluster',
    job_flow_overrides={
        "Name": "Airflow-EMR-Cluster",
        "LogUri": "s3://apache-airflow-cursors/emr_logs/", # ALTERE PARA O CAMINHO CORRETO DA SUA PASTA DE LOGS
        "ReleaseLabel": "emr-6.11.0",
        "Instances": {
            "InstanceGroups": [
                {
                    "Name": "Master nodes",
                    "Market": "ON_DEMAND",
                    "InstanceRole": "MASTER",
                    "InstanceType": "m1.large",
                    "InstanceCount": 1,
                }
            ],
            "KeepJobFlowAliveWhenNoSteps": True,
        },
        "BootstrapActions": [
            {
                "Name": "Install Python libraries",
                "ScriptBootstrapAction": {
                    "Path": "s3://apache-airflow-cursors/dags/bronze/pokemon/bootstrap.sh", # ALTERE PARA O CAMINHO CORRETO DO SEU BOOTSTRAP.SH
                },
            }
        ],
        "JobFlowRole": "EMR_EC2_DefaultRole",
        "ServiceRole": "MR_DefaultRole",
    },
    aws_conn_id='aws_default',
    dag=dag,
)

# AQUI DEFINIMOS O NOTEBOOK QUE O CLUSTER EMR VAI EXECUTAR
steps = [
    {
        "Name": "Run Spark Job",
        "ActionOnFailure": "CONTINUE",
        "HadoopJarStep": {
            "Jar": "command-runner.jar",
            "Args": [
                "bash", "-c", # COPIA O ARQUIVO PARA O CLUSTER EMR E EXECUTA O SCRIPT PYTHON
                "aws s3 cp s3://apache-airflow-cursors/dags/bronze/pokemon/pokemon_bronze_notebook.py /tmp/ && python3 /tmp/pokemon_bronze_notebook.py"
            ],
            # "Args": [
            #     "spark-submit",  # USANDO SPARK PARA EXECUTAR O SCRIPT
            #     "--deploy-mode", "cluster",
            #     "--master", "yarn",
            #     "s3://apache-airflow-mwaa-curso/dags/bronze/pokemon/pokemon_bronze_notebook.py" # ALTERE PARA O CAMINHO CORRETO DO SEU NOTEBOOK
            # ],
        },
    }
]

# ESTA TASK ADICIONA O NOTEBOOK PARA EXECUTAR NO CLUSTER
add_steps = EmrAddStepsOperator(
    task_id='add_steps_to_cluster',
    job_flow_id="{{ task_instance.xcom_pull(task_ids='create_emr_cluster', key='return_value') }}",
    steps=steps,
    aws_conn_id='aws_default',
    dag=dag,
)

# ESTA TASK AGUARDA O PROCESSO FINALIZAR
wait_for_steps = EmrStepSensor(
    task_id='wait_for_steps',
    job_flow_id="{{ task_instance.xcom_pull(task_ids='create_emr_cluster', key='return_value') }}",
    step_id="{{ task_instance.xcom_pull(task_ids='add_steps_to_cluster', key='return_value')[0] }}",
    aws_conn_id='aws_default',
    poke_interval=20,  # VERIFICA A CADA 60 SEGUNDOS (VOCÊ PODE ALTERAR)
    timeout=3600,      # ESPERA DURANTE 1 HORA (VOCÊ PODE ALTERAR)
    dag=dag,
)

# ESTA TASK DESLIGA O CLUSTER APÓS FINALIZAR OU FALHAR
terminate_cluster = EmrTerminateJobFlowOperator(
    task_id='terminate_emr_cluster',
    job_flow_id="{{ task_instance.xcom_pull(task_ids='create_emr_cluster', key='return_value') }}",
    aws_conn_id='aws_default',
    trigger_rule="all_done",  # DESLIGA O CLUSTER MESMO QUE FALHAR PARA EVITAR CUSTOS DESNECESSÁRIOS
    dag=dag,
)

# AQUI DEFINIMOS A ORDEM DE EXECUÇÃO DAS TASKS
create_cluster >> add_steps >> wait_for_steps >> terminate_cluster