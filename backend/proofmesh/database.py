"""Serialized PostgreSQL connection with safe reconnect boundaries; SQLite for tests."""
from pathlib import Path
import logging, os, re, sqlite3, ssl, time
from urllib.parse import urlsplit, unquote, parse_qs

ROOT=Path(__file__).resolve().parents[1]
log=logging.getLogger(__name__)

class DatabaseUnavailable(RuntimeError):
    """Storage connection unavailable; a write may have reached the server."""

class Row(dict):
    def __getitem__(self,key):return list(self.values())[key] if isinstance(key,int) else super().__getitem__(key)

class Cursor:
    def __init__(self,rows,rowcount):
        self.rows=iter(rows);self.rowcount=rowcount
    def fetchone(self):return next(self.rows,None)
    def fetchall(self):return list(self.rows)
    def __iter__(self):return self.rows

class Postgres:
    def __init__(self,url):
        self.url=url;self.conn=None;self.in_tx=False
        # Retain psycopg on Render when available. Windows can use pure Python pg8000.
        try:
            import psycopg
            self.driver=psycopg
            self.driver_name='psycopg'
        except ImportError:
            import pg8000.dbapi as pg
            self.driver=pg;self.driver_name='pg8000'
        self._connect()
    def _connect(self):
        try:
            if self.driver_name=='psycopg':
                from psycopg.rows import dict_row
                self.conn=self.driver.connect(self.url,autocommit=True,row_factory=dict_row,connect_timeout=8,prepare_threshold=None)
            else:
                u=urlsplit(self.url);q=parse_qs(u.query)
                if q.get('sslmode',['require'])[0] not in ('require','verify-ca','verify-full'):
                    raise ValueError('Neon requires TLS')
                self.conn=self.driver.connect(user=unquote(u.username or ''),password=unquote(u.password or ''),host=u.hostname,port=u.port or 5432,database=unquote(u.path.lstrip('/')),ssl_context=ssl.create_default_context(),timeout=8)
                self.conn.autocommit=True
        except Exception as e:
            self.conn=None
            log.warning('Database connection failed (%s)',type(e).__name__)
            raise DatabaseUnavailable('Database connection unavailable') from None
    def _disconnect(self):
        c,self.conn=self.conn,None
        if c is not None:
            try:c.close()
            except Exception:pass
    def _transient(self,e):
        code=getattr(e,'sqlstate',None)
        if not code and e.args and isinstance(e.args[0],dict):code=e.args[0].get('C')
        return isinstance(e,(OSError,self.driver.InterfaceError,self.driver.OperationalError)) or bool(code and (code.startswith('08') or code in ('57P01','57P02','57P03')))
    def _raw(self,sql,params=()):
        c=self.conn.cursor()
        try:
            c.execute(sql,params)
            rows=[]
            if c.description:
                names=[x[0] for x in c.description]
                rows=[Row(r if isinstance(r,dict) else zip(names,r)) for r in c.fetchall()]
            return Cursor(rows,c.rowcount)
        finally:
            try:c.close()
            except Exception:pass
    def _ensure(self):
        if self.conn is None:self._connect()
    def execute(self,sql,params=()):
        if isinstance(params,dict):
            names=re.findall(r':([A-Za-z_][A-Za-z_0-9]*)',sql)
            sql=re.sub(r':([A-Za-z_][A-Za-z_0-9]*)','%s',sql);params=tuple(params[n] for n in names)
        else:sql=sql.replace('?','%s')
        read=sql.lstrip().upper().startswith('SELECT ')
        for attempt in range(2):
            try:
                if self.in_tx and self.conn is None:raise DatabaseUnavailable('Transaction connection lost')
                self._ensure()
                return self._raw(sql,params)
            except DatabaseUnavailable:raise
            except Exception as e:
                if not self._transient(e):raise
                self._disconnect()
                if self.in_tx or not read or attempt:raise DatabaseUnavailable('Database connection interrupted; refresh before retrying') from None
    def __enter__(self):
        if self.in_tx:raise RuntimeError('Nested database transaction unsupported')
        # Reconnect at a safe boundary, never replay any transaction or write.
        self.execute('SELECT 1')
        self.in_tx=True
        try:self.execute('BEGIN')
        except BaseException:
            self.in_tx=False;self._disconnect();raise
        return self
    def __exit__(self,typ,value,tb):
        try:
            if self.conn is None and typ is None:raise DatabaseUnavailable('Transaction connection lost; refresh before retrying')
            if self.conn is not None:
                try:self.execute('ROLLBACK' if typ else 'COMMIT')
                except Exception:
                    self._disconnect()
                    if typ is None:raise
        finally:self.in_tx=False
        return False
    def close(self):self._disconnect()

def open_database(path):
    if isinstance(path,str) and path.startswith(('postgres://','postgresql://')):
        for attempt in range(3):
            db=None
            try:
                db=Postgres(path)
                with db:
                    for sql in (ROOT/'migrations/001_neon.sql').read_text().split(';'):
                        if sql.strip():db.execute(sql)
                return db,'Neon PostgreSQL'
            except DatabaseUnavailable:
                if db:db.close()
                if attempt==2:raise
                time.sleep(1+attempt)
            except Exception:
                if db:db.close()
                raise
    if str(path)!=':memory:':
        p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);p.touch(mode=0o600,exist_ok=True)
        try:os.chmod(p,0o600)
        except OSError:pass
    db=sqlite3.connect(str(path),check_same_thread=False);db.row_factory=sqlite3.Row
    db.executescript((ROOT/'migrations/001_sqlite.sql').read_text());return db,'SQLite (local fallback)'
