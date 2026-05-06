# -*- coding: utf-8 -*-
"""
Created on Thu Apr  2 11:34:16 2026

@author: kowsh
"""

from pyspark.sql import SparkSession

def create_spark_session():
    spark = SparkSession.builder \
        .appName("NYC Taxi Analysis") \
        .config("spark.hadoop.fs.file.impl", "org.apache.hadoop.fs.LocalFileSystem") \
        .getOrCreate()
    return spark



def load_csv(spark, path):
    df = spark.read.csv(
        path,
        header=True,
        inferSchema=True
    )
    return df