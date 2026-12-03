import os, tempfile, threading, unittest, json, urllib.request, urllib.error
import server
from http.server import ThreadingHTTPServer
PNG='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aG9sAAAAASUVORK5CYII='
PASS='test-only-password-123'
class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); server.DB=cls.tmp.name+'/test.db';os.environ['ADMIN_PASSWORD']=PASS;server.init();cls.http=ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=cls.http.serve_forever,daemon=True).start();cls.base='http://127.0.0.1:'+str(cls.http.server_port);cls.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    @classmethod
    def tearDownClass(cls): cls.http.shutdown();cls.http.server_close();cls.tmp.cleanup()
    def req(self,path,body=None,token=None,code=200):
        headers={'Content-Type':'application/json'}
        if token:headers['Authorization']='Bearer '+token
        r=urllib.request.Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
        try: res=self.opener.open(r,timeout=5)
        except urllib.error.HTTPError as e:res=e
        with res:self.assertEqual(res.status,code,(path,res.status));return json.load(res)
    def login(self,user):return self.req('/api/login',{'username':user,'password':PASS})['token']
    def test_workflow(self):
        self.assertTrue(self.req('/health')['ok']);self.req('/api/staff',code=401)
        self.assertEqual(self.req('/api/route',{'title':'தண்ணீர் குழாய்','category':'auto'})['department'],'Water Supply')
        self.assertEqual(self.req('/api/route',{'title':'unknown','category':'auto'})['department'],'Central Help Desk')
        self.assertEqual(self.req('/api/route',{'title':'water road','category':'auto'})['department'],'Central Help Desk')
        self.assertEqual(self.req('/api/route',{'title':'power outage','category':'auto'})['department'],'Electricity')
        for u in ('citizen1','citizen2'):self.req('/api/register',{'username':u,'password':PASS,'role':'admin'},code=201)
        self.req('/api/register',{'username':'admin','password':PASS},code=400)
        self.req('/api/login',{'username':'citizen1','password':'wrong'},code=401)
        citizen,other,admin=self.login('citizen1'),self.login('citizen2'),self.login('admin')
        self.req('/api/admin',token=citizen,code=403)
        self.req('/api/admin/officers',{'username':'bad','password':PASS,'department':'road'},token=citizen,code=403)
        for u,d in [('road1','road'),('water1','water'),('water2','water')]:self.req('/api/admin/officers',{'username':u,'password':PASS,'department':d},token=admin,code=201)
        road,water,water2=self.login('road1'),self.login('water1'),self.login('water2')
        self.req('/api/complaints',{'title':'Broken road','description':'Large pothole near school','location':'Demo Street'},code=401)
        self.req('/api/complaints',{'title':'x','description':'x','location':'x'},token=citizen,code=400)
        r=self.req('/api/complaints',{'title':'Broken road','description':'Large pothole near school','location':'Demo Street','photo':PNG},token=citizen,code=201);i=r['id'];self.assertEqual(r['department'],'Roads & Highways');self.assertEqual(r['report_photo'],PNG)
        self.req('/api/complaints/'+i,code=401);self.req('/api/complaints/'+i,token=other,code=404)
        self.assertEqual(len(self.req('/api/mine',token=citizen)),1);self.assertEqual(self.req('/api/mine',token=other),[])
        self.req('/api/staff/'+i,{'action':'accept'},code=401);self.req('/api/staff/'+i,{'action':'accept'},token=water,code=404)
        self.req('/api/citizen/'+i,{'action':'confirm'},token=citizen,code=400)
        self.req('/api/staff/'+i,{'action':'transfer','department':'water'},token=road,code=400)
        self.assertEqual(self.req('/api/staff/'+i,{'action':'transfer','department':'water','note':'Water pipe damage'},token=road)['department'],'Water Supply')
        self.assertEqual(self.req('/api/staff',token=road),[])
        self.req('/api/staff/'+i,{'action':'accept'},token=water)
        self.req('/api/staff/'+i,{'action':'resolve','note':'Unauthorized officer'},token=water2,code=403)
        r=self.req('/api/staff/'+i,{'action':'resolve','note':'Pipe repaired','photo':PNG},token=water);self.assertEqual(r['status'],'Awaiting verification');self.assertEqual(r['resolution_photo'],PNG)
        self.req('/api/citizen/'+i,{'action':'confirm'},token=other,code=404)
        self.req('/api/citizen/'+i,{'action':'reopen'},token=citizen,code=400);self.assertEqual(self.req('/api/citizen/'+i,{'action':'reopen','note':'Leak continues'},token=citizen)['status'],'Reopened')
        self.req('/api/staff/'+i,{'action':'accept'},token=water);self.req('/api/staff/'+i,{'action':'resolve','note':'Leak repaired again'},token=water)
        self.assertEqual(self.req('/api/citizen/'+i,{'action':'confirm'},token=citizen)['status'],'Closed');self.assertEqual(self.req('/api/complaints/'+i,token=citizen)['status'],'Closed')
        self.assertEqual(self.req('/api/admin',token=admin)['counts'][0]['total'],1)
        self.req('/api/complaints',{'title':'Road issue','description':'A road problem','location':'Demo','photo':'data:text/html;base64,YQ=='},token=citizen,code=400)
        server.init()
        with server.connect() as c:
            self.assertEqual(server.record(c,i)['status'],'Closed');self.assertIn('Citizen confirmed resolution',server.record(c,i)['events'][-1]['note']);self.assertNotEqual(c.execute("SELECT password_hash FROM users WHERE username='citizen1'").fetchone()[0],PASS)
        self.req('/api/logout',{},token=citizen);self.req('/api/mine',token=citizen,code=401)
if __name__=='__main__':unittest.main(verbosity=2)
