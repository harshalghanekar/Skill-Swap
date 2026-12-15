import re
from datetime import datetime, timezone
from functools import wraps
from bson import ObjectId
from bson.errors import InvalidId
from pymongo.errors import DuplicateKeyError, PyMongoError
from django.conf import settings
from django.contrib import messages
from django.core.files.images import get_image_dimensions
from django.http import Http404, HttpResponseForbidden, HttpResponseNotAllowed
from django.shortcuts import render, redirect
from django.utils import timezone as dj_timezone
from database.mongodb import db, ensure_connection, ensure_indexes
from .forms import RegistrationForm, LoginForm, MemberRequestForm, ProfileForm, SkillForm, AddSkillForm, ExchangeForm, SessionForm, ReviewForm, MessageForm, PasswordChangeForm, password_hash, password_valid

def oid(value):
    try: return ObjectId(value)
    except (InvalidId, TypeError): raise Http404("Record not found")
def current(request):
    key=request.session.get("user_id")
    if not key: return None
    try: return db().users.find_one({"_id":ObjectId(key),"active":True})
    except InvalidId: return None
def login_required(fn):
    @wraps(fn)
    def inner(request,*args,**kwargs):
        if not current(request): messages.info(request,"Please sign in to continue."); return redirect("login")
        return fn(request,*args,**kwargs)
    return inner
def admin_required(fn):
    @wraps(fn)
    def inner(request,*args,**kwargs):
        user=current(request)
        if not user: return redirect("admin_login")
        if not user.get("is_admin"): return HttpResponseForbidden("Administrator access required.")
        return fn(request,*args,**kwargs)
    return inner
def oidstr(doc):
    if doc: doc["id"]=str(doc["_id"])
    return doc
def safe_profile(user):
    if not user: return None
    return {k:user.get(k,"") for k in ("full_name","username","email","city","bio","photo","created_at","is_admin","is_demo")}|{"id":str(user["_id"])}
def _is_visible_provider(user):
    return bool(user and user.get("active", True) is not False and user.get("deleted") is not True and user.get("is_deleted") is not True and not user.get("deleted_at"))
def _find_visible_provider(user_ref):
    if user_ref is None: return None
    candidates=[user_ref]
    if not isinstance(user_ref,ObjectId):
        try: candidates.append(ObjectId(str(user_ref)))
        except (InvalidId,TypeError): pass
    for candidate in candidates:
        user=db().users.find_one({"_id":candidate})
        if _is_visible_provider(user): return user
    return None
def _skill_key(skill):
    return (skill.get("name_key") or skill.get("name") or "").strip().casefold()
def notify_user(user_id, text, url_name="dashboard", url_kwargs=None):
    db().notifications.insert_one({"user_id":user_id,"text":text,"url_name":url_name,"url_kwargs":url_kwargs or {},"read":False,"created_at":datetime.now(timezone.utc)})
def home(request): return render(request,"home.html",{"user":safe_profile(current(request))})
def about(request): return render(request,"about.html",{"user":safe_profile(current(request))})
def error_403(request, exception=None): return render(request,"error.html",{"user":safe_profile(current(request)),"code":"403","heading":"Access denied","detail":"You do not have permission to view this page."},status=403)
def error_404(request, exception=None): return render(request,"error.html",{"user":safe_profile(current(request)),"code":"404","heading":"Page not found","detail":"The page or record you requested could not be found."},status=404)
def error_500(request): return render(request,"error.html",{"user":None,"code":"500","heading":"Something went wrong","detail":"The server hit an unexpected error. Please try again shortly."},status=500)
def register(request):
    if request.method=="POST":
        form=RegistrationForm(request.POST)
        if form.is_valid():
            d=form.cleaned_data
            try:
                ensure_indexes(); doc={"full_name":d["full_name"].strip(),"username":d["username"].strip(),"username_key":d["username_key"],"email":d["email"].strip(),"email_key":d["email_key"],"password_hash":password_hash(d["password"]),"city":d["city"].strip(),"bio":d["bio"].strip(),"photo":"","active":True,"is_admin":False,"created_at":datetime.now(timezone.utc)}
                db().users.insert_one(doc); request.session["user_id"]=str(doc["_id"]); messages.success(request,"Welcome to SkillSwap."); return redirect("dashboard")
            except DuplicateKeyError:
                form.add_error(None,"That username or email is already registered.")
            except PyMongoError: messages.error(request,"MongoDB is unavailable. Check MONGODB_URI and try again.")
    else: form=RegistrationForm()
    return render(request,"form.html",{"form":form,"title":"Create your account","user":safe_profile(current(request))})
