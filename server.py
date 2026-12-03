"""CIVISMART AI: independent rule-based grievance prototype."""
import os, sqlite3, json, secrets, hmac, base64, re, hashlib, time, threading
from datetime import datetime, timezone, timedelta
from contextlib import contextmanager
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit
ROOT = Path(__file__).resolve().parent
DB = os.getenv('DATABASE_PATH', str(ROOT / 'complaints.db'))
DEPTS = {'water':'Water Supply','waste':'Sanitation','road':'Roads & Highways','drain':'Drainage','light':'Street Lighting','transport':'Public Transport','electric':'Electricity','other':'Central Help Desk'}
KEYS = {'water':['water','pipe','தண்ணீர்','குடிநீர்'], 'waste':['garbage','trash','waste','sanitation','public toilet','குப்பை','கழிப்பறை'], 'road':['pothole','road','சாலை','குழி'], 'drain':['drain','sewer','flood','சாக்கடை','வடிகால்'], 'light':['streetlight','street light','விளக்கு'], 'transport':['bus','பேருந்து'], 'electric':['electricity','power outage','மின்சாரம்','மின்தடை']}
RATE={}; RATE_LOCK=threading.Lock()
def rate(ip, action, maximum):
    t=time.monotonic()
    with RATE_LOCK:
        if len(RATE)>5000:
            for k in list(RATE):
                if t-RATE[k][0]>60: del RATE[k]
        key=(ip,action); start,count=RATE.get(key,(t,0))
        if t-start>=60: start,count=t,0
        if count>=maximum or (key not in RATE and len(RATE)>=5000): return False
        RATE[key]=(start,count+1); return True

def digest(value): return hashlib.sha256(value.encode()).hexdigest()
def password_hash(password):
    salt=secrets.token_hex(16)
    return salt+':'+hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()
def password_ok(password, stored):
    salt,expected=stored.split(':')
    actual=hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()
    return hmac.compare_digest(actual,expected)
