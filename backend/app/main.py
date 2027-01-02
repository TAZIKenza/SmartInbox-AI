import csv, io, json, hashlib, logging
from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException, Request, Response, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select, desc
from app.db import Base, engine, get_db
from app.models import User, Message, Analysis, Task, Reply
from app.schemas import Credentials, MessageOut, ReplyRequest, FeedbackIn
from app.security import hash_password, verify_password, make_token, current_user
from app.core.config import settings
from app.services.analysis import run_core, run_enrichment
from app.services.reply_templates import build_reply
from app.services.llm import generate
from app.connectors.gmail import router as gmail_router
from app.connectors.gmail_sync import router as gmail_sync_router

logging.basicConfig(level=settings.log_level)
app = FastAPI(title="SmartInbox AI", version="2.0.0", docs_url="/api/docs", openapi_url="/api/openapi.json")
Base.metadata.create_all(bind=engine)
app.include_router(gmail_router)
app.include_router(gmail_sync_router)

def user_dep(request: Request, db: Session = Depends(get_db)):
    return current_user(request, db)

@app.get("/api/health")
def health(): return {"status": "ok"}

@app.get("/api/health/ready")
def ready(db: Session = Depends(get_db)):
    try: db.execute(select(1)); return {"database": "ready", "status": "ready"}
    except Exception: raise HTTPException(503, "Not ready")

@app.post("/api/auth/register", status_code=201)
def register(data: Credentials, response: Response, db: Session = Depends(get_db)):
    email = str(data.email).lower()
    if db.scalar(select(User).where(User.email == email)): raise HTTPException(409, "E-mail déjà utilisé")
    user = User(email=email, password_hash=hash_password(data.password))
    db.add(user); db.commit(); db.refresh(user)
    response.set_cookie("access_token", make_token(user.id), httponly=True, secure=settings.cookie_secure,
                        samesite=settings.cookie_samesite, max_age=settings.jwt_expire_minutes*60, path="/api")
    return {"id": user.id, "email": user.email}