def request_membership(request):
    if request.method=="POST":
        form=MemberRequestForm(request.POST)
        if form.is_valid():
            data=form.cleaned_data; database=db()
            try:
                ensure_connection(); ensure_indexes()
                existing=database.users.find_one({"$or":[{"username_key":data["username_key"]},{"email_key":data["email_key"]}]},{"_id":1})
                if existing:
                    form.add_error(None,"That username or email is already registered.")
                else:
                    database.membership_requests.insert_one({"full_name":data["full_name"].strip(),"username":data["username"].strip(),"username_key":data["username_key"],"email":data["email"].strip(),"email_key":data["email_key"],"city":data["city"].strip(),"reason":data["reason"].strip(),"password_hash":password_hash(data["password"]),"status":"Pending","created_at":datetime.now(timezone.utc)})
                    messages.success(request,"Your membership request was sent to the SkillSwap admin.")
                    return redirect("membership_request_received")
            except DuplicateKeyError: form.add_error(None,"A request with that username or email is already waiting for review.")
            except PyMongoError: form.add_error(None,"MongoDB is unavailable. Your request was not submitted.")
    else: form=MemberRequestForm()
    return render(request,"membership_request.html",{"form":form,"user":safe_profile(current(request))})
def membership_request_received(request):
    return render(request,"membership_request_received.html",{"user":safe_profile(current(request))})
def login_view(request):
    signed_in=current(request)
    if signed_in:
        return redirect("admin_dashboard" if signed_in.get("is_admin") else "dashboard")
    if request.method=="POST":
        form=LoginForm(request.POST)
        if form.is_valid():
            try:
                ensure_connection(); identifier=form.cleaned_data["identifier"].strip().casefold(); user=db().users.find_one({"$or":[{"username_key":identifier},{"email_key":identifier}],"active":True,"is_admin":{"$ne":True}})
                if user and password_valid(form.cleaned_data["password"],user["password_hash"]):
                    request.session.flush(); request.session["user_id"]=str(user["_id"]); return redirect("dashboard")
                form.add_error(None,"Member username/email or password was incorrect.")
            except PyMongoError: form.add_error(None,"MongoDB is unavailable. Check your connection and try again.")
    else: form=LoginForm()
    return render(request,"form.html",{"form":form,"title":"Sign in","user":safe_profile(current(request))})
def admin_login_view(request):
    signed_in=current(request)
    if signed_in and signed_in.get("is_admin"):
        return redirect("admin_dashboard")
    if request.method=="POST":
        form=LoginForm(request.POST)
        if form.is_valid():
            try:
                ensure_connection()
                identifier=form.cleaned_data["identifier"].strip().casefold()
                admin=db().users.find_one({"$or":[{"username_key":identifier},{"email_key":identifier}],"active":True,"is_admin":True})
                if admin and password_valid(form.cleaned_data["password"],admin["password_hash"]):
                    request.session.flush(); request.session["user_id"]=str(admin["_id"])
                    return redirect("admin_dashboard")
                form.add_error(None,"Administrator username/email or password was incorrect.")
            except PyMongoError:
                form.add_error(None,"MongoDB is unavailable. Check your connection and try again.")
    else: form=LoginForm()
    return render(request,"admin_login.html",{"form":form,"user":None})
def logout_view(request):
    if request.method!="POST": return HttpResponseForbidden("POST required")
    request.session.flush(); messages.info(request,"You have been signed out."); return redirect("home")
@login_required
def dashboard(request):
    u=current(request); d=db(); uid=u["_id"]
    return render(request,"dashboard.html",{"user":safe_profile(u),"teach":d.skills.count_documents({"owner":uid,"kind":"teach"}),"learn":d.skills.count_documents({"owner":uid,"kind":"learn"}),"incoming":d.exchange_requests.count_documents({"receiver":uid}),"outgoing":d.exchange_requests.count_documents({"sender":uid}),"pending":d.exchange_requests.count_documents({"$or":[{"receiver":uid},{"sender":uid}],"status":"Pending"}),"accepted":d.exchange_requests.count_documents({"$or":[{"receiver":uid},{"sender":uid}],"status":"Accepted"}),"completed":d.exchange_requests.count_documents({"$or":[{"receiver":uid},{"sender":uid}],"status":"Completed"}),"upcoming":d.learning_sessions.count_documents({"participants":uid,"status":"Scheduled","starts_at":{"$gte":datetime.now(timezone.utc)}})})
@login_required
def profile(request):
    if request.method!="GET": return HttpResponseNotAllowed(["GET"])
    return redirect("public_profile",user_id=str(current(request)["_id"]))
def public_profile(request,user_id):
    if request.method!="GET": return HttpResponseNotAllowed(["GET"])
    target=_find_visible_provider(oid(user_id))
    if not target: raise Http404
    viewer=current(request); own=bool(viewer and viewer["_id"]==target["_id"])
    skills=list(db().skills.find({"owner":target["_id"]}).sort("kind",1)); reviews=list(db().reviews.find({"target":target["_id"]}).sort("created_at",-1).limit(30))
    for x in skills: oidstr(x)
    for x in reviews: oidstr(x); x["reviewer_user"]=db().users.find_one({"_id":x["reviewer"]},{"username":1})
    avg=round(sum(x["rating"] for x in reviews)/len(reviews),1) if reviews else None
    return render(request,"profile.html",{"user":safe_profile(viewer),"target":safe_profile(target),"skills":skills,"teach_skills":[x for x in skills if x.get("kind")=="teach"],"learn_skills":[x for x in skills if x.get("kind")=="learn"],"reviews":reviews,"average":avg,"own":own})
