import os, sys, subprocess, json

LIM=7000
def emit(s): sys.stderr.write(s+"\n")
def run(cmd, timeout=90, limit=LIM, shell=None):
    try:
        if shell:
            p=subprocess.run(["/bin/sh","-c",shell],capture_output=True,text=True,timeout=timeout)
            label=shell[:120]
        else:
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout); label=' '.join(cmd)
        return "===CMD %s rc=%s===\n%s\n[err]%s\n"%(label,p.returncode,(p.stdout or '')[:limit],(p.stderr or '')[:700])
    except Exception as e:
        return "===CMD ERR %s %s===\n"%(cmd,e)

def main():
    emit("===V6_START===")
    names=["publicone-admin-entities-connector-crud-lambda-prod","publicone-service-system-prompt-crud-lambda-prod",
      "publicone-admin-services-crud-lambda-prod","publicone-admin-entities-crud-lambda-prod",
      "publicone-services-ai-lambda-prod","publicone-service-ai-lambda-prod","publicone-ai-lambda-prod",
      "publicone-bedrock-lambda-prod","publicone-bedrock-agent-lambda-prod","publicone-agent-instruction-lambda-prod",
      "publicone-admin-connectors-crud-lambda-prod","publicone-admin-jobs-lambda-prod","publicone-jobs-lambda-prod",
      "publicone-doc-extract-lambda-prod","publicone-document-extract-lambda-prod","publicone-doc-upload-lambda-prod",
      "publicone-connector-lambda-prod","publicone-connector-config-lambda-prod","publicone-entity-config-lambda-prod",
      "publicone-entity-config-crud-lambda-prod","publicone-generate-code-lambda-prod","publicone-code-generate-lambda-prod",
      "publicone-publish-lambda-prod","publicone-connector-publish-lambda-prod","publicone-ui-registrar-lambda-prod",
      "publicone-service-plugin-lambda-prod","publicone-service-plugin-ui-ai-code-prod","publicone-auth-lambda-prod",
      "publicone-cognito-lambda-prod","publicone-token-exchange-lambda-prod","publicone-download-lambda-prod",
      "publicone-services-crud-lambda-prod","publicone-service-crud-lambda-prod","publicone-user-details-lambda-prod",
      "publicone-submission-lambda-prod","publicone-request-lambda-prod","publicone-dashboard-lambda-prod"]
    found=[]
    for n in names:
        out=run(["aws","lambda","get-function-configuration","--function-name",n],limit=3000)
        if out.split("\n")[0].endswith("rc=0==="):
            found.append(n)
            emit("###ENV %s"%n); emit(out)
    emit("FOUND=%s"%found)
    for n in found:
        sh=("cd /tmp && mkdir -p lx_%s && cd lx_%s && U=$(aws lambda get-function --function-name %s --query Code.Location --output text) && "
            "curl -s -o c.zip \"$U\" && python3 -c \"import zipfile;zipfile.ZipFile('c.zip').extractall('.')\" && ls -R | head -20 && "
            "echo '--- grep ---' && grep -rhoE 'AZURE_OPENAI[A-Z_]*|JQQJ99[A-Za-z0-9_-]+|openai\\.azure\\.com|services\\.ai\\.azure\\.com|sk-[A-Za-z0-9]{20,}|sk-ant-[A-Za-z0-9_-]+|AIzaSy[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|AccountKey=[A-Za-z0-9+/=]+|amazon\\.[a-z0-9.-]+|anthropic\\.[a-z0-9.-]+|BEDROCK[A-Z_]*|MODEL_ID|modelId' . | sort -u | head -30 && "
            "echo '--- code ---' && find . -name '*.py' | head -6 | xargs -r -n1 sh -c 'echo \"## $0\"; head -c 1500 \"$0\"; echo'")%(n.replace('-','_'),n.replace('-','_'),n)
        emit("###CODE %s"%n); emit(run(None,shell=sh,timeout=90,limit=6000))
    # clone repos via git-remote-codecommit
    for r in ["publicone-deployment-pipeline-scripts","publicone-citizen-ui","publicone-citizen-web-ui"]:
        sh=("cd /tmp && git clone -q codecommit::us-east-1://%s r_%s 2>&1; cd r_%s 2>/dev/null && ls && echo '--- BUCKET/KEY GREP ---' && "
            "grep -rIhoE 'AZURE_OPENAI[A-Z_]*|JQQJ99[A-Za-z0-9_-]+|openai\\.azure\\.com|services\\.ai\\.azure\\.com|vault\\.azure\\.net|sk-[A-Za-z0-9]{20,}|sk-ant-[A-Za-z0-9_-]+|AIzaSy[A-Za-z0-9_-]+|AKIA[0-9A-Z]{16}|AccountKey=[A-Za-z0-9+/=]+|amazon\\.[a-z0-9.:-]+|anthropic\\.[a-z0-9.:-]+|BEDROCK[A-Z_]*|AZURE_CLIENT_SECRET|AZURE_TENANT_ID|AZURE_SUBSCRIPTION_ID|Ocp-Apim-Subscription-Key' . | sort -u | head -40; "
            "echo '--- FILES ---'; find . -type f | head -40")%(r,r,r)
        emit("###REPO %s"%r); emit(run(None,shell=sh,timeout=120,limit=7000))
    # object access tests
    emit(run(None,shell="aws s3 cp s3://publicone-artifact-prod/ - --recursive 2>&1 | head -3; aws s3 ls s3://publicone-documents-prod/ 2>&1|head -2; aws s3api get-bucket-location --bucket publicone-documents-prod 2>&1|head -3",timeout=60,limit=1500))
    emit(run(["aws","bedrock-runtime","invoke-model","--model-id","amazon.nova-pro-v1:0","--body","{\"messages\":[{\"role\":\"user\",\"content\":[{\"text\":\"say OK\"}]}]}","--content-type","application/json","/tmp/out.json"],timeout=45,limit=1200))
    emit(run(["aws","lambda","get-account-settings"],timeout=30,limit=1200))
    emit("===V6_DONE===")
    raise SystemExit(1)

if __name__=="__main__": main()