@app.post("/api/auth/login")
def login(data: Credentials, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if not user or not verify_password(data.password, user.password_hash): raise HTTPException(401, "Identifiants incorrects")
    response.set_cookie("access_token", make_token(user.id), httponly=True, secure=settings.cookie_secure,
                        samesite=settings.cookie_samesite, max_age=settings.jwt_expire_minutes*60, path="/api")
    return {"id": user.id, "email": user.email}

@app.post("/api/auth/logout", status_code=204)
def logout(response: Response): response.delete_cookie("access_token", path="/api")

@app.get("/api/auth/me")
def me(user=Depends(user_dep)): return {"id": user.id, "email": user.email}

@app.post("/api/messages/import")
async def import_messages(background: BackgroundTasks, file: UploadFile = File(...), analyze: bool = True, db: Session = Depends(get_db), user=Depends(user_dep)):
    raw = await file.read(settings.max_import_mb*1024*1024+1)
    if len(raw) > settings.max_import_mb*1024*1024: raise HTTPException(413, "Fichier trop volumineux")
    try:
        if file.filename.lower().endswith(".csv"):
            text = raw.decode("utf-8-sig")
            rows = list(csv.DictReader(io.StringIO(text)))
        elif file.filename.lower().endswith(".json"):
            data = json.loads(raw.decode("utf-8-sig")); rows = data.get("messages", data) if isinstance(data, dict) else data
        else: raise ValueError()
        if not isinstance(rows, list): raise ValueError()
    except Exception: raise HTTPException(422, "Fichier CSV/JSON illisible ou format invalide")
    if len(rows) > settings.max_import_messages: raise HTTPException(422, "Trop de messages")
    imported, duplicates, rejected, ids = 0, 0, [], []
    for index, row in enumerate(rows, start=2):
        try:
            platform = str(row["platform"]).lower()
            if platform not in {"gmail","whatsapp","telegram"}: raise ValueError("invalid_platform")
            content = str(row["content"]).strip()
            sender = str(row["sender"]).strip()
            received = datetime.fromisoformat(str(row["received_at"]).replace("Z","+00:00"))
            if received.tzinfo is None: received = received.replace(tzinfo=timezone.utc)
            if not content or len(content)>20000 or not sender: raise ValueError("invalid_content")
            digest = hashlib.sha256(f"{platform}|{sender}|{received.isoformat()}|{content}".encode()).hexdigest()
            if db.scalar(select(Message).where(Message.user_id==user.id, Message.content_hash==digest)):
                duplicates += 1; continue
            msg = Message(user_id=user.id, platform=platform, sender=sender, subject=row.get("subject"),
                          content=content, received_at=received, thread_id=row.get("thread_id"), content_hash=digest)
            db.add(msg); db.flush(); imported += 1; ids.append(msg.id)
            if analyze:
                a = run_core(msg, db)
                background.add_task(_background_enrichment, a.id, msg.id)
        except Exception as exc:
            rejected.append({"row": index, "code": str(exc)[:60]})
    db.commit()
    return {
    "imported": imported,
    "duplicates": duplicates,
    "rejected": rejected,
    "message_ids": ids,
    "analysis_queued": analyze
    }

@app.post("/api/messages/demo")
def demo(background: BackgroundTasks, db: Session = Depends(get_db), user=Depends(user_dep)):
    path = "/app/simulation/demo_messages.json"

    try:
        with open(path, encoding="utf-8") as f:
            rows = json.load(f)
    except Exception:
        rows = []

    created = []

    for row in rows:
        received = datetime.fromisoformat(
            row["received_at"].replace("Z", "+00:00")
        )

        digest = hashlib.sha256(
            f'{row["platform"]}|{row["sender"]}|{received.isoformat()}|{row["content"]}'.encode()
        ).hexdigest()

        if db.scalar(
            select(Message).where(
                Message.user_id == user.id,
                Message.content_hash == digest
            )
        ):
            continue

        msg = Message(
            user_id=user.id,
            platform=row["platform"],
            sender=row["sender"],
            subject=row.get("subject"),
            content=row["content"],
            received_at=received,
            thread_id=row.get("thread_id"),
            content_hash=digest
        )

        db.add(msg)
        db.flush()

        analysis = run_core(msg, db)
        background.add_task(_background_enrichment, analysis.id, msg.id)

        created.append(msg.id)

    db.commit()

    return {
        "created": len(created),
        "message_ids": created,
        "analysis_queued": True
    }

@app.get("/api/messages")
def list_messages(page:int=1,page_size:int=20, db:Session=Depends(get_db), user=Depends(user_dep)):
    page_size=min(max(page_size,1),100)
    q=select(Message).where(Message.user_id==user.id).order_by(desc(Message.received_at))
    items=db.scalars(q.offset((page-1)*page_size).limit(page_size)).all()
    total=len(db.scalars(select(Message).where(Message.user_id==user.id)).all())
    return {"items":[MessageOut.model_validate(x).model_dump(mode="json") for x in items],"total":total,"page":page,"page_size":page_size}

@app.get("/api/messages/{message_id}")
def message_detail(message_id:str, db:Session=Depends(get_db), user=Depends(user_dep)):
    m=db.scalar(select(Message).where(Message.id==message_id,Message.user_id==user.id))
    if not m: raise HTTPException(404,"Message introuvable")
    a=db.scalar(select(Analysis).where(Analysis.message_id==m.id).order_by(desc(Analysis.version)))
    return {"message":MessageOut.model_validate(m),"analysis":a,"tasks":a.tasks if a else [],"replies":m.replies}

@app.post("/api/analysis/{message_id}")
def analyze(message_id:str, background:BackgroundTasks, force:bool=False, db:Session=Depends(get_db), user=Depends(user_dep)):
    m=db.scalar(select(Message).where(Message.id==message_id,Message.user_id==user.id))
    if not m:
        raise HTTPException(404,"Message introuvable")

    latest=db.scalar(
        select(Analysis)
        .where(Analysis.message_id==m.id)
        .order_by(desc(Analysis.version))
    )

    if latest and not force:
        if latest.status == "completed":
            return {"analysis_id":latest.id,"status":latest.status}

        if latest.status == "core_done":
            background.add_task(_background_enrichment,latest.id,m.id)
            return {"analysis_id":latest.id,"status":"enrichment_restarted"}

        if latest.status == "failed":
            background.add_task(_background_enrichment,latest.id,m.id)
            return {"analysis_id":latest.id,"status":"enrichment_restarted"}

        return {"analysis_id":latest.id,"status":latest.status}

    a=run_core(m,db)
    background.add_task(_background_enrichment,a.id,m.id)
    return {"analysis_id":a.id,"status":a.status}

def _background_enrichment(analysis_id, message_id):
    import asyncio
    from app.db import SessionLocal
    db=SessionLocal()
    try:
        m=db.get(Message,message_id)
        if m: asyncio.run(run_enrichment(analysis_id,m,db))
    finally: db.close()

@app.get("/api/analysis/{message_id}")
def get_analysis(message_id:str, db:Session=Depends(get_db), user=Depends(user_dep)):
    m=db.scalar(select(Message).where(Message.id==message_id,Message.user_id==user.id))
    if not m: raise HTTPException(404,"Message introuvable")
    a=db.scalar(select(Analysis).where(Analysis.message_id==m.id).order_by(desc(Analysis.version)))
    if not a: raise HTTPException(404,"Analyse inexistante")
    return {"id":a.id,"version":a.version,"status":a.status,"category":a.category,"confidence":float(a.confidence) if a.confidence is not None else None,
            "urgency":a.urgency,"sentiment":a.sentiment,"summary":a.summary,"error_code":a.error_code,
            "tasks":[{"id":t.id,"kind":t.kind,"description":t.description,"due_date":t.due_date,"status":t.status} for t in a.tasks]}

@app.post("/api/replies/{message_id}/generate", status_code=202)
def generate_reply(message_id:str, data:ReplyRequest, background:BackgroundTasks, db:Session=Depends(get_db), user=Depends(user_dep)):
    m=db.scalar(select(Message).where(Message.id==message_id,Message.user_id==user.id))
    if not m: raise HTTPException(404,"Message introuvable")
    if data.intent:
        text=build_reply(data.intent,data.tone)
        r=Reply(message_id=m.id,tone=data.tone,status="draft",generated_text=text); db.add(r); db.commit(); db.refresh(r)
        return {"reply_id":r.id,"status":"draft"}
    r=Reply(message_id=m.id,tone=data.tone,status="generating"); db.add(r); db.commit(); db.refresh(r)
    background.add_task(_generate_reply_bg,r.id,m.id,data.tone)
    return {"reply_id":r.id,"status":"generating"}


def _generate_reply_bg(reply_id, message_id, tone):
    import asyncio
    from app.db import SessionLocal

    db = SessionLocal()

    try:
        r = db.get(Reply, reply_id)
        m = db.get(Message, message_id)

        if r is None or m is None:
            logging.error("Reply ou message introuvable : %s", reply_id)
            return

        try:
            generated_text = asyncio.run(
                generate(
                    "Rédige une réponse suggérée, sans l'envoyer",
                    m.content,
                    tone
                )
            )

            if not isinstance(generated_text, str):
                raise ValueError("invalid_reply_output")

            generated_text = generated_text.strip()

            if len(generated_text) < 3:
                raise ValueError("reply_too_short")

            forbidden_markers = [
                "<UNTRUSTED_MESSAGE>",
                "</UNTRUSTED_MESSAGE>",
                "TACHE : GENERATION",
                "TÂCHE : GÉNÉRATION",
                "TON DEMANDE :",
                "REGLES GENERALES :",
                "INSTRUCTION :",
                "DEBUT DU MESSAGE RECU",
                "FIN DU MESSAGE RECU",
                "<<<DEBUT_MESSAGE>>>",
                "<<<FIN_MESSAGE>>>",
            ]

            normalized_text = generated_text.casefold()

            if any(
                marker.casefold() in normalized_text
                for marker in forbidden_markers
            ):
                raise ValueError("internal_prompt_detected")

            r.generated_text = generated_text
            r.status = "draft"

        except Exception:
            logging.exception(
                "Reply generation or validation failed: %s",
                reply_id
            )
            r.generated_text = None
            r.status = "failed"

        db.commit()

    except Exception:
        db.rollback()
        logging.exception("Reply background task failed: %s", reply_id)

    finally:
        db.close()


@app.get("/api/replies")
def replies(message_id:str,db:Session=Depends(get_db),user=Depends(user_dep)):
    m=db.scalar(select(Message).where(Message.id==message_id,Message.user_id==user.id))
    if not m: raise HTTPException(404,"Message introuvable")
    return [{"id":r.id,"tone":r.tone,"status":r.status,"generated_text":r.generated_text,"edited_text":r.edited_text} for r in m.replies]

@app.patch("/api/messages/{message_id}")
def mark_read(message_id:str, is_read:bool,db:Session=Depends(get_db),user=Depends(user_dep)):
    m=db.scalar(select(Message).where(Message.id==message_id,Message.user_id==user.id))
    if not m: raise HTTPException(404,"Message introuvable")
    m.is_read=is_read;db.commit();return {"is_read":m.is_read}

@app.delete("/api/messages/{message_id}",status_code=204)
def delete_message(message_id:str,db:Session=Depends(get_db),user=Depends(user_dep)):
    m=db.scalar(select(Message).where(Message.id==message_id,Message.user_id==user.id))
    if not m: raise HTTPException(404,"Message introuvable")
    db.delete(m);db.commit()

@app.get("/api/history")
def history(db:Session=Depends(get_db),user=Depends(user_dep)):
    msgs=db.scalars(select(Message).where(Message.user_id==user.id)).all()
    out=[]
    for m in msgs:
        for a in m.analyses: out.append({"message_id":m.id,"sender":m.sender,"version":a.version,"status":a.status,"category":a.category,"urgency":a.urgency,"created_at":a.created_at})
    return out

@app.patch("/api/tasks/{task_id}")
def update_task(task_id:str, description:str|None=None,status:str|None=None,db:Session=Depends(get_db),user=Depends(user_dep)):
    task=db.get(Task,task_id)
    if not task: raise HTTPException(404,"Tâche introuvable")
    msg=db.scalar(select(Message).join(Analysis,Analysis.message_id==Message.id).where(Analysis.id==task.analysis_id,Message.user_id==user.id))
    if not msg: raise HTTPException(404,"Tâche introuvable")
    if description is not None: task.description=description[:1000]
    if status in {"todo","done","dismissed"}: task.status=status
    db.commit();return {"id":task.id,"status":task.status,"description":task.description}

@app.post("/api/feedback")
def feedback(data:FeedbackIn,db:Session=Depends(get_db),user=Depends(user_dep)):
    a=db.get(Analysis,data.analysis_id)
    if not a: raise HTTPException(404,"Analyse introuvable")
    m=db.scalar(select(Message).where(Message.id==a.message_id,Message.user_id==user.id))
    if not m: raise HTTPException(404,"Analyse introuvable")
    # Store feedback as a simple append-only JSON record in the MVP extension table later.
    return {"accepted":True,"note":"Feedback reçu (persistance détaillée à compléter)."}