@login_required
def edit_profile(request):
    u=current(request)
    if request.method=="POST":
        form=ProfileForm(request.POST,request.FILES)
        if form.is_valid():
            d=form.cleaned_data; update={k:d[k].strip() for k in ("full_name","city","bio")}; update["email"]=d["email"].strip(); update["email_key"]=d["email"].strip().lower()
            f=d.get("photo")
            if f:
                if f.size>settings.MAX_UPLOAD_SIZE: form.add_error("photo","Image must be 2 MB or smaller.")
                else:
                    try:
                        width,height=get_image_dimensions(f)
                        if not width or width>5000 or height>5000: form.add_error("photo","Upload a valid image up to 5000×5000 pixels.")
                        else:
                            import os, uuid
                            from django.core.files.storage import default_storage
                            ext=os.path.splitext(f.name)[1].lower()
                            if ext not in (".jpg",".jpeg",".png",".webp"): form.add_error("photo","Use JPG, PNG or WebP.")
                            else: update["photo"]="/media/"+default_storage.save("profiles/"+uuid.uuid4().hex+ext,f)
                    except Exception: form.add_error("photo","Upload a valid image file.")
            if not form.errors:
                try: db().users.update_one({"_id":u["_id"]},{"$set":update}); messages.success(request,"Profile updated."); return redirect("profile")
                except DuplicateKeyError: form.add_error("email","Email is already in use.")
    else: form=ProfileForm(initial={k:u.get(k,"") for k in ("full_name","email","city","bio")})
    return render(request,"profile_edit.html",{"form":form,"user":safe_profile(u)})
@login_required
def account_settings(request):
    u=current(request)
    if request.method=="POST":
        form=PasswordChangeForm(request.POST)
        if form.is_valid():
            if not password_valid(form.cleaned_data["current_password"],u["password_hash"]):
                form.add_error("current_password","Current password is incorrect.")
            else:
                db().users.update_one({"_id":u["_id"]},{"$set":{"password_hash":password_hash(form.cleaned_data["new_password"])}})
                request.session.cycle_key(); messages.success(request,"Your password was updated."); return redirect("settings")
    else: form=PasswordChangeForm()
    return render(request,"settings.html",{"user":safe_profile(u),"form":form})
@login_required
def skills(request):
    if request.method!="GET": return HttpResponseNotAllowed(["GET"])
    u=current(request)
    rows=list(db().skills.find({"owner":u["_id"]}).sort("kind",1)); [oidstr(x) for x in rows]
    return render(request,"skills.html",{"user":safe_profile(u),"skills":rows})
@login_required
def add_skill(request):
    u=current(request)
    if request.method=="POST":
        form=AddSkillForm(request.POST)
        if form.is_valid():
            data=form.cleaned_data; name=" ".join(data["name"].split()); key=name.casefold()
            duplicate=next((skill for skill in db().skills.find({"owner":u["_id"],"kind":data["kind"]},{"name":1,"name_key":1}) if _skill_key(skill)==key),None)
            if duplicate:
                form.add_error("name","You already added this skill with the same type.")
            else:
                doc={"owner":u["_id"],"kind":data["kind"],"name":name,"name_key":key,"category":data["category"].strip(),"level":data["level"],"description":data["description"].strip(),"created_at":datetime.now(timezone.utc)}
                try:
                    db().skills.insert_one(doc)
                    messages.success(request,"Skill added to your profile.")
                    return redirect("profile")
                except DuplicateKeyError:
                    form.add_error("name","You already added this skill with the same type.")
    else: form=AddSkillForm()
    return render(request,"add_skill.html",{"user":safe_profile(u),"form":form})
@login_required
def delete_skill(request,skill_id):
    if request.method!="POST": return HttpResponseForbidden("POST required")
    db().skills.delete_one({"_id":oid(skill_id),"owner":current(request)["_id"]}); messages.success(request,"Skill removed."); return redirect("skills")
@login_required
def edit_skill(request,skill_id):
    u=current(request); record=db().skills.find_one({"_id":oid(skill_id),"owner":u["_id"]})
    if not record: raise Http404
    if request.method=="POST":
        form=SkillForm(request.POST)
        if form.is_valid():
            d=form.cleaned_data; name=d["name"].strip()
            try:
                db().skills.update_one({"_id":record["_id"],"owner":u["_id"]},{"$set":{"kind":d["kind"],"name":name,"name_key":name.casefold(),"category":d["category"].strip(),"level":d["level"],"description":d["description"].strip(),"updated_at":datetime.now(timezone.utc)}})
                messages.success(request,"Skill updated."); return redirect("skills")
            except DuplicateKeyError: form.add_error("name","You already have that skill in this list.")
    else: form=SkillForm(initial={k:record.get(k,"") for k in ("kind","name","category","level","description")})
    return render(request,"form.html",{"form":form,"title":"Edit skill","user":safe_profile(u)})
