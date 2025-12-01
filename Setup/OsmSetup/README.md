# OSM database setup

## Installation

Install the system packages

```
sudo apt install python3

sudo apt install postgresql

sudo apt install postgis

wget -qO- https://www.pgadmin.org/static/packages_pgadmin_org.pub | sudo gpg --dearmor -o /usr/share/keyrings/packages-pgadmin-org.gpg

sudo sh -c 'echo "deb [signed-by=/usr/share/keyrings/packages-pgadmin-org.gpg] https://ftp.postgresql.org/pub/pgadmin/pgadmin4/apt/$(lsb_release -cs) pgadmin4 main" > /etc/apt/sources.list.d/pgadmin4.list && apt update'

sudo apt install pgadmin4-web

sudo apt install osm2pgsql
```

Install the python packages

```
virtualenv venv

venv/bin/pip3 install -r requirements.txt
```

# Configuration

Edit the PostgreSQL configuration file

```
sudo nano /etc/postgresql/*/main/postgresql.conf

listen_addresses = '*'
```

Connect to the default PostgreSQL database

```
sudo -u postgres psql
```

Set the password of the default PostgreSQL database

```
ALTER USER postgres with encrypted password 'password';

\q
```
Restart the PostgreSQL service

```
sudo systemctl restart postgresql.service
```

Initialize the pgAdmin webserver

```
sudo /usr/pgadmin4/bin/setup-web.sh
```
