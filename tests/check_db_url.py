from app.database.session import engine

print(f'Engine URL: {engine.url}')
print(f'Database: {engine.url.database}')
print(f'Host: {engine.url.host}')
print(f'Port: {engine.url.port}')
print(f'Username: {engine.url.username}')
print(f'Driver: {engine.url.drivername}')