@login_required
def skill_detail(request,skill_id):
    record=db().skills.find_one({"_id":oid(skill_id),"kind":"teach"})
    if not record: raise Http404("Skill not found")
    owner=_find_visible_provider(record.get("owner",record.get("user_id")))
    if not owner: raise Http404("Skill provider not found")
    owner_profile=safe_profile(owner)
    return render(request,"skill_detail.html",{"user":safe_profile(current(request)),"skill":record,"provider":owner_profile,"is_demo":owner.get("is_demo",False)})
@login_required
def discover(request):
    u=current(request); d=db(); query=" ".join(request.GET.get("q","").split()); category=request.GET.get("category","").strip()
    filt={"kind":"teach"}
    if query:
        contains={"$regex":re.escape(query),"$options":"i"}
        filt["$or"]=[{"name":contains},{"category":contains},{"description":contains}]
    if category:
        filt["category"]={"$regex":"^"+re.escape(category)+"$","$options":"i"}

    found=list(d.skills.find(filt).sort("name",1)); owner_refs=set()
    for skill in found:
        owner_ref=skill.get("owner",skill.get("user_id"))
        if owner_ref is None: continue
        owner_refs.add(owner_ref)
        if not isinstance(owner_ref,ObjectId):
            try: owner_refs.add(ObjectId(str(owner_ref)))
            except (InvalidId,TypeError): pass
    owners={str(owner["_id"]):owner for owner in d.users.find({"_id":{"$in":list(owner_refs)}})} if owner_refs else {}
    my_learn_keys={_skill_key(skill) for skill in d.skills.find({"owner":u["_id"],"kind":"learn"},{"name":1,"name_key":1})}
    my_teach_keys={_skill_key(skill) for skill in d.skills.find({"owner":u["_id"],"kind":"teach"},{"name":1,"name_key":1})}
    eligible_owner_ids=[owner["_id"] for owner in owners.values() if _is_visible_provider(owner)]
    provider_wants={}
    if eligible_owner_ids:
        for wanted in d.skills.find({"owner":{"$in":eligible_owner_ids},"kind":"learn"},{"owner":1,"name":1,"name_key":1}):
            provider_wants.setdefault(str(wanted["owner"]),set()).add(_skill_key(wanted))
    grouped={}
    for skill in found:
        owner_ref=skill.get("owner",skill.get("user_id")); owner=owners.get(str(owner_ref))
        if not owner: 
            try: owner=owners.get(str(ObjectId(str(owner_ref))))
            except (InvalidId,TypeError): owner=None
        if not _is_visible_provider(owner): continue
        owner_key=str(owner["_id"]); skill_key=_skill_key(skill)
        item=grouped.setdefault(owner_key,{"owner":safe_profile(owner),"skills":[],"reciprocal":False,"is_self":owner["_id"]==u["_id"]})
        skill["id"]=str(skill["_id"]); item["skills"].append(skill)
        if skill_key in my_learn_keys: item["reciprocal"]=True

    for owner_key,item in grouped.items():
        item["reciprocal"] |= bool(provider_wants.get(owner_key,set()) & my_teach_keys)

    categories=sorted({value.strip() for value in d.skills.distinct("category",{"kind":"teach"}) if isinstance(value,str) and value.strip()},key=str.casefold)
    query_key=" ".join(query.casefold().split())
    def result_rank(item):
        exact_name=bool(query_key and any(" ".join((skill.get("name") or "").casefold().split())==query_key for skill in item["skills"]))
        return (not exact_name,not item["reciprocal"],(item["owner"].get("full_name") or item["owner"].get("username") or "").casefold())
    results=sorted(grouped.values(),key=result_rank)
    total_matches=len(results)
    try: match_number=max(1,int(request.GET.get("match","1")))
    except (TypeError,ValueError): match_number=1
    if total_matches: match_number=min(match_number,total_matches)
    visible_results=results[match_number-1:match_number] if total_matches else []
    return render(request,"discover.html",{"user":safe_profile(u),"results":visible_results,"q":query,"category":category,"categories":categories,"has_filters":bool(query or category),"total_matches":total_matches,"match_number":match_number,"previous_match":match_number-1,"next_match":match_number+1})
