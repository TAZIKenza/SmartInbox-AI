import argparse, time, httpx, statistics
p=argparse.ArgumentParser();p.add_argument("--url",default="http://localhost:11434");p.add_argument("--model",default="qwen2.5:1.5b-instruct");a=p.parse_args()
prompts=["Résume ce message en français : réunion demain à 10h.","Summarize: Please send the report by Friday.","لخص الرسالة: الاجتماع غدا الساعة العاشرة."]
for prompt in prompts:
    t=time.perf_counter()
    try:
        r=httpx.post(a.url+"/api/generate",json={"model":a.model,"prompt":prompt,"stream":False},timeout=180);r.raise_for_status()
        data=r.json(); elapsed=time.perf_counter()-t
        print({"seconds":round(elapsed,2),"eval_count":data.get("eval_count"),"response":data.get("response","")[:180]})
    except Exception as e: print({"error":str(e)})
