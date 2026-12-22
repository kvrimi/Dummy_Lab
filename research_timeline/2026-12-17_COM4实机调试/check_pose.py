import json, subprocess, pathlib, sys
with subprocess.Popen(["pwsh.exe","-NoProfile","-File",str(pathlib.Path(__file__).with_name("dummy_serial_mcp.ps1"))],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8") as p:
    def rpc(i,method,params):
        msg=dict(jsonrpc="2.0",method=method,params=params)
        if i: msg["id"]=i
        print(json.dumps(msg),file=p.stdin,flush=True)
        if i:
            reply=json.loads(p.stdout.readline())
            assert reply["id"]==i
            return reply["result"]
    try:
        print(rpc(1,"initialize",dict(protocolVersion="2024-11-05",capabilities={},clientInfo=dict(name="pose-check",version="1"))))
        rpc(None,"notifications/initialized",{})
        assert rpc(2,"tools/list",{})["tools"][0]["name"]=="read_dummy_pose"
        tool="sample_joints" if sys.argv[1:]==["--sample"] else "read_dummy_pose"
        result=rpc(3,"tools/call",dict(name=tool,arguments={}))
        print(result["content"][0]["text"])
        sys.exit(int(result["isError"]))
    finally:
        p.stdin.close()