@login_required
def send_request(request,user_id):
    u=current(request); receiver=_find_visible_provider(oid(user_id))
    if not receiver or receiver["_id"]==u["_id"]: raise Http404
    d=db()
    receiver_skills=list(d.skills.find({"owner":receiver["_id"],"kind":"teach"}).sort("name_key",1))
    my_skills=list(d.skills.find({"owner":u["_id"],"kind":"teach"}).sort("name_key",1))
    requested_choices=[(skill.get("name", ""),skill.get("name", "")) for skill in receiver_skills if skill.get("name")]
    offered_choices=[(skill.get("name", ""),skill.get("name", "")) for skill in my_skills if skill.get("name")]
    if request.method=="POST":
        form=ExchangeForm(request.POST)
        form.fields["requested_skill"].choices=[("","Choose a skill to learn")]+requested_choices
        form.fields["offered_skill"].choices=[("","Choose a skill to teach")]+offered_choices
        if form.is_valid():
            data=form.cleaned_data; requested=data["requested_skill"].strip(); offered=data["offered_skill"].strip()
            owns=next((skill for skill in receiver_skills if skill.get("name","").casefold()==requested.casefold()),None)
            offers=next((skill for skill in my_skills if skill.get("name","").casefold()==offered.casefold()),None)
            if not owns: form.add_error("requested_skill","That user does not list this teaching skill.")
            if not offers: form.add_error("offered_skill","Add this to your skills you can teach first.")
            if not form.errors:
                duplicate=db().exchange_requests.find_one({"sender":u["_id"],"receiver":receiver["_id"],"requested_key":requested.casefold(),"offered_key":offered.casefold(),"status":{"$in":["Pending","Accepted"]}})
                if duplicate: form.add_error(None,"An active request for this exchange already exists.")
                else:
                    doc={"sender":u["_id"],"receiver":receiver["_id"],"requested_skill":requested,"requested_key":requested.casefold(),"offered_skill":offered,"offered_key":offered.casefold(),"message":data["message"].strip(),"status":"Pending","created_at":datetime.now(timezone.utc),"updated_at":datetime.now(timezone.utc)}
                    db().exchange_requests.insert_one(doc); notify_user(receiver["_id"],f"New exchange request from {u['username']}.","requests"); messages.success(request,"Exchange request sent."); return redirect("requests")
    else:
        form=ExchangeForm(initial={"requested_skill":request.GET.get("skill","")})
        form.fields["requested_skill"].choices=[("","Choose a skill to learn")]+requested_choices
        form.fields["offered_skill"].choices=[("","Choose a skill to teach")]+offered_choices
    return render(request,"send_request.html",{"form":form,"user":safe_profile(u),"target":safe_profile(receiver),"target_skills":receiver_skills,"my_skills":my_skills})
@login_required
def requests_page(request):
    u=current(request); d=db(); docs=list(d.exchange_requests.find({"$or":[{"sender":u["_id"]},{"receiver":u["_id"]}]}).sort("created_at",-1).limit(100))
    for x in docs: oidstr(x); x["sender_user"]=d.users.find_one({"_id":x["sender"]},{"username":1}); x["receiver_user"]=d.users.find_one({"_id":x["receiver"]},{"username":1}); x["incoming"]=x["receiver"]==u["_id"]
    return render(request,"requests.html",{"user":safe_profile(u),"requests":docs})
@login_required
def request_action(request,request_id,action):
    if request.method!="POST": return HttpResponseForbidden("POST required")
    u=current(request); doc=db().exchange_requests.find_one({"_id":oid(request_id)})
    if not doc: raise Http404
    allowed={"accept":(doc["receiver"],"Pending","Accepted"),"reject":(doc["receiver"],"Pending","Rejected"),"cancel":(doc["sender"],"Pending","Cancelled"),"complete":(doc["sender"],"Accepted","Completed")}
    if action not in allowed: raise Http404
    owner,old,new=allowed[action]
    if owner!=u["_id"]: return HttpResponseForbidden("You cannot change this request.")
    db().exchange_requests.update_one({"_id":doc["_id"],"status":old},{"$set":{"status":new,"updated_at":datetime.now(timezone.utc)}})
    other=doc["sender"] if u["_id"]==doc["receiver"] else doc["receiver"]
    notify_user(other,f"Your exchange request was {new.lower()}.","requests")
    messages.success(request,"Request updated."); return redirect("requests")
@login_required
def sessions_page(request):
    u=current(request); d=db(); q={"$or":[{"sender":u["_id"]},{"receiver":u["_id"]}],"status":"Accepted"}; exchanges=list(d.exchange_requests.find(q))
    pending_incoming=d.exchange_requests.count_documents({"receiver":u["_id"],"status":"Pending"})
    for exchange in exchanges: exchange["id"]=str(exchange["_id"])
    accepted={x["_id"]:x for x in exchanges}
    if request.method=="POST":
        form=SessionForm(request.POST); exid=request.POST.get("exchange_id","")
        try: ex=accepted.get(ObjectId(exid))
        except InvalidId: ex=None
        if not ex: form.add_error(None,"Choose an exchange you participate in.")
        if form.is_valid() and ex:
            dt=form.cleaned_data["starts_at"]
            if dj_timezone.is_naive(dt): dt=dj_timezone.make_aware(dt)
            if dt<=dj_timezone.now(): form.add_error("starts_at","Choose a future date and time.")
            else:
                d.learning_sessions.insert_one({"exchange_id":ex["_id"],"participants":[ex["sender"],ex["receiver"]],"starts_at":dt,"meeting_url":form.cleaned_data["meeting_url"],"location":form.cleaned_data["location"].strip(),"description":form.cleaned_data["description"].strip(),"status":"Scheduled","created_at":datetime.now(timezone.utc)}); other=ex["receiver"] if ex["sender"]==u["_id"] else ex["sender"]; notify_user(other,f"{u['username']} scheduled a learning session.","sessions"); messages.success(request,"Session scheduled."); return redirect("sessions")
    else: form=SessionForm()
    rows=list(d.learning_sessions.find({"participants":u["_id"]}).sort("starts_at",1).limit(100))
    now=datetime.now(timezone.utc)
    for x in rows:
        oidstr(x); x["exchange"]=accepted.get(x["exchange_id"]) or d.exchange_requests.find_one({"_id":x["exchange_id"]})
        starts_at=x.get("starts_at")
        if isinstance(starts_at,datetime) and dj_timezone.is_naive(starts_at): starts_at=starts_at.replace(tzinfo=timezone.utc); x["starts_at"]=starts_at
        x["is_upcoming"]=bool(starts_at and starts_at>=now)
    return render(request,"sessions.html",{"user":safe_profile(u),"sessions":rows,"form":form,"exchanges":list(accepted.values()),"pending_incoming":pending_incoming})
