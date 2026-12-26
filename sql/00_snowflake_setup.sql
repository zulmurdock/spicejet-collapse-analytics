-- Run this ONCE in a Snowflake worksheet, as ACCOUNTADMIN.
-- It creates a tiny warehouse (cheap), the database, the schemas and a limited role.

USE ROLE ACCOUNTADMIN;

-- X-Small is the smallest size. AUTO_SUSPEND = 60 means it switches itself off after 60 seconds
-- idle, so you only pay while queries run. Your trial credits will last a long time.
CREATE WAREHOUSE IF NOT EXISTS SPICEJET_WH
  WAREHOUSE_SIZE = 'XSMALL'
  AUTO_SUSPEND = 60
  AUTO_RESUME = TRUE
  INITIALLY_SUSPENDED = TRUE;

CREATE DATABASE IF NOT EXISTS SPICEJET;
CREATE SCHEMA IF NOT EXISTS SPICEJET.RAW;       -- Python loads here, untouched
CREATE SCHEMA IF NOT EXISTS SPICEJET.STAGING;   -- dbt: cleaned 1:1 views
CREATE SCHEMA IF NOT EXISTS SPICEJET.MARTS;     -- dbt: analysis tables (Power BI reads these)

-- One role for the project, so you do not work as ACCOUNTADMIN day to day.
CREATE ROLE IF NOT EXISTS SPICEJET_LOADER;
GRANT USAGE, OPERATE ON WAREHOUSE SPICEJET_WH TO ROLE SPICEJET_LOADER;
GRANT ALL ON DATABASE SPICEJET TO ROLE SPICEJET_LOADER;
GRANT ALL ON ALL SCHEMAS IN DATABASE SPICEJET TO ROLE SPICEJET_LOADER;
GRANT ALL ON FUTURE TABLES IN SCHEMA SPICEJET.RAW TO ROLE SPICEJET_LOADER;

-- Replace YOUR_SNOWFLAKE_USERNAME with the username you log in with.
GRANT ROLE SPICEJET_LOADER TO USER YOUR_SNOWFLAKE_USERNAME;
