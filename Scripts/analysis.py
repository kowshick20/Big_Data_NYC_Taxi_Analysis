# -*- coding: utf-8 -*-
"""
Created on Thu Apr  2 11:36:07 2026

@author: kowsh
"""

from pyspark.sql.functions import avg, col, count, hour, row_number, sum as spark_sum
from pyspark.sql.window import Window

# 1. Avg trip distance by RateCodeID
def avg_distance_by_rate(df):
    return df.groupBy("RateCodeID") \
             .agg(avg("trip_distance").alias("avg_distance"))

# 2. Passenger count vs trip distance
def passenger_vs_distance(df):
    return df.groupBy("passenger_count") \
             .agg(avg("trip_distance").alias("avg_distance"))

# 3. Trips per hour
def trips_per_hour(df):
    df = df.withColumn("hour", hour("pickup_time"))
    return df.groupBy("hour") \
             .agg(count("*").alias("trip_count"))

# 4. Store-and-forward frequency
def store_forward_analysis(df):
    return df.groupBy("store_and_fwd_flag") \
             .agg(count("*").alias("count"))

def hotspot_analysis(df):
    hotspot_counts = df.groupBy("time_period", "pickup_lon_bin", "pickup_lat_bin") \
        .agg(count("*").alias("trip_count"))

    ranking_window = Window.partitionBy("time_period").orderBy(col("trip_count").desc())

    return hotspot_counts.withColumn("hotspot_rank", row_number().over(ranking_window)) \
        .orderBy("time_period", "hotspot_rank")

def hourly_location_demand(df):
    hourly_location_counts = df.withColumn("pickup_hour", hour("pickup_time")) \
        .groupBy("pickup_hour", "pickup_lon_bin", "pickup_lat_bin") \
        .agg(count("*").alias("trip_count"))

    ranking_window = Window.partitionBy("pickup_hour").orderBy(col("trip_count").desc())

    return hourly_location_counts.withColumn(
        "location_rank",
        row_number().over(ranking_window)
    ).orderBy("pickup_hour", "location_rank")

def hourly_location_price_analysis(df):
    return df.withColumn("pickup_hour", hour("pickup_time")) \
        .groupBy("pickup_hour", "pickup_lon_bin", "pickup_lat_bin") \
        .agg(
            avg("fare_amount").alias("avg_fare_amount"),
            avg("total_amount").alias("avg_total_amount"),
            avg("trip_distance").alias("avg_trip_distance"),
            count("*").alias("trip_count"),
            (
                spark_sum("total_amount") / spark_sum("trip_distance")
            ).alias("fare_per_mile")
        ) \
        .orderBy("pickup_hour", col("trip_count").desc())