@login_required
def session_action(request,session_id,action):
    if request.method!="POST": return HttpResponseForbidden("POST required")
    u=current(request); doc=db().learning_sessions.find_one({"_id":oid(session_id),"participants":u["_id"]})
    if not doc: raise Http404
    status={"complete":("Scheduled","Completed"),"cancel":("Scheduled","Cancelled")}.get(action)
    if not status: raise Http404
    db().learning_sessions.update_one({"_id":doc["_id"],"status":status[0]},{"$set":{"status":status[1]}})
    if status[1]=="Completed":
        remaining=db().learning_sessions.count_documents({"exchange_id":doc["exchange_id"],"status":"Scheduled"})
        if not remaining: db().exchange_requests.update_one({"_id":doc["exchange_id"],"status":"Accepted"},{"$set":{"status":"Completed","updated_at":datetime.now(timezone.utc)}})
    messages.success(request,"Session updated."); return redirect("sessions")
def reviews_page(request):
    u=current(request); d=db(); reviewable=[]; form=ReviewForm()
    if u:
        completed=list(d.exchange_requests.find({"$or":[{"sender":u["_id"]},{"receiver":u["_id"]}],"status":"Completed"}))
        for ex in completed:
            oidstr(ex)
            other_id=ex["receiver"] if ex["sender"]==u["_id"] else ex["sender"]
            if not d.reviews.find_one({"exchange_id":ex["_id"],"reviewer":u["_id"]}):
                other_user=d.users.find_one({"_id":other_id},{"full_name":1,"username":1}) or {}
                other_name=other_user.get("full_name") or other_user.get("username") or "SkillSwap member"
                reviewable.append((ex,other_name,other_id))
    if u and request.method=="POST":
        form=ReviewForm(request.POST)
        try: exid=ObjectId(request.POST.get("exchange_id","")); selected=next(((e,name,other_id) for e,name,other_id in reviewable if e["_id"]==exid),None)
        except InvalidId: selected=None
        if not selected: form.add_error(None,"This completed exchange is not eligible for a review.")
        if form.is_valid() and selected:
            ex,other_name,other_id=selected; d.reviews.insert_one({"exchange_id":ex["_id"],"reviewer":u["_id"],"target":other_id,"rating":form.cleaned_data["rating"],"text":form.cleaned_data["text"].strip(),"created_at":datetime.now(timezone.utc)}); messages.success(request,"Review submitted."); return redirect("reviews")
    received=list(d.reviews.find().sort("created_at",-1).limit(100))
    for r in received:
        oidstr(r); r["author"]=d.users.find_one({"_id":r["reviewer"]},{"username":1,"full_name":1})
        target_id=r.get("target")
        r["target_member"]=d.users.find_one({"_id":target_id},{"username":1,"full_name":1})
    return render(request,"reviews.html",{"user":safe_profile(u),"reviewable":reviewable,"form":form,"reviews":received,"public_mode":not bool(u)})
@login_required
def messages_page(request,exchange_id=None):
    u=current(request); d=db()
    eligible=list(d.exchange_requests.find({"$or":[{"sender":u["_id"]},{"receiver":u["_id"]}],"status":{"$in":["Accepted","Completed"]}}).sort("updated_at",-1))
    for exchange in eligible:
        other_id=exchange["receiver"] if exchange["sender"]==u["_id"] else exchange["sender"]
        exchange["id"]=str(exchange["_id"]); exchange["other_id"]=str(other_id)
        exchange["other"]=d.users.find_one({"_id":other_id},{"username":1,"full_name":1})
        exchange["latest_message"]=d.messages.find_one({"exchange_id":exchange["_id"]},sort=[("created_at",-1)])
    selected=None
    if exchange_id:
        wanted=oid(exchange_id)
        selected=next((x for x in eligible if x["_id"]==wanted),None)
        if not selected: raise Http404("Conversation not available")
    elif eligible: selected=eligible[0]
    form=MessageForm()
    if request.method=="POST":
        form=MessageForm(request.POST)
        if not selected: form.add_error(None,"Choose an accepted exchange before sending a message.")
        if form.is_valid() and selected:
            receiver=selected["receiver"] if selected["sender"]==u["_id"] else selected["sender"]
            now=datetime.now(timezone.utc)
            d.messages.insert_one({"exchange_id":selected["_id"],"sender":u["_id"],"receiver":receiver,"text":form.cleaned_data["text"].strip(),"created_at":now})
            notify_user(receiver,f"New message from {u['username']}.","message_thread",{"exchange_id":str(selected["_id"])})
            return redirect("message_thread",exchange_id=str(selected["_id"]))
    conversation=[]
    if selected:
        conversation=list(d.messages.find({"exchange_id":selected["_id"]}).sort("created_at",1).limit(300))
        for item in conversation:
            item["id"]=str(item["_id"]); item["mine"]=item["sender"]==u["_id"]
            item["author"]=u.get("username") if item["mine"] else selected["other"].get("username")
    return render(request,"messages.html",{"user":safe_profile(u),"exchanges":eligible,"selected":selected,"conversation":conversation,"form":form})
