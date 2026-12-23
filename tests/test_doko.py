import concurrent.futures
import http.client
import json
import sqlite3
import tempfile
import threading
import unittest
import psycopg
from pathlib import Path
from unittest.mock import patch
from backend import engine as E
from backend.server import create_server
from backend.storage import OWNER, WorkspaceStore
from backend.migrate import migrate
from pg_helpers import temporary_dsn
from backend.translation import Translation, ApiError, NoRedirect


def state():
    fields = [{"key":"x","required":True,"type":"text"},
              {"key":"choice","type":"multi","options":"Первый;Второй;Третий","default":"Первый;Второй"},
              {"key":"company","type":"text","directory":"dir-supplier","column":"1","links":"tax=2;address=3"}]
    body = "{{x}} / {{choice}} / {{company}}"
    return dict(templates=[dict(id="t", title="Договор", published=True, version=1, fields=fields,
                body=body, packages=[{"title":"Приложение","body":"{{x}}"}],
                translations={"en":{"source":body,"text":"English {{x}} / {{choice}} / {{company}}"},
                              "uz":{"source":body,"text":"Uzbek {{x}} / {{choice}} / {{company}}"},
                              "ru":{"source":"old","text":"outdated"}})],
                drafts=[{"id":"draft-1","answers":{"company":"ООО Демо"}}],
                clauses=[],suppliers=[{"id":"m1","name":"ООО Демо","inn":"305000001"}],
                users=[],folders=[],audit=[],notices=[])


class EngineTests(unittest.TestCase):
    def test_expression(self):
        self.assertEqual(E.expression("IF(x>=100,ROUND(x*0.12,2),0)",{"x":1000}),120)
    def test_nested(self):
        self.assertEqual(E.render('{{#if a >= 1}}{{#if b == "x"}}OK{{else}}NO{{/if}}{{/if}}',[],{"a":2,"b":"x"}),"OK")
        self.assertEqual(E.render("{{#if a &gt; 1}}yes{{/if}}",[],{"a":3}),"yes")
    def test_repeat(self):
        self.assertEqual(E.render("{{#each items}}{{index}}. {{item}}{{/each}}",[],{"items":["a","b"]}),"1. a\n2. b")
    def test_service_lines(self):
        fields=[{"type":"repeat","key":"items"}]
        for items in [" Монтаж\r\n\r\nСвязь\nСервис ", ["Монтаж","", "Связь","Сервис"], "Монтаж;Связь;Сервис"]:
            answers={"items":items}
            self.assertEqual(E.render("{{items}}",fields,answers),"Монтаж\nСвязь\nСервис")
            self.assertEqual(E.render("{{#each items}}— {{item}}{{/each}}",fields,answers),"— Монтаж\n— Связь\n— Сервис")

    def test_conditional_required(self):
        self.assertEqual(E.missing([{"key":"a","required":True,"visibleWhen":'flag == "yes"'}],{"flag":"no"}),[])
    def test_morphology(self):
        self.assertEqual(E.morphology("Иванов Иван Иванович","gen"),"Иванова Ивана Ивановича")
    def test_form_fields(self):
        f = state()["templates"][0]["fields"][1]
        self.assertEqual(E.render("{{choice}}",[f],{}),"Первый, Второй")
        self.assertEqual(E.render("{{choice}}",[f],{"choice":["Второй","Третий"]}),"Второй, Третий")
        self.assertEqual(E.missing([{**f,"required":True}],{"choice":[]}),[{**f,"required":True}])
        self.assertEqual(E.choice_type({"type":"text","options":"a;b"}),"select")
        self.assertEqual(E.format_value("2026-12-14",{"type":"date"}),"14.12.2026")
    def test_numeric_draft_formula(self):
        fields = [{"key":"amount","type":"money"},{"key":"vat","type":"percent"},
                  {"key":"tax","type":"formula","formula":"ROUND(amount*vat/100, 2)","numericFormula":True,"required":True},
                  {"key":"total","type":"formula","formula":"amount+tax","numericFormula":True}]
        self.assertEqual(E.computed(fields,{"amount":1000,"vat":12})["tax"],120)
        self.assertEqual(E.computed(fields,{"amount":2000,"vat":12})["total"],2240)
        self.assertEqual(E.computed(fields,{"amount":1000})["tax"],"")
        self.assertEqual(E.computed(fields,{"amount":0,"vat":12})["tax"],0)
        self.assertEqual(E.computed([*fields,{"key":"bad","type":"formula","formula":"amount/0","numericFormula":True}],{"amount":1000,"vat":12})["bad"],"")
        self.assertEqual(E.computed([*fields,{"key":"bad","type":"formula","formula":'amount+"x"',"numericFormula":True}],{"amount":1000,"vat":12})["bad"],"")
    def test_formula_and_limits(self):
        fields=[{"key":"a","type":"number","min":1},{"key":"b","type":"formula","formula":"a*2"}]
        self.assertEqual(E.render("{{b}}",fields,{"a":12}),"24")
        self.assertEqual(E.missing(fields,{"a":0}),[fields[0]])


