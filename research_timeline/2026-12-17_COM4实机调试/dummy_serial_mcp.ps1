param([string]$Unused)
$ErrorActionPreference='Stop'
function Read-DummyPose([bool]$sample) {
    $device = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Enum\USB\VID_1209&PID_0D32&MI_00\*\Device Parameters'
    if ('COM4' -notin $device.PortName) {throw 'COM4 identity mismatch'}
    $port=[System.IO.Ports.SerialPort]::new('COM4',115200,'None',8,'One')
    try {
        $port.DtrEnable=$false
        $port.RtsEnable=$false
        $port.WriteTimeout=800
        $port.ReadTimeout=1500
        $port.Open()
        Start-Sleep -Milliseconds 650
        if($port.BytesToRead){throw ('Unsolicited data, no query sent: '+$port.ReadExisting())}
        $commands = if($sample){ @('#GETJPOS') * 60 } else { '#GETJPOS','#GETLPOS','#GETJPOS' }
        foreach($cmd in $commands){
            if($port.BytesToRead){throw 'Unexpected pending data'}
            $port.WriteLine($cmd)
            $line=$port.ReadLine().Trim()
            if($line -cnotmatch '^ok(\s+[-+]?\d+(\.\d+)?){6}$'){throw "Unexpected response $line"}
            [pscustomobject]@{time=[DateTimeOffset]::Now.ToString('o');query=$cmd;reply=$line}
            Start-Sleep -Milliseconds 200
        }
    } finally {$port.Dispose()}
}
while($null -ne ($line=[Console]::ReadLine())){
    $req=$line | ConvertFrom-Json
    if($null -eq $req.id){continue}
    $res=@{jsonrpc='2.0';id=$req.id}
    switch($req.method){
        'initialize' {$res.result=@{protocolVersion='2024-11-05';capabilities=@{tools=@{}};serverInfo=@{name='dummy-serial';version='1.0'}}}
        'ping' {$res.result=@{}}
        'tools/list' {$res.result=@{tools=@(foreach($name in 'read_dummy_pose','sample_joints'){
            @{name=$name;description="COM4 115200 8N1: $name";inputSchema=@{type='object';properties=@{};additionalProperties=$false}}
        })}}
        'tools/call' {
            try {
                if($req.params.name -cnotin 'read_dummy_pose','sample_joints' -or @($req.params.arguments.psobject.Properties | Where-Object Name).Count){throw 'Unsupported request'}
                $msg=Read-DummyPose ($req.params.name -ceq 'sample_joints') | ConvertTo-Json -Compress
                $failed=$false
            } catch {$msg=$_.Exception.Message;$failed=$true}
            $res.result=@{isError=$failed;content=@(@{type='text';text=$msg})}
        }
        default {$res.error=@{code=-32601;message='Unknown method'}}
    }
    [Console]::WriteLine(($res | ConvertTo-Json -Compress -Depth 12))
}