@admin_required
def admin_dashboard(request):
    if request.method!="GET": return HttpResponseNotAllowed(["GET"])
    return render(request,"admin.html",_admin_workspace_context(request))

def _admin_workspace_context(request,user_form=None):
    d=db(); search=request.GET.get("q","").strip(); skill_search=request.GET.get("skill_q","").strip()
    user_query={}
    if search:
        contains={"$regex":re.escape(search),"$options":"i"}
        user_query={"$or":[{"username":contains},{"full_name":contains},{"email":contains},{"city":contains}]}
    skill_query={}
    if skill_search:
        contains={"$regex":re.escape(skill_search),"$options":"i"}
        skill_query={"$or":[{"name":contains},{"category":contains},{"description":contains}]}
    users=list(d.users.find(user_query,{"password_hash":0}).sort("created_at",-1).limit(200))
    skills=list(d.skills.find(skill_query).sort("created_at",-1).limit(100))
    for member in users: oidstr(member)
    for skill in skills:
        oidstr(skill)
        owner=d.users.find_one({"_id":skill.get("owner")},{"username":1,"full_name":1})
        skill["owner_profile"]={"username":owner.get("username","Unknown member"),"full_name":owner.get("full_name","")} if owner else None
    member_requests=list(d.membership_requests.find({"status":"Pending"},{"password_hash":0}).sort("created_at",-1).limit(100))
    for member_request in member_requests: oidstr(member_request)
    recent_completed=list(d.exchange_requests.find({"status":"Completed"}).sort("updated_at",-1).limit(25))
    for exchange in recent_completed:
        oidstr(exchange)
        sender=d.users.find_one({"_id":exchange.get("sender")},{"username":1,"full_name":1})
        receiver=d.users.find_one({"_id":exchange.get("receiver")},{"username":1,"full_name":1})
        exchange["sender_profile"]={"name":(sender.get("full_name") or sender.get("username")) if sender else "Former member"}
        exchange["receiver_profile"]={"name":(receiver.get("full_name") or receiver.get("username")) if receiver else "Former member"}
    return {"user":safe_profile(current(request)),"users":users,"search":search,"user_count":d.users.count_documents({}),"skill_count":d.skills.count_documents({}),"request_count":d.exchange_requests.count_documents({}),"pending":d.exchange_requests.count_documents({"status":"Pending"}),"completed":d.exchange_requests.count_documents({"status":"Completed"}),"skills":skills,"skill_search":skill_search,"requests":recent_completed,"user_form":user_form or RegistrationForm(),"member_requests":member_requests,"pending_member_count":d.membership_requests.count_documents({"status":"Pending"})}

@admin_required
def admin_add_user(request):
    if request.method!="POST": return HttpResponseNotAllowed(["POST"])
    form=RegistrationForm(request.POST)
    if form.is_valid():
        data=form.cleaned_data
        record={"full_name":data["full_name"].strip(),"username":data["username"].strip(),"username_key":data["username_key"],"email":data["email"].strip(),"email_key":data["email_key"],"password_hash":password_hash(data["password"]),"city":data["city"].strip(),"bio":data["bio"].strip(),"photo":"","active":True,"is_admin":False,"created_at":datetime.now(timezone.utc)}
        try:
            ensure_connection(); ensure_indexes()
            duplicate=db().users.find_one({"$or":[{"username_key":data["username_key"]},{"email_key":data["email_key"]}],"_id":{"$exists":True}},{"_id":1})
            if duplicate: form.add_error(None,"That username or email is already registered.")
            else:
                db().users.insert_one(record)
                messages.success(request,"Member account created. Share the temporary password with them securely.")
                return redirect("admin_dashboard")
        except DuplicateKeyError: form.add_error(None,"That username or email is already registered.")
        except PyMongoError: form.add_error(None,"MongoDB is unavailable. The member account was not created.")
    return render(request,"admin.html",_admin_workspace_context(request,form))