class APITests(unittest.TestCase):
    def setUp(self):
        self.dsn = temporary_dsn(self)
        self.start()
    def start(self):
        self.server = create_server(0,self.dsn)
        self.thread = threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
    def tearDown(self):
        self.stop()
    def call(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1",self.server.server_address[1],timeout=5)
        try:
            h = {"Content-Type":"application/json", **(headers or {})}
            raw = json.dumps(body,ensure_ascii=False).encode() if body is not None else None
            conn.request(method,path,body=raw,headers=h)
            response=conn.getresponse()
            raw=response.read()
            return response.status, json.loads(raw) if response.getheader("Content-Type","").startswith("application/json") else raw
        finally:
            conn.close()
    def save(self):
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":0,"state":state()}),(200,{"revision":1}))
    def test_identity_and_assets(self):
        self.assertEqual(self.call("GET","/api/me"),(200,{"authenticated":True,"storage":"PostgreSQL","id":"doko-loc"}))
        self.assertEqual(self.call("GET","/")[0],200)
        for filename in ("app.js","upgrade.js","i18n.js","engine.js","translation.js","workflow.js","style.css"):
            self.assertEqual(self.call("GET","/"+filename)[0],200)
        self.assertEqual(self.call("GET","/backend/server.py")[0],404)
        self.assertEqual(self.call("GET","/data/doko.sqlite")[0],404)
    def test_local_security(self):
        self.assertEqual(self.call("GET","/api/workspace",headers={"Host":"example.org"})[0],403)
        self.assertEqual(self.call("GET","/api/workspace",headers={"Origin":"https://example.org"})[0],403)
        self.assertEqual(self.call("GET","/api/workspace",headers={"Sec-Fetch-Site":"cross-site"})[0],403)
    def test_persistence_and_conflicts(self):
        self.assertEqual(self.call("GET","/api/workspace"),(200,{"revision":0,"state":None}))
        self.save()
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":0,"state":state()})[0],409)
        self.stop()
        self.start()
        self.assertEqual(self.call("GET","/api/workspace"),(200,{"revision":1,"state":state()}))
        with psycopg.connect(self.dsn) as db:
            self.assertEqual(db.execute("SELECT owner_id FROM doko_workspaces").fetchone()[0],OWNER)
    def test_draft_clause_persistence(self):
        workspace = state()
        template_body = workspace["templates"][0]["body"]
        workspace["clauses"] = [{"id":"c1","title":"Terms","text":"Reusable clause","status":"Стандартная","uses":1}]
        workspace["drafts"][0].update({"body":template_body+"\n\nReusable clause","answers":{"x":"Reusable clause"}})
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":0,"state":workspace}),(200,{"revision":1}))
        self.stop()
        self.start()
        status, data = self.call("GET","/api/workspace")
        self.assertEqual(status,200)
        self.assertEqual(data["state"]["clauses"][0]["uses"],1)
        self.assertTrue(data["state"]["drafts"][0]["body"].endswith("Reusable clause"))
        self.assertEqual(data["state"]["templates"][0]["body"],template_body)
    def test_return_and_print_record_persistence(self):
        workspace = state()
        draft = workspace["drafts"][0]
        draft["transfer"] = {"target": "Oracle", "externalId": "Oracle-demo", "state": "returned",
                             "returnInfo": {"id": "event-1", "remarks": "Исправить сумму"}}
        draft["transferHistory"] = [{"type": "return", "id": "event-1"}]
        draft["printEvents"] = [{"id": "print-1", "draftId": draft["id"], "state": "printed",
                                 "markState": "success", "versionId": "v1"}]
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":0,"state":workspace}),(200,{"revision":1}))
        self.stop()
        self.start()
        self.assertEqual(self.call("GET","/api/workspace"),(200,{"revision":1,"state":workspace}))

    def _submitted_workspace(self, target="Oracle", *, outcome="success", legacy=False):
        workspace = state()
        workspace["role"] = "Администратор"
        workspace["settings"] = {"notice": True}
        workspace["users"] = [{"id": "u1", "name": "Test User", "role": "Пользователь", "active": True}]
        draft = workspace["drafts"][0]
        version = {"id": "v1", "title": "Submitted", "body": "Approved text",
                   "fields": [], "answers": {}, "packages": [], "translations": {}}
        draft.update({"title": "Later local edit", "body": "Unsent text", "category": "Договор",
                      "ownerId": "u1", "author": "Test User", "fields": [], "answers": {},
                      "versions": [version], "transfer": {"state": outcome, "target": target,
                      "externalId": target+"-project", "versionId": "v1", "snapshot": "Approved text"}})
        if not legacy:
            draft["transfer"]["edition"] = version
        request = {"revision": 1, "action": "complete", "draftId": draft["id"], "target": target,
                   "externalId": target+"-project", "versionId": "v1", "eventId": "approval-1",
                   "number": "2026-001", "outcome": "success"}
        return workspace, request

    def test_approval_seals_transmitted_revision_and_locks_writes(self):
        workspace, request = self._submitted_workspace()
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":0,"state":workspace})[0],200)
        status,result = self.call("POST","/api/approval",request)
        self.assertEqual(status,200,result)
        d = result["state"]["drafts"][0]
        self.assertEqual(d["body"],"Approved text")
        self.assertEqual(d["transfer"]["state"],"completed")
        self.assertEqual(d["approval"]["protected"]["number"],"2026-001")
        self.assertEqual(d["approval"]["protected"]["versionId"],"v1")
        self.assertEqual(d["approval"]["signingState"],"success")
        self.assertEqual(len(d["approval"]["checksum"]),64)
        self.assertTrue(any(v.get("localBeforeApproval") and v["body"]=="Unsent text" for v in d["versions"]))
        self.assertEqual(result["state"]["notices"][0]["recipientId"],"u1")
        self.assertTrue(self.call("POST","/api/approval/verify",{"draftId":d["id"]})[1]["valid"])
        import copy
        for mutation in (lambda x:x["drafts"][0].update(body="tampered"),
                         lambda x:x["drafts"][0].update(approval=None),
                         lambda x:x["drafts"].clear(),
                         lambda x:x["drafts"][0]["approval"].update(checksum="fake")):
            changed=copy.deepcopy(result["state"]);mutation(changed)
            self.assertEqual(self.call("PUT","/api/workspace",{"revision":2,"state":changed})[0],423)
        result["state"]["drafts"][0]["printEvents"]=[{"id":"print-1","versionId":"v1"}]
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":2,"state":result["state"]})[0],200)
        self.stop();self.start()
        self.assertTrue(self.call("POST","/api/approval/verify",{"draftId":d["id"]})[1]["valid"])

    def test_approval_signing_retry_and_unknown_reconciliation(self):
        workspace, request=self._submitted_workspace("BPM",legacy=True)
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":0,"state":workspace})[0],200)
        request["outcome"]="failed"
        status,result=self.call("POST","/api/approval",request)
        self.assertEqual(status,200,result)
        approval=result["state"]["drafts"][0]["approval"];checksum=approval["checksum"]
        self.assertEqual(approval["signingState"],"failed")
        self.assertEqual(self.call("POST","/api/approval",request)[0],409)
        retry={**request,"action":"retry","revision":2,"outcome":"unknown"}
        status,result=self.call("POST","/api/approval",retry);self.assertEqual(status,200,result)
        self.assertEqual(result["state"]["drafts"][0]["approval"]["signingState"],"unknown")
        self.assertEqual(self.call("POST","/api/approval",{**retry,"revision":3})[0],422)
        status,result=self.call("POST","/api/approval",{**retry,"revision":3,"action":"reconcile","outcome":"success"})
        self.assertEqual(status,200,result)
        approval=result["state"]["drafts"][0]["approval"]
        self.assertEqual(approval["checksum"],checksum)
        self.assertEqual(approval["signingState"],"success")
        self.assertEqual(len(approval["attempts"]),3)
        self.assertEqual(self.call("POST","/api/approval",{**retry,"revision":4})[0],422)

    def test_approval_rejects_wrong_project_and_missing_transmitted_revision(self):
        workspace, request=self._submitted_workspace(legacy=True)
        workspace["drafts"][0]["versions"]=[]
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":0,"state":workspace})[0],200)
        self.assertEqual(self.call("POST","/api/approval",{**request,"externalId":"wrong"})[0],422)
        self.assertEqual(self.call("POST","/api/approval",request)[0],422)
        self.assertEqual(self.call("GET","/api/workspace")[1]["revision"],1)

    def test_client_cannot_create_approval_or_complete_as_user(self):
        workspace, request=self._submitted_workspace()
        workspace["role"]="Пользователь"
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":0,"state":workspace})[0],200)
        self.assertEqual(self.call("POST","/api/approval",request)[0],403)
        workspace["drafts"][0]["approval"]={"checksum":"fake"}
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":1,"state":workspace})[0],403)

    def test_database_unavailable(self):
        with patch.object(self.server.store, "read", side_effect=psycopg.OperationalError("secret")):
            status, body = self.call("GET", "/api/workspace")
        self.assertEqual(status,503)
        self.assertNotIn("secret", json.dumps(body))
        self.assertEqual(self.call("GET", "/api/workspace"),(200,{"revision":0,"state":None}))

    def test_owner_isolation(self):
        store = self.server.store
        self.assertEqual(store.write(0,state(),"another-owner"),(True,1))
        self.assertEqual(store.read()["state"],None)
        self.save()
        self.assertEqual(store.read("another-owner")["revision"],1)

    def test_concurrent_revision(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda n:self.call("PUT","/api/workspace",{"revision":0,"state":state()})[0],range(2)))
        self.assertEqual(sorted(results),[200,409])
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda n:self.call("PUT","/api/workspace",{"revision":1,"state":state()})[0],range(2)))
        self.assertEqual(sorted(results),[200,409])
        self.assertEqual(self.call("GET","/api/workspace")[1]["revision"],2)
    def test_generate_document_package_and_translations(self):
        self.save()
        status,b=self.call("POST","/api/generate",{"templateId":"t","answers":{"x":"ABC","company":"ООО Демо"}})
        self.assertEqual(status,200)
        self.assertEqual(b["document"],"ABC / Первый, Второй / ООО Демо\n\nEN\nEnglish ABC / Первый, Второй / ООО Демо\n\nUZ\nUzbek ABC / Первый, Второй / ООО Демо")
        self.assertEqual(b["package"],[{"title":"Приложение","document":"ABC"}])
        self.assertEqual(self.call("POST","/api/generate",{"templateId":"t","answers":{}})[1]["fields"],["x"])
        self.assertEqual(self.call("POST","/api/generate",{"templateId":"unknown","answers":{}})[0],404)
    def test_invalid_input(self):
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":0,"state":{}})[0],400)
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":True,"state":state()})[0],400)
        self.assertEqual(self.call("POST","/api/generate",[])[0],400)
        self.assertEqual(self.call("GET","/api/no-such-endpoint")[0],404)
        self.assertEqual(self.call("PUT","/api/workspace",{"revision":2**63,"state":state()})[0],400)
    def test_translation_http(self):
        self.assertEqual(self.call("GET","/api/translation/status"),(200,{"configured":False}))
        b={"source":"A {{name}}","from":"en","target":"ru"}
        self.assertEqual(self.call("POST","/api/translate",b)[0],503)
        self.server.translation=Translation("https://translation.example.test/api","demo")
        with patch.object(self.server.translation,"request",return_value={"text":"Б {{name}}"}):
            self.assertEqual(self.call("POST","/api/translate",b),(200,{"text":"Б {{name}}"}))
        with patch.object(self.server.translation,"request",return_value={"text":"Б {{wrong}}"}):
            self.assertEqual(self.call("POST","/api/translate",b)[0],422)
    def test_translation_contract(self):
        t=Translation("https://example.test/api","token")
        with patch.object(t,"request",return_value={"text":"B {{x}} {{y}}"}) as request:
            self.assertEqual(t.translate({"source":"A {{x}} {{y}}","from":"ru","target":"en"}),{"text":"B {{x}} {{y}}"})
            self.assertEqual(request.call_args.args[0]["markers"],["{{x}}","{{y}}"])
        self.assertFalse(Translation("http://example.test","token").configured)
        self.assertFalse(Translation("https://user:pass@example.test","token").configured)
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,"",{},"https://elsewhere.test"))


