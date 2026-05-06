# -*- coding: utf-8 -*-
"""
Created on Thu Apr  2 11:35:30 2026

@author: kowsh
"""

from pyspark.sql.functions import col, floor, hour, to_timestamp, when

def preprocess(df):
    df = df.withColumn(
        "pickup_time",
        to_timestamp("tpep_pickup_datetime")
    ).withColumn(
        "dropoff_time",
        to_timestamp("tpep_dropoff_datetime")
    )

    # Remove nulls
    df = df.dropna()

    # Filter invalid values
    df = df.filter(col("trip_distance") > 0)

    return df


def create_hotspots(df):
    df = df.withColumn("pickup_lon_bin", floor(col("pickup_longitude") * 100)) \
        .withColumn("pickup_lat_bin", floor(col("pickup_latitude") * 100)) \
        .withColumn("pickup_hour", hour("pickup_time")) \
        .withColumn(
            "time_period",
            when((col("pickup_hour") >= 5) & (col("pickup_hour") < 12), "morning")
            .when((col("pickup_hour") >= 12) & (col("pickup_hour") < 17), "afternoon")
            .when((col("pickup_hour") >= 17) & (col("pickup_hour") < 22), "evening")
            .otherwise("night")
        )

    return df