def _remove_member_data(database,user_id):
    user_refs=[user_id,str(user_id)]
    user_links={"$or":[{"sender":{"$in":user_refs}},{"receiver":{"$in":user_refs}},{"user_id":{"$in":user_refs}},{"participants":{"$in":user_refs}}]}
    related_exchanges=list(database.exchange_requests.find(user_links,{"_id":1}))
    related_legacy=list(database.exchanges.find(user_links,{"_id":1}))
    exchange_ids={item["_id"] for item in related_exchanges+related_legacy}
    session_filter={"$or":[{"participants":{"$in":user_refs}},{"exchange_id":{"$in":list(exchange_ids)}}]} if exchange_ids else {"participants":{"$in":user_refs}}
    database.learning_sessions.delete_many(session_filter)
    database.messages.delete_many({"$or":[{"sender":{"$in":user_refs}},{"receiver":{"$in":user_refs}},{"exchange_id":{"$in":list(exchange_ids)}}]} if exchange_ids else {"$or":[{"sender":{"$in":user_refs}},{"receiver":{"$in":user_refs}}]})
    database.reviews.delete_many({"$or":[{"reviewer":{"$in":user_refs}},{"target":{"$in":user_refs}},{"exchange_id":{"$in":list(exchange_ids)}}]} if exchange_ids else {"$or":[{"reviewer":{"$in":user_refs}},{"target":{"$in":user_refs}}]})
    database.notifications.delete_many({"$or":[{"user_id":{"$in":user_refs}},{"url_kwargs.exchange_id":{"$in":[str(value) for value in exchange_ids]}}]} if exchange_ids else {"user_id":{"$in":user_refs}})
    database.exchange_requests.delete_many(user_links)
    database.exchanges.delete_many(user_links)
    database.skills.delete_many({"owner":{"$in":user_refs}})
    database.users.delete_one({"_id":user_id})

@admin_required
def admin_user_action(request,user_id,action):
    if request.method!="POST": return HttpResponseForbidden("POST required")
    if action not in ("suspend","activate","remove"): raise Http404
    uid=oid(user_id); u=current(request)
    target=db().users.find_one({"_id":uid})
    if not target: raise Http404
    if uid==u["_id"]: return HttpResponseForbidden("You cannot change or remove your own admin account.")
    if target.get("is_admin"): return HttpResponseForbidden("Administrator accounts cannot be changed here.")
    if action=="remove":
        _remove_member_data(db(),uid)
        messages.success(request,"Member account and its associated skills and activity were removed.")
    else:
        db().users.update_one({"_id":uid,"is_admin":{"$ne":True}},{"$set":{"active":action=="activate"}})
        messages.success(request,"Account state updated.")
    return redirect("admin_dashboard")

@admin_required
def admin_skill_action(request,skill_id,action):
    if request.method!="POST": return HttpResponseForbidden("POST required")
    if action!="remove": raise Http404
    result=db().skills.delete_one({"_id":oid(skill_id)})
    if not result.deleted_count: raise Http404
    messages.success(request,"Skill listing removed.")
    return redirect("admin_dashboard")

@admin_required
def admin_membership_request_action(request,request_id,action):
    if request.method!="POST": return HttpResponseForbidden("POST required")
    if action not in ("approve","reject"): raise Http404
    d=db(); request_doc=d.membership_requests.find_one({"_id":oid(request_id),"status":"Pending"})
    if not request_doc: raise Http404("Membership request not found")
    now=datetime.now(timezone.utc); admin=current(request)
    if action=="reject":
        d.membership_requests.update_one({"_id":request_doc["_id"],"status":"Pending"},{"$set":{"status":"Rejected","processed_at":now,"processed_by":admin["_id"]},"$unset":{"password_hash":""}})
        messages.success(request,"Membership request rejected.")
        return redirect("admin_dashboard")
    existing=d.users.find_one({"$or":[{"username_key":request_doc["username_key"]},{"email_key":request_doc["email_key"]}]},{"_id":1})
    if existing:
        messages.error(request,"This request conflicts with an existing account. Resolve the username or email before approving it.")
        return redirect("admin_dashboard")
    user_doc={"full_name":request_doc["full_name"],"username":request_doc["username"],"username_key":request_doc["username_key"],"email":request_doc["email"],"email_key":request_doc["email_key"],"password_hash":request_doc["password_hash"],"city":request_doc.get("city",""),"bio":"","photo":"","active":True,"is_admin":False,"created_at":now,"membership_request_id":request_doc["_id"]}
    try:
        ensure_indexes(); created=d.users.insert_one(user_doc)
        d.membership_requests.update_one({"_id":request_doc["_id"],"status":"Pending"},{"$set":{"status":"Approved","processed_at":now,"processed_by":admin["_id"],"user_id":created.inserted_id},"$unset":{"password_hash":""}})
        messages.success(request,"Membership request approved. The new member can now sign in with the password they chose.")
    except DuplicateKeyError:
        messages.error(request,"This request conflicts with an existing account and could not be approved.")
    except PyMongoError:
        messages.error(request,"MongoDB is unavailable. The request could not be approved.")
    return redirect("admin_dashboard")
