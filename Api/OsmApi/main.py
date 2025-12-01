from contextlib import contextmanager
from datetime import datetime
from xml.etree import ElementTree
from fastapi import FastAPI
import uvicorn
import psycopg

DB_NAME = "bretagne"

DB_HOST = "localhost"
DB_PORT = 5432
POSTGRES = "postgres"
DB_USER = POSTGRES
DB_PASSWORD = DB_USER

GPX_FOLDER_PATH = "out/gpx"

@contextmanager
def get_database_connection():
    connection = psycopg.connect(host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD)
    try:
        yield connection
    finally:
        connection.close()

def fetch_hiking_route_relation_members(hiking_route_ref):
    with get_database_connection() as connection:
        with connection.cursor() as cursor:
            query = f"""
                WITH hiking_route AS (
                    SELECT 
                        id,
                        tags,
                        members,
                        tags->>'ref' AS ref,
                        jsonb_array_length(members) AS total_members,
                        (
                            SELECT COUNT(*) 
                            FROM jsonb_array_elements(members) AS member
                            WHERE member->>'type' = 'R'
                        ) AS relation_members   
                    FROM {DB_NAME}_rels
                    WHERE 
                        tags->>'type' IN ('route', 'superroute') 
                        AND tags->>'route' IN ('foot', 'walking', 'hiking') 
                        AND tags->>'network' IN ('iwn', 'nwn', 'rwn')
                )
                SELECT
                    id,
                    tags,
                    members
                FROM hiking_route
                WHERE 
                    ref = '{hiking_route_ref}'
                    AND total_members = relation_members
            """
            cursor.execute(query)
            hiking_route_relation_members = cursor.fetchall()
        return hiking_route_relation_members  

def fetch_hiking_route_not_relation_members(hiking_route_ref):
    with get_database_connection() as connection:
        with connection.cursor() as cursor:
            query = f"""
                WITH hiking_route AS (
                    SELECT 
                        tags,
                        members,
                        jsonb_array_length(members) AS total_members,
                        (
                            SELECT COUNT(*) 
                            FROM jsonb_array_elements(members) AS member
                            WHERE 
                                member->>'type' IN ('W', 'N')
                        ) AS not_relation_members   
                    FROM {DB_NAME}_rels
                    WHERE id = {hiking_route_ref}
                )
                SELECT 
                    tags,
                    members
                FROM hiking_route
                WHERE total_members = not_relation_members
            """
            cursor.execute(query)
            hiking_route_not_relation_members = cursor.fetchall()
        return hiking_route_not_relation_members  

def fetch_hiking_route_way_nodes(hiking_route_way_ref):
    with get_database_connection() as connection:
        with connection.cursor() as cursor:
            query = f"""
                SELECT 
                    tags,
                    nodes
                FROM {DB_NAME}_ways
                WHERE id = {hiking_route_way_ref}
            """
            cursor.execute(query)
            hiking_route_way = cursor.fetchall()
        return hiking_route_way 
    
def fetch_hiking_route_node_coordinates(hiking_route_node_id):
    with get_database_connection() as connection:
        with connection.cursor() as cursor:
            query = f"""
                SELECT 
                    tags,
                    lat,
                    lon
                FROM {DB_NAME}_nodes
                WHERE id = {hiking_route_node_id}
            """
            cursor.execute(query)
            hiking_route_way = cursor.fetchall()
        return hiking_route_way 
    
def convert_coordinate(coordinate):
    string_coordinate = str(coordinate)
    return f"{string_coordinate[:-7]}.{string_coordinate[-7:]}"
    
def export_hiking_route_gpx(hiking_route):
    root = ElementTree.Element(
        "gpx", { 
            "xmlns": "http://www.topografix.com/GPX/1/1",
            "creator": "randosurmesure.fr",
            "version": "1.1",
            "xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance",
            "xsi:schemaLocation": "http://www.topografix.com/GPX/1/1/gpx.xsd"
        }
    )
    metadata = ElementTree.SubElement(root, "metadata")
    ElementTree.SubElement(metadata, "name").text = f"{hiking_route["relation_tags"]["ref"]}"
    copyright = ElementTree.SubElement(metadata, "copyright", author="OpenStreetMap and Contributors")
    ElementTree.SubElement(copyright, "license").text = "https://www.openstreetmap.org/copyright"
    link = ElementTree.SubElement(metadata, "link", href="randosurmesure.fr")
    ElementTree.SubElement(link, "text").text = "RandoSurMesure"
    ElementTree.SubElement(metadata, "time").text = datetime.now().isoformat()
    for relation_member in hiking_route["relation_members"]:
        for not_relation_member in relation_member["not_relation_members"]:
            trk = ElementTree.SubElement(root, "trk")
            ElementTree.SubElement(trk,"name").text = str(not_relation_member["way_id"])
            trkseg = ElementTree.SubElement(trk, "trkseg")
            for way_node in not_relation_member["way_nodes"]:
                ElementTree.SubElement(trkseg, "trkpt", lat=convert_coordinate(way_node["node_lat"]), lon=convert_coordinate(way_node["node_lon"]))
    data = f"<?xml version='1.0' encoding='UTF-8' standalone='no' ?>{ElementTree.tostring(root, encoding="UTF-8").decode("utf-8")}"
    gpx_file = open(f"{GPX_FOLDER_PATH}/{hiking_route["relation_tags"]["ref"]}.gpx", "w")
    gpx_file.write(data)

app = FastAPI()

@app.get("/hiking-route/{hiking_route_ref}")
def get_hiking_route(hiking_route_ref):
    hiking_route_relation_members = fetch_hiking_route_relation_members(hiking_route_ref)
    relation_members = []
    for hiking_route_relation_member in hiking_route_relation_members[0][2]:
        if hiking_route_relation_member["role"] not in ("alternative", "excursion", "approach", "connection"):
                    hiking_route_not_relation_members = fetch_hiking_route_not_relation_members(hiking_route_relation_member["ref"])
                    not_relation_members = []
                    for hiking_route_not_relation_member in hiking_route_not_relation_members[0][1]:
                        if hiking_route_not_relation_member["type"] == "W":
                            hiking_route_way_nodes = fetch_hiking_route_way_nodes(hiking_route_not_relation_member["ref"])
                            way_id = hiking_route_not_relation_member["ref"]
                            way_tags = {}
                            way_nodes = []
                            if len(hiking_route_way_nodes) > 0:
                                for hiking_route_way_node in hiking_route_way_nodes[0][1]:
                                    hiking_route_node_coordinates = fetch_hiking_route_node_coordinates(hiking_route_way_node)
                                    way_nodes.append({
                                        "node_id": hiking_route_way_node,
                                        "node_tags": hiking_route_node_coordinates[0][0],
                                        "node_lat": hiking_route_node_coordinates[0][1],
                                        "node_lon": hiking_route_node_coordinates[0][2]
                                    })
                                way_tags = hiking_route_way_nodes[0][0]
                            not_relation_members.append({
                                "way_id": way_id,
                                "way_tags": way_tags,
                                "way_nodes": way_nodes
                            })
                    relation_members.append({
                        "not_relation_id": hiking_route_relation_member["ref"],
                        "not_relation_tags": hiking_route_not_relation_members[0][0],
                        "not_relation_members": not_relation_members
                    })
    hiking_route = {
        "relation_id": hiking_route_relation_members[0][0],
        "relation_tags": hiking_route_relation_members[0][1],
        "relation_members": relation_members
    }
    #export_hiking_route_gpx(hiking_route)
    return hiking_route

if __name__ == "__main__":
    uvicorn.run("main:app", port=8080, reload=True)
    