def create_user(c, username, password, role, department=''):
    if not isinstance(username,str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{3,40}',username): raise ValueError('Username: 3–40 letters, digits, dot, dash or underscore')
    if not isinstance(password,str) or not 12<=len(password)<=128: raise ValueError('Password must contain 12–128 characters')
    if role!='admin' and username.lower()=='admin': raise ValueError('Username unavailable')
    if role=='officer' and department not in DEPTS.values(): raise ValueError('Invalid officer department')
    try: c.execute('INSERT INTO users(username,password_hash,role,department) VALUES(?,?,?,?)',(username.lower(),password_hash(password),role,department))
    except sqlite3.IntegrityError: raise ValueError('Username unavailable')
def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
@contextmanager
def connect():
    c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON')
    try:
        with c: yield c
    finally: c.close()
def photo(value):
    if not value: return ''
    if not isinstance(value,str) or len(value)>1100000: raise ValueError('Image too large (maximum 750 KB)')
    m=re.fullmatch(r'data:image/(jpeg|png);base64,([A-Za-z0-9+/=]+)',value)
    if not m: raise ValueError('Only JPEG and PNG photos supported')
    try: raw=base64.b64decode(m[2],validate=True)
    except Exception: raise ValueError('Invalid photo')
    if len(raw)>750000 or not (raw.startswith(b'\xff\xd8\xff') if m[1]=='jpeg' else raw.startswith(b'\x89PNG\r\n\x1a\n')): raise ValueError('Invalid or oversized photo')
    return value
def init():
    with connect() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS complaints(id TEXT PRIMARY KEY,title TEXT NOT NULL,description TEXT NOT NULL,location TEXT NOT NULL,department TEXT NOT NULL,status TEXT NOT NULL,created TEXT NOT NULL,due TEXT NOT NULL,resolution TEXT NOT NULL DEFAULT '', report_photo TEXT NOT NULL DEFAULT '', resolution_photo TEXT NOT NULL DEFAULT ''); CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT NOT NULL,actor TEXT NOT NULL,note TEXT NOT NULL,at TEXT NOT NULL);''')
        for col in ('report_photo','resolution_photo'):
            if col not in [r[1] for r in c.execute('PRAGMA table_info(complaints)')]: c.execute("ALTER TABLE complaints ADD COLUMN "+col+" TEXT NOT NULL DEFAULT ''")
        c.executescript("""CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY,password_hash TEXT NOT NULL,role TEXT NOT NULL,department TEXT NOT NULL DEFAULT ''); CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,username TEXT NOT NULL REFERENCES users(username),expires TEXT NOT NULL);""")
        for col in ('owner','assigned_to'):
            if col not in [r[1] for r in c.execute('PRAGMA table_info(complaints)')]: c.execute('ALTER TABLE complaints ADD COLUMN '+col+" TEXT NOT NULL DEFAULT ''")
        bootstrap=os.getenv('ADMIN_PASSWORD','')
        if bootstrap and not c.execute("SELECT 1 FROM users WHERE username='admin'").fetchone(): create_user(c,'admin',bootstrap,'admin')
def route(category, text):
    if category in DEPTS: return DEPTS[category]
    matches={k:sum(word in text.casefold() for word in words) for k,words in KEYS.items()}; winners=[k for k,v in matches.items() if v>0]
    return DEPTS[winners[0]] if len(winners)==1 else DEPTS['other']
def event(c, ident, actor, note): c.execute('INSERT INTO events(id,actor,note,at) VALUES(?,?,?,?)',(ident,actor,note,now()))
def record(c, ident):
    row=c.execute('SELECT * FROM complaints WHERE id=?',(ident,)).fetchone()
    if not row: return None
    r=dict(row); r['overdue']=r['due']<now() and r['status'] not in ('Closed','Awaiting verification'); r['events']=[dict(e) for e in c.execute('SELECT actor,note,at FROM events WHERE id=? ORDER BY seq',(ident,))]; return r
class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass
    def reply(self,data,status=200):
        body=json.dumps(data,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Frame-Options','DENY'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def user(self,c):
        auth=self.headers.get('Authorization','')
        if not auth.startswith('Bearer ') or len(auth)>150: return None
        return c.execute('SELECT u.username,u.role,u.department FROM sessions s JOIN users u ON u.username=s.username WHERE s.token_hash=? AND s.expires>?',(digest(auth[7:]),now())).fetchone()
    def permitted(self,user,r):
        if not user: return False
        return user['role']=='admin' or (user['role']=='officer' and user['department']==r['department']) or (user['role']=='citizen' and r['owner']==user['username'])
    def payload(self):
        n=int(self.headers.get('Content-Length','0')); 
        if not 0<n<=1150000: raise ValueError('Invalid request size')
        data=json.loads(self.rfile.read(n));
        if not isinstance(data,dict): raise ValueError('Invalid request')
        return data
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=='/':
            body=(ROOT/'index.html').read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Frame-Options','DENY'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body); return
        if path=='/health':
            with connect() as c: c.execute('SELECT 1').fetchone()
            return self.reply({'ok':True})
        if path=='/api/public/analytics':
            # Only aggregate service counts: no identities, addresses, tracking IDs or photos.
            with connect() as c:
                counts=[dict(x) for x in c.execute('SELECT status,COUNT(*) AS total FROM complaints GROUP BY status')]
                departments=[dict(x) for x in c.execute('SELECT department,COUNT(*) AS total FROM complaints GROUP BY department')]
                days=[(datetime.now(timezone.utc)-timedelta(days=i)).strftime('%Y-%m-%d') for i in range(6,-1,-1)]
                daily={x['day']:x['total'] for x in c.execute('SELECT substr(created,1,10) AS day,COUNT(*) AS total FROM complaints WHERE created>=? GROUP BY day',(days[0],))}
                avg=c.execute("SELECT AVG(julianday(e.closed_at)-julianday(c.created)) FROM complaints c JOIN (SELECT id,MAX(at) AS closed_at FROM events GROUP BY id) e ON e.id=c.id WHERE c.status='Closed'").fetchone()[0]
                return self.reply({'counts':counts,'departments':departments,'trend':[{'day':d,'total':daily.get(d,0)} for d in days],'average_resolution_days':round(max(0,avg),2) if avg is not None else None})
        if path in ('/api/staff','/api/mine','/api/admin'):
            with connect() as c:
                u=self.user(c)
                if not u: return self.reply({'error':'Sign in required'},401)
                if path=='/api/mine' and u['role']=='citizen': rows=c.execute('SELECT id FROM complaints WHERE owner=? ORDER BY created DESC LIMIT 200',(u['username'],))
                elif path=='/api/staff' and u['role']=='officer': rows=c.execute('SELECT id FROM complaints WHERE department=? ORDER BY created DESC LIMIT 200',(u['department'],))
                elif path=='/api/admin' and u['role']=='admin':
                    counts=[dict(x) for x in c.execute('SELECT department,status,COUNT(*) AS total FROM complaints GROUP BY department,status')]
                    officers=[dict(x) for x in c.execute("SELECT username,department FROM users WHERE role='officer' ORDER BY username")]
                    overdue=c.execute("SELECT COUNT(*) FROM complaints WHERE due<? AND status NOT IN ('Closed','Awaiting verification')",(now(),)).fetchone()[0]
                    return self.reply({'counts':counts,'officers':officers,'overdue':overdue,'departments':DEPTS,'complaints':[record(c,x['id']) for x in c.execute('SELECT id FROM complaints ORDER BY created DESC LIMIT 200')]})
                else: return self.reply({'error':'Role not allowed'},403)
                return self.reply([record(c,row['id']) for row in rows])
        m=re.fullmatch(r'/api/complaints/(CS-[A-F0-9]{24})',path)
        if m:
            with connect() as c:
                u=self.user(c); r=record(c,m[1])
                if not u: return self.reply({'error':'Sign in required'},401)
                if not r or not self.permitted(u,r): return self.reply({'error':'Complaint not found'},404)
                return self.reply(r)
        return self.reply({'error':'Not found'},404)
    def do_POST(self):
        path=urlsplit(self.path).path
        try:
            data=self.payload()
            if path in ('/api/register','/api/login'):
                if not rate(self.client_address[0],path,20): return self.reply({'error':'Too many requests. Try again in a minute.'},429)
                username=data.get('username',''); password=data.get('password','')
                if not isinstance(username,str) or not isinstance(password,str) or len(username)>40 or len(password)>128: raise ValueError('Invalid credentials')
                with connect() as c:
                    if path=='/api/register': create_user(c,username,password,'citizen'); c.commit(); return self.reply({'ok':True},201)
                    u=c.execute('SELECT * FROM users WHERE username=?',(username.lower(),)).fetchone()
                    if not u or not password_ok(password,u['password_hash']): return self.reply({'error':'Invalid username or password'},401)
                    token=secrets.token_urlsafe(32); expiry=(datetime.now(timezone.utc)+timedelta(hours=8)).isoformat(timespec='seconds')
                    c.execute('DELETE FROM sessions WHERE expires<=?',(now(),)); c.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(token),u['username'],expiry)); c.commit()
                    return self.reply({'token':token,'username':u['username'],'role':u['role'],'department':u['department']})
            if path=='/api/logout':
                with connect() as c:
                    auth=self.headers.get('Authorization','')
                    if auth.startswith('Bearer '): c.execute('DELETE FROM sessions WHERE token_hash=?',(digest(auth[7:]),)); c.commit()
                return self.reply({'ok':True})
            if path=='/api/admin/officers':
                with connect() as c:
                    u=self.user(c)
                    if not u or u['role']!='admin': return self.reply({'error':'Admin access required'},403)
                    create_user(c,data.get('username'),data.get('password'),'officer',DEPTS.get(data.get('department'),'')); c.commit()
                    return self.reply({'ok':True},201)
            if path=='/api/route':
                return self.reply({'department':route(data.get('category'),str(data.get('title',''))+' '+str(data.get('description','')))})
            if path=='/api/complaints':
                if not all(isinstance(data.get(k),str) for k in ('title','description','location')): raise ValueError('Text fields required')
                title=data['title'].strip(); desc=data['description'].strip(); loc=data['location'].strip()
                if not (3<=len(title)<=120 and 5<=len(desc)<=2000 and 2<=len(loc)<=200): raise ValueError('Enter a valid title, description and location')
                ident='CS-'+secrets.token_hex(12).upper(); dept=route(data.get('category'),title+' '+desc); created=now(); image=photo(data.get('photo')); due=(datetime.now(timezone.utc)+timedelta(days=2)).isoformat(timespec='seconds')
                with connect() as c:
                    u=self.user(c)
                    if not u or u['role']!='citizen': return self.reply({'error':'Citizen login required'},401)
                    if not rate(u['username'],'complaint',10): return self.reply({'error':'Report limit reached'},429)
                    c.execute('INSERT INTO complaints(id,title,description,location,department,status,created,due,report_photo,owner) VALUES(?,?,?,?,?,?,?,?,?,?)',(ident,title,desc,loc,dept,'Submitted',created,due,image,u['username'])); event(c,ident,'System','Assigned to '+dept); c.commit(); return self.reply(record(c,ident),201)
            m=re.fullmatch(r'/api/(staff|citizen)/(CS-[A-F0-9]{24})',path)
            if not m: return self.reply({'error':'Not found'},404)
            actor,ident=m.groups()
            with connect() as c:
                c.execute('BEGIN IMMEDIATE'); r=record(c,ident)
                u=self.user(c)
                if not u: return self.reply({'error':'Sign in required'},401)
                if not r or not self.permitted(u,r): return self.reply({'error':'Complaint not found'},404)
                if u['role']!=('officer' if actor=='staff' else 'citizen'): return self.reply({'error':'Role not allowed'},403)
                if actor=='staff' and r['assigned_to'] and r['assigned_to']!=u['username']: return self.reply({'error':'Assigned to another officer'},403)
                action=data.get('action'); status=r['status']; note=''; changes={}
                if actor=='staff':
                    if action=='accept' and status in ('Submitted','Reopened'): changes={'status':'In progress','assigned_to':u['username']}; note='Officer accepted complaint'
                    elif action=='resolve' and status=='In progress':
                        proof=str(data.get('note','')).strip()
                        if not 5<=len(proof)<=1000: raise ValueError('Resolution evidence note required')
                        changes={'status':'Awaiting verification','resolution':proof,'resolution_photo':photo(data.get('photo'))}; note='Resolution submitted for citizen verification'
                    elif action=='transfer' and status in ('Submitted','In progress','Reopened'):
                        dest=data.get('department')
                        if dest not in DEPTS or DEPTS[dest]==r['department']: raise ValueError('Select a different department')
                        reason=str(data.get('note') or '').strip()
                        if not 3<=len(reason)<=500: raise ValueError('Transfer reason required (3–500 characters)')
                        changes={'department':DEPTS[dest],'status':'Submitted','assigned_to':''}; note='Transferred from '+r['department']+' to '+DEPTS[dest]+': '+reason
                    else: raise ValueError('Action not allowed in current status')
                elif status=='Awaiting verification' and action in ('confirm','reopen'):
                    reason=str(data.get('note') or '').strip()
                    if action=='reopen' and not 3<=len(reason)<=500: raise ValueError('Reopening reason required (3–500 characters)')
                    changes={'status':'Closed' if action=='confirm' else 'Reopened'}
                    if action=='reopen': changes['assigned_to']=''
                    note='Citizen confirmed resolution' if action=='confirm' else 'Citizen disputed resolution: '+reason
                else: raise ValueError('Action not allowed in current status')
                for k,v in changes.items(): c.execute('UPDATE complaints SET '+k+'=? WHERE id=?',(v,ident))
                event(c,ident,actor.title()+': '+u['username'],note); c.commit(); return self.reply(record(c,ident))
        except (ValueError,TypeError,KeyError) as e: return self.reply({'error':str(e)},400)
if __name__=='__main__':
    init(); ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','8000'))),Handler).serve_forever()
