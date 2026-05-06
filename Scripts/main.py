# -*- coding: utf-8 -*-
"""
Created on Thu Apr  2 11:36:33 2026

@author: kowsh
"""
import sys
sys.path.append("D:/TaxiDataSystem/Scripts")
import os
print("HADOOP_HOME:", os.environ.get("HADOOP_HOME"))
from load_data import create_spark_session, load_csv
from preprocessing import preprocess, create_hotspots
import pandas
from analysis import *

def main():
    spark = create_spark_session()

    # Load data
    df = load_csv(spark, "D:/TaxiDataSystem/Dataset/yellow_tripdata_2016-02.csv")

    # Preprocess
    df = preprocess(df)

    # Run analyses
    avg_dist = avg_distance_by_rate(df)
    passenger_dist = passenger_vs_distance(df)
    hourly_trips = trips_per_hour(df)
    store_flag = store_forward_analysis(df)
    df = create_hotspots(df)
    hotspots = hotspot_analysis(df)
    hourly_demand = hourly_location_demand(df)
    hourly_price = hourly_location_price_analysis(df)

    hotspots.show(10)
    hourly_demand.show(24)
    hourly_price.show(24)

    # Show results
    avg_dist.show()
    passenger_dist.show()
    hourly_trips.show()
    store_flag.show()


    #avg_dist.coalesce(1).write.mode("overwrite").csv(
    #"file:///D:/TaxiDataSystem/output/avg_distance", header=True
    #)
    avg_dist.toPandas().to_csv("D:/TaxiDataSystem/output/avg_distance.csv", index=False)
    passenger_dist.toPandas().to_csv("D:/TaxiDataSystem/output/passenger_distance.csv", index=False)
    hourly_trips.toPandas().to_csv("D:/TaxiDataSystem/output/hourly_trips.csv", index=False)
    store_flag.toPandas().to_csv("D:/TaxiDataSystem/output/store_flag.csv", index=False)
    hotspots_pd = hotspots.filter("hotspot_rank <= 10").toPandas()
    hotspots_pd.to_csv("D:/TaxiDataSystem/output/hotspots.csv", index=False)
    hourly_demand_pd = hourly_demand.filter("location_rank == 1").toPandas()
    hourly_demand_pd.to_csv("D:/TaxiDataSystem/output/hourly_location_demand.csv", index=False)
    hourly_price.toPandas().to_csv("D:/TaxiDataSystem/output/hourly_location_price.csv", index=False)
    #avg_dist.write.mode("overwrite").format("json").save("D:/TaxiDataSystem/output/test")
    # Save results
    #avg_dist.write.csv("D:/TaxiDataSystem/output/avg_distance", header=True)
    #hourly_trips.write.csv("D:/TaxiDataSystem/output/hourly_trips", header=True)

    spark.stop()

if __name__ == "__main__":
    main()
