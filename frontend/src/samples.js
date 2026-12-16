export const SAMPLES = [
  {
    name: 'Missing env var',
    service: 'orders-api',
    log: `==> Deploying orders-api
INFO:     Started server process [7]
Traceback (most recent call last):
  File "/app/app/settings.py", line 9, in <module>
    SENDGRID_KEY = os.environ["SENDGRID_API_KEY"]
KeyError: 'SENDGRID_API_KEY'
==> Exited with status 1`,
  },
  {
    name: 'DB pool',
    service: 'api-gateway',
    log: `ERROR [api-gateway] o.h.engine.jdbc.spi.SqlExceptionHelper :
HikariPool-1 - Connection is not available, request timed out after 30002ms (total=15, active=15, idle=0, waiting=27)
org.springframework.transaction.CannotCreateTransactionException: Could not open JPA EntityManager`,
  },
  {
    name: 'New failure',
    service: 'api-gateway',
    log: `org.postgresql.util.PSQLException: ERROR: prepared statement "S_1" already exists
  at org.postgresql.core.v3.QueryExecutorImpl.receiveErrorResponse
api-gateway 500 on roughly one request in five since PgBouncer was switched on`,
  },
]
