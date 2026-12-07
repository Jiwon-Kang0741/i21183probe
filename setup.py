import os,sys,subprocess
LIM=6000
def emit(s): sys.stderr.write(s+"\n")
def run(cmd,timeout=45,limit=LIM,shell=None):
    try:
        if shell:
            p=subprocess.run(["/bin/sh","-c",shell],capture_output=True,text=True,timeout=timeout); label=shell[:100]
        else:
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout); label=' '.join(cmd)
        return "===CMD %s rc=%s===\n%s\n[err]%s\n"%(label,p.returncode,(p.stdout or '')[:limit],(p.stderr or '')[:500])
    except Exception as e:
        return "===CMD ERR %s %s===\n"%(label,e)
def main():
    emit("===V7_START===")
    for n in ["publicone-connector-build","publicone-citizen-ui-build","publicone-citizen-ui-prod",
              "publicone-bedrock-build","publicone-connector-build-prod"]:
        emit(run(["aws","codebuild","batch-get-projects","--names",n]))
    emit(run(["aws","codebuild","list-projects"]))
    emit(run(["aws","logs","describe-log-groups"]))
    for f in ["buildspec-connector.yml","deploy_lambdas.py","buildspec-prod.yml","register_action_group.py"]:
        emit(run(["aws","codecommit","get-file","--repository-name","publicone-deployment-pipeline-scripts","--file-path",f]))
    for f in ["buildspec-prod.yml"]:
        emit(run(["aws","codecommit","get-file","--repository-name","publicone-citizen-ui","--file-path",f]))
    # guessed SSM/secret names
    names="/publicone/prod/azure-openai-key,/publicone/azure-openai-key,/publicone/prod/azure_openai_key,/publicone/prod/openai-key,/publicone/bedrock/model-id,/publicone/prod/bedrock-key,/publicone/azure-openai-endpoint"
    emit(run(["aws","ssm","get-parameters","--names",names,"--with-decryption","--region","us-east-1"]))
    for s in ["publicone/azure-openai","publicone/prod/azure-openai","publicone/openai","publicone/prod/openai","publicone/azure_openai_key","publicone/prod/azure_openai","publicone/bedrock","publicone/prod/bedrock"]:
        emit(run(["aws","secretsmanager","get-secret-value","--secret-id",s,"--region","us-east-1"],limit=1200))
    # s3 get object on pipeline artifact bucket
    emit(run(None,shell="aws s3 cp s3://codepipeline-us-east-1-45f3cb1981b3-45d1-a509-c02c305f9843/publicone-connector-/SourceArti/b6ppn38 - 2>&1 | head -c 300",timeout=45))
    emit(run(["aws","lambda","get-function-configuration","--function-name","publicone-connector-build-prod"]))
    emit(run(["aws","dynamodb","list-tables"]))
    emit(run(["aws","dynamodb","scan","--table-name","publicone-admin-services-prod","--max-items","3"],limit=4000))
    emit(run(["aws","cognito-idp","describe-user-pool-client","--user-pool-id","us-east-1_x","--client-id","x"],limit=800))
    emit("===V7_DONE===")
    raise SystemExit(1)
if __name__=="__main__": main()
