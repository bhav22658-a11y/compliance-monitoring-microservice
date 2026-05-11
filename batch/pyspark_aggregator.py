from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType
import os

spark = SparkSession.builder \
    .appName("ComplianceBatchAggregator") \
    .config("spark.sql.shuffle.partitions", "8") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")


def load_breach_report(path="data/breach_report.csv"):
    df = spark.read.csv(path, header=True, inferSchema=True)
    print(f"Breach records loaded: {df.count():,}")
    return df


def aggregate_by_account(df):
    """Aggregate flagged transactions per account for Snowflake exception report."""
    return df.groupBy("account_id", "breach_type") \
        .agg(
            F.count("txn_id").alias("breach_count"),
            F.round(F.sum(F.col("amount").cast(DoubleType())), 2).alias("total_amount_flagged"),
            F.min("timestamp").alias("first_breach"),
            F.max("timestamp").alias("last_breach")
        ) \
        .orderBy("breach_count", ascending=False)


def aggregate_summary(df):
    """Overall breach summary for reconciliation stored procedure."""
    return df.groupBy("breach_type") \
        .agg(
            F.count("txn_id").alias("total_breaches"),
            F.countDistinct("account_id").alias("accounts_affected"),
            F.round(F.sum(F.col("amount").cast(DoubleType())), 2).alias("total_value_flagged")
        ) \
        .orderBy("total_breaches", ascending=False)


def save_outputs(df_account, df_summary):
    os.makedirs("data/exception_report", exist_ok=True)
    os.makedirs("data/summary", exist_ok=True)
    df_account.write.mode("overwrite").parquet("data/exception_report/")
    df_summary.write.mode("overwrite").parquet("data/summary/")
    print("Exception report and summary saved.")


if __name__ == "__main__":
    df = load_breach_report()

    print("\nException report by account:")
    df_account = aggregate_by_account(df)
    df_account.show(10)

    print("\nBreach summary:")
    df_summary = aggregate_summary(df)
    df_summary.show()

    save_outputs(df_account, df_summary)
    print("\nBatch aggregation complete. Ready for Snowflake load.")
