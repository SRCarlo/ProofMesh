CREATE TABLE IF NOT EXISTS agents(id TEXT PRIMARY KEY,name TEXT,role TEXT,owner TEXT,skill TEXT,scopes TEXT,capability INTEGER,adversarial INTEGER,private_key TEXT,public_key TEXT,score INTEGER,enabled INTEGER DEFAULT 1,verified_tasks INTEGER DEFAULT 0);
          CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,title TEXT,created DOUBLE PRECISION,status TEXT,mode TEXT,data TEXT,participants TEXT,steps TEXT,result TEXT,error TEXT);
          CREATE TABLE IF NOT EXISTS messages(nonce TEXT PRIMARY KEY,task_id TEXT,actor TEXT,body TEXT,signature TEXT);
          CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY,task_id TEXT,agent_id TEXT,stage TEXT,body TEXT,signature TEXT,artifact TEXT,UNIQUE(task_id,agent_id,stage));
          CREATE TABLE IF NOT EXISTS reviews(task_id TEXT,reviewer TEXT,subject TEXT,rating INTEGER,nonce TEXT UNIQUE,PRIMARY KEY(task_id,reviewer,subject));
          CREATE TABLE IF NOT EXISTS incidents(id TEXT PRIMARY KEY,created DOUBLE PRECISION,attack TEXT,actor TEXT,attempt TEXT,response TEXT,before_score INTEGER,after_score INTEGER,blocked INTEGER,task_id TEXT);
          CREATE TABLE IF NOT EXISTS events(id BIGSERIAL PRIMARY KEY,created DOUBLE PRECISION,kind TEXT,actor TEXT,task_id TEXT,message TEXT,detail TEXT,prev_hash TEXT,hash TEXT);
          CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
          INSERT INTO settings VALUES('halted','0') ON CONFLICT(key) DO NOTHING;
