
from contextlib import contextmanager
import os
import psycopg
import subprocess

DEBUG_MODE = False
COUNTRY = "france"
REGION = ""

GEOFABRIK_BASE_URL = "https://download.geofabrik.de/europe"
PBF_FILE_EXTENSION = "-latest.osm.pbf"
PBF_FOLDER_PATH = "res/pbf"

DB_HOST = "localhost"
DB_PORT = 5432
POSTGRES = "postgres"
DB_USER = POSTGRES
DB_PASSWORD = DB_USER

def get_region_or_country():
    return REGION if REGION else COUNTRY

@contextmanager
def get_db_connection(db_name):
    connection = psycopg.connect(host=DB_HOST, port=DB_PORT, dbname=db_name, user=DB_USER, password=DB_PASSWORD)
    try:
        yield connection
    finally:
        connection.close()

def osm_db_exists(db_name):
    with get_db_connection(POSTGRES) as connection:
        with connection.cursor() as cursor:
            cursor.execute(f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'")
            one = cursor.fetchone()
        return one is not None   

def osm_db_table_exists(db_name, table_name):
    with get_db_connection(db_name) as connection:
        with connection.cursor() as cursor:
            cursor.execute(f"SELECT 1 FROM pg_tables WHERE tablename = '{table_name}'")
            one = cursor.fetchone()
        return one is not None  

def get_osm_pbf_file_url():    
    return f"{GEOFABRIK_BASE_URL}/{COUNTRY}/{REGION}{PBF_FILE_EXTENSION}" if REGION \
        else f"{GEOFABRIK_BASE_URL}/{COUNTRY}{PBF_FILE_EXTENSION}"

def download_osm_pbf_file(osm_pbf_file_path):
    if not os.path.isfile(osm_pbf_file_path):
        print("OSM PBF file download started")
        command = [
            "wget", 
            "--directory-prefix", 
            PBF_FOLDER_PATH, 
            get_osm_pbf_file_url()
        ]
        result = subprocess.run(command, capture_output=not DEBUG_MODE, text=True)
        if result.returncode == 0:
            print("OSM PBF file download completed")
        else:
            print("OSM PBF file download failed")
    else:
        print("OSM PBF file download skipped")

def fill_osm_db(db_name):
    env = {
        "PGHOST": DB_HOST,
        "PGPORT": str(DB_PORT),
        "PGUSER": DB_USER,
        "PGPASSWORD": DB_PASSWORD,
        "PGDATABASE": db_name
    }
    if osm_db_table_exists(db_name, "osm2pgsql_properties"):
        print("OSM database update started")
        command = [
            "osm2pgsql-replication", 
            "update", 
            "--prefix", 
            db_name
        ]
        result = subprocess.run(command, env=env, capture_output=not DEBUG_MODE, text=True)
        if result.returncode == 0:
            print("OSM database update completed")
        else:
            print("OSM database update failed")
    else:
        print("OSM database initiaization started")
        osm_pbf_file_path = f"{PBF_FOLDER_PATH}/{db_name}{PBF_FILE_EXTENSION}"
        download_osm_pbf_file(osm_pbf_file_path)
        command = [
            "osm2pgsql",
            "--create", 
            "--prefix", 
            db_name, 
            "--slim", 
            "--style", 
            "/usr/share/osm2pgsql/default.style", 
            "--hstore", 
            "--multi-geometry",
            osm_pbf_file_path
        ]
        creation_result = subprocess.run(command, env=env, capture_output=not DEBUG_MODE, text=True)
        command = [
            "osm2pgsql-replication", 
            "init", 
            "--osm-file", 
            osm_pbf_file_path
        ]
        replication_result = subprocess.run(command, env=env, capture_output=True, text=True)
        if creation_result.returncode == 0 and replication_result.returncode == 0:
            print("OSM database initiaization completed")
        else:
            print("OSM database initiaization failed")

def create_osm_db():
    db_name = get_region_or_country()
    if not osm_db_exists(db_name):
        print("OSM database creation started")
        with get_db_connection(POSTGRES) as connection:
            connection.autocommit = True
            with connection.cursor() as cursor:
                cursor.execute(f"CREATE DATABASE {db_name}")
        with get_db_connection(db_name) as connection:
            with connection.cursor() as cursor:
                cursor.execute("CREATE EXTENSION postgis")
                cursor.execute("CREATE EXTENSION hstore")
                connection.commit()
        print("OSM database creation completed")
    else:
        print("OSM database creation skipped")
    fill_osm_db(db_name)

if __name__ == "__main__":
    #DEBUG_MODE = True
    REGION = "bretagne"
    create_osm_db()
    