class StorageConfigTests(unittest.TestCase):
    def test_postgres_required(self):
        with self.assertRaisesRegex(ValueError, "DOKO_DATABASE_URL"):
            WorkspaceStore(None)

    def test_no_silent_sqlite_fallback(self):
        with patch("backend.storage.psycopg.connect", side_effect=psycopg.OperationalError("unavailable")):
            with self.assertRaises(psycopg.OperationalError):
                create_server(0,"postgresql://localhost/test")


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.store = WorkspaceStore(temporary_dsn(self))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name)/"legacy.sqlite"

    def source_db(self, rows):
        with sqlite3.connect(self.source) as db:
            db.execute("CREATE TABLE doko_workspaces (owner_id TEXT PRIMARY KEY, revision INTEGER, state TEXT, updated_at TEXT)")
            db.executemany("INSERT INTO doko_workspaces VALUES (?,?,?,?)", [
                (owner,revision,json.dumps(value,ensure_ascii=False),"2026-12-14T10:00:00+00:00")
                for owner,revision,value in rows
            ])

    def test_migration_and_repeat(self):
        second = state()
        second["drafts"].append({"id":"another","body":"O‘zbek"})
        self.source_db([(OWNER,7,state()),("adfs-owner",3,second)])
        original = self.source.read_bytes()
        self.assertEqual(migrate(self.source,self.store),(2,0))
        self.assertEqual(self.store.read(),{"revision":7,"state":state()})
        self.assertEqual(self.store.read("adfs-owner"),{"revision":3,"state":second})
        self.assertEqual(migrate(self.source,self.store),(0,2))
        self.assertEqual(self.source.read_bytes(),original)
        self.assertEqual(self.store.write(7,state()),(True,8))

    def test_conflict_rolls_back(self):
        self.source_db([("a-new",1,state()),("z-conflict",9,state())])
        self.store.write(0,state(),"z-conflict")
        with self.assertRaises(ValueError):
            migrate(self.source,self.store)
        self.assertEqual(self.store.read("a-new"),{"revision":0,"state":None})
        self.assertEqual(self.store.read("z-conflict")["revision"],1)

    def test_invalid_source_rolls_back(self):
        self.source_db([("a-new",1,state()),("z-invalid",1,{})])
        with self.assertRaises(ValueError):
            migrate(self.source,self.store)
        self.assertIsNone(self.store.read("a-new")["state"])

    def test_missing_source_no_file_created(self):
        with self.assertRaises(FileNotFoundError):
            migrate(self.source,self.store)
        self.assertFalse(self.source.exists())


if __name__=="__main__":
    unittest.main